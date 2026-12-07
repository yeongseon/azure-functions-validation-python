# Azure Functions Validation

> [!NOTE]
> 本文档是[英文原版](README.md)的翻译，由社区维护。英文原版更新后，译文内容可能会有所滞后。

[![PyPI](https://img.shields.io/pypi/v/azure-functions-validation.svg)](https://pypi.org/project/azure-functions-validation/)
[![Downloads](https://static.pepy.tech/badge/azure-functions-validation/month)](https://pepy.tech/project/azure-functions-validation)
[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](https://pypi.org/project/azure-functions-validation/)
[![CI](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/ci-test.yml/badge.svg)](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/ci-test.yml)
[![Release](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/publish.yml/badge.svg)](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/publish.yml)
[![Security Scans](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/security.yml/badge.svg)](https://github.com/yeongseon/azure-functions-validation-python/actions/workflows/security.yml)
[![codecov](https://codecov.io/gh/yeongseon/azure-functions-validation-python/branch/main/graph/badge.svg)](https://codecov.io/gh/yeongseon/azure-functions-validation-python)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://pre-commit.com/)
[![Docs](https://img.shields.io/badge/docs-yeongseon.dev-blue)](https://yeongseon.dev/azure-functions-python/validation/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

其他语言: [English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md)

> ℹ️ 本翻译由社区维护，仅供参考，可能落后于最新的 [English README](README.md)。请以英文版为准。

为 **Azure Functions Python v2 编程模型**提供 validation 和 serialization。
该包为基于 decorator 的 `FunctionApp` HTTP 处理函数提供 typed request parsing 和 response validation。

## Why Use It

Azure Functions Python v2 处理函数经常会逐渐出现同样的问题：

- 反复调用 `req.get_json()` 并手动解析请求
- 不一致的 `400` 和 `422` validation 响应
- response payload 在不知不觉中偏离预期 schema

`azure-functions-validation` 通过紧贴 Azure Functions 编程模型的 decorator-first validation 层来解决这些问题。

## Scope

- Azure Functions Python **v2 编程模型**
- 注册在 `func.FunctionApp()` 上的 HTTP 触发函数
- 基于 Pydantic v2 的 request 与 response validation

此包不面向传统的基于 `function.json` 的 v1 编程模型。

## Features

- 通过 `@validate_http` 提供 typed body、query、path 和 header validation
- 自动返回 `{"detail": [...]}` 格式的 `400` / `422` 响应
- response model validation，若不匹配则抛出 `ResponseValidationError`（HTTP 500）
- 通过 `ErrorFormatter` 支持每个处理函数的自定义错误格式化

## How it works

`@validate_http` 在导入时构建一次验证管道，然后为每个请求运行它：

```mermaid
flowchart LR
    Client([HTTP Client]) --> AZ[Azure Functions wrapper]
    AZ --> DEC["@validate_http"]
    DEC --> PL[pipeline]
    PL -->|parse / validate| AD[adapter]
    AD --> H[your handler]
    H --> PL2[pipeline]
    PL2 -->|validate / serialize| AD2[adapter]
    AD2 --> RESP([HttpResponse])
```

## Package names

三个上下文使用三种命名：

| Context        | Name                                |
|----------------|-------------------------------------|
| GitHub repo    | `azure-functions-validation-python` |
| PyPI package   | `azure-functions-validation`        |
| Python import  | `azure_functions_validation`        |

仓库名带有 `-python` 后缀，用于标识其为 Python 实现。PyPI 包名遵循 Python 生态约定，不带后缀，因此安装命令仍然是自然的 `pip install azure-functions-validation`。详细说明请参阅 [FAQ](https://yeongseon.dev/azure-functions-python/validation/faq/#why-does-the-repo-use-python-but-the-pypi-package-does-not)。

## Installation

```bash
python -m pip install azure-functions-validation
```

你的 Azure Functions 应用依赖还应包含：

```text
azure-functions
azure-functions-validation
```

本地开发：

```bash
git clone https://github.com/yeongseon/azure-functions-validation-python.git
cd azure-functions-validation-python
pip install -e .[dev]
```

## Quick Start

```python
import azure.functions as func
from pydantic import BaseModel

from azure_functions_validation import validate_http


class CreateUserRequest(BaseModel):
    name: str
    email: str


class CreateUserResponse(BaseModel):
    message: str
    status: str = "success"


app = func.FunctionApp()


@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(body=CreateUserRequest, response_model=CreateUserResponse)
def create_user(req: func.HttpRequest, body: CreateUserRequest) -> CreateUserResponse:
    return CreateUserResponse(message=f"Hello {body.name}")
```

此示例已使用已发布的 Validation 0.18.0 / Pydantic 2.14.4 / SDK 1.26.0、
Python 3.11 和本地 `HttpRequest` 验证，但不代表 Azure 部署验证。
`email: str` 只检查字符串类型，不检查邮箱格式。

输入 `{"name": "Alice", "email": "alice@example.com"}`:

```text
200
{"message":"Hello Alice","status":"success"}
```

输入 `{"name": "Alice"}`:

```text
422
{"detail": [{"loc": ["body", "email"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

无需主机的运行步骤见[英文 Quickstart](docs/getting-started.md)。
支持 Python 3.11–3.14 / Pydantic >=2.11,<3；
SDK 的验证范围见[兼容性说明](docs/azure-functions-2.0-readiness.md)。
首次运行代码和结果应与英文版核对，不要求整篇翻译行数一致。

## 状态码与受控错误

无需绕过验证即可在创建时返回 `201`，或抛出受控的 HTTP 错误（例如 `404`）。
使用 `status_code=` 设置成功状态码，并抛出 `HttpError` 以标准
`{"detail": [...]}` 格式渲染错误：

```python
import azure.functions as func
from pydantic import BaseModel

from azure_functions_validation import HttpError, validate_http

app = func.FunctionApp()

_USERS: dict[int, "UserResponse"] = {}


class CreateUserRequest(BaseModel):
    name: str
    email: str


class UserResponse(BaseModel):
    id: int
    name: str


@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(body=CreateUserRequest, response_model=UserResponse, status_code=201)
def create_user(req: func.HttpRequest, body: CreateUserRequest) -> UserResponse:
    user = UserResponse(id=len(_USERS) + 1, name=body.name)
    _USERS[user.id] = user
    return user  # HTTP 201


@app.route(route="users/{user_id}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(response_model=UserResponse)
def get_user(req: func.HttpRequest) -> UserResponse:
    user = _USERS.get(int(req.route_params["user_id"]))
    if user is None:
        raise HttpError(404, "User not found")  # 标准错误格式
    return user
```

不存在的用户会返回一致的错误体：

```json
{"detail": [{"loc": [], "msg": "User not found", "type": "http_error"}]}
```

> HTTP 404

`HttpError` 还可接受预先构建的 `detail` 列表以表达更丰富的错误，而服务端
（`>=500`）错误始终会被清理，因此内部细节绝不会泄露给客户端。


## Documentation

- 项目文档位于 `docs/`
- 经过 smoke test 的示例位于 `examples/`
- 产品需求文档：`PRD.md`
- 设计原则：`DESIGN.md`

## Ecosystem

本包是 **Azure Functions Python DX Toolkit** 的一部分。

**设计原则：** `azure-functions-validation` 负责请求/响应校验与序列化。 `azure-functions-openapi` 负责 API 文档与规范生成。 `azure-functions-langgraph` 负责 LangGraph 运行时暴露。

| 包 | 职责 |
|---------|------|
| [azure-functions-openapi-python](https://github.com/yeongseon/azure-functions-openapi-python) | OpenAPI 规范生成与 Swagger UI |
| **azure-functions-validation-python** | 请求/响应校验与序列化 |
| [azure-functions-db-python](https://github.com/yeongseon/azure-functions-db-python) | 基于 SQLAlchemy 的数据库集成助手（基于轮询的伪触发器，输入/输出/客户端注入） |
| [azure-functions-langgraph-python](https://github.com/yeongseon/azure-functions-langgraph-python) | 面向 Azure Functions 的 LangGraph 部署适配器 |
| [azure-functions-scaffold-python](https://github.com/yeongseon/azure-functions-scaffold-python) | 项目脚手架 CLI |
| [azure-functions-logging-python](https://github.com/yeongseon/azure-functions-logging-python) | 结构化日志与可观测性 |
| [azure-functions-doctor-python](https://github.com/yeongseon/azure-functions-doctor-python) | 部署前诊断 CLI |
| [azure-functions-cookbook-python](https://github.com/yeongseon/azure-functions-cookbook-python) | 内部实践示例 — 可运行的完整工具链演示 |

## Disclaimer

本项目是独立的社区项目，与 Microsoft 没有关联，也未获得 Microsoft 的认可或维护。

Azure 和 Azure Functions 是 Microsoft Corporation 的商标。

## License

MIT
