# Azure Functions Validation

> [!NOTE]
> このドキュメントは[英語の原文](README.md)の翻訳であり、コミュニティが維持管理しています。英語の原文が更新された後は、内容が少し遅れることがあります。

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

他の言語: [English](README.md) | [한국어](README.ko.md) | [简体中文](README.zh-CN.md)

> ℹ️ この翻訳はコミュニティによる参考用であり、最新の [English README](README.md) より古い場合があります。正確な最新情報は英語版を参照してください。

**Azure Functions Python v2 プログラミング モデル**向けの validation と serialization を提供します。
このパッケージは、decorator ベースの `FunctionApp` HTTP ハンドラー向けに typed request parsing と response validation を提供します。

## Why Use It

Azure Functions Python v2 のハンドラーは、次のような問題を繰り返し抱えがちです。

- `req.get_json()` の繰り返しと手動のリクエスト解析
- 一貫しない `400` / `422` validation レスポンス
- 意図したスキーマから静かにずれていく response payload

`azure-functions-validation` は、Azure Functions のプログラミング モデルに近い decorator-first の validation レイヤーによって、これらの問題に対応します。

## Scope

- Azure Functions Python **v2 プログラミング モデル**
- `func.FunctionApp()` に登録された HTTP トリガー関数
- Pydantic v2 ベースの request / response validation

このパッケージは従来の `function.json` ベースの v1 プログラミング モデルを対象としていません。

## Features

- `@validate_http` による typed body / query / path / header validation
- `{"detail": [...]}` 形式の自動 `400` / `422` レスポンス
- response model validation。不一致時は `ResponseValidationError` を送出（HTTP 500）
- `ErrorFormatter` によるハンドラー単位の custom error formatting

## How it works

`@validate_http` はインポート時に検証パイプラインを一度構築し、リクエストごとに実行します:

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

3 つのコンテキストで 3 つの名前を使い分けています。

| Context        | Name                                |
|----------------|-------------------------------------|
| GitHub repo    | `azure-functions-validation-python` |
| PyPI package   | `azure-functions-validation`        |
| Python import  | `azure_functions_validation`        |

リポジトリ名は Python 実装であることを示すために `-python` サフィックスを付けています。PyPI パッケージ名は Python エコシステムの慣例に従いサフィックスを付けずに公開されているため、インストールは自然に `pip install azure-functions-validation` のままです。詳細は [FAQ](https://yeongseon.dev/azure-functions-python/validation/faq/#why-does-the-repo-use-python-but-the-pypi-package-does-not) を参照してください。

## Installation

```bash
python -m pip install azure-functions-validation
```

Azure Functions アプリの依存関係には次も含めてください。

```text
azure-functions
azure-functions-validation
```

ローカル開発用:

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

この例は公開済み Validation 0.18.0 / Pydantic 2.14.4 / SDK 1.26.0、
Python 3.11 のローカル `HttpRequest` で確認済みです。Azure デプロイの検証ではありません。
`email: str` は文字列型を検証し、メール形式は検証しません。

入力 `{"name": "Alice", "email": "alice@example.com"}`:

```text
200
{"message":"Hello Alice","status":"success"}
```

入力 `{"name": "Alice"}`:

```text
422
{"detail": [{"loc": ["body", "email"], "msg": "Field required", "type": "missing"}], "error_format_version": 1}
```

ホスト不要の実行手順は[英語 Quickstart](docs/getting-started.md)を参照してください。
対応範囲は Python 3.11–3.14 / Pydantic >=2.11,<3 です。
SDK ごとの検証範囲は[互換性ガイド](docs/azure-functions-2.0-readiness.md)を確認してください。
初回実行コードと結果を英語版と照合し、翻訳全体の行数一致は求めません。

## ステータスコードと制御されたエラー

バリデーションをバイパスせずに、作成時に `201` を返したり、制御された HTTP エラー
（例：`404`）を発生させたりできます。`status_code=` で成功時のステータスを指定し、
`HttpError` を発生させると、標準の `{"detail": [...]}` 形式でエラーがレンダリングされます：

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
        raise HttpError(404, "User not found")  # 標準エラー形式
    return user
```

存在しないユーザーには一貫したエラーボディが返されます：

```json
{"detail": [{"loc": [], "msg": "User not found", "type": "http_error"}]}
```

> HTTP 404

`HttpError` はより詳細なエラーのために事前に構築された `detail` リストも受け付けます。また、
サーバーサイド（`>=500`）のエラーは常にサニタイズされ、内部の詳細がクライアントに
漏れることはありません。


## Documentation

- プロジェクトドキュメント: `docs/`
- スモークテスト済みサンプル: `examples/`
- 製品要件: `PRD.md`
- 設計原則: `DESIGN.md`

## Ecosystem

このパッケージは **Azure Functions Python DX Toolkit** の一部です。

**設計原則:** `azure-functions-validation` はリクエスト/レスポンスのバリデーションとシリアライズを担当します。 `azure-functions-openapi` は API ドキュメントとスペック生成を担当します。 `azure-functions-langgraph` は LangGraph ランタイムの公開を担当します。

| パッケージ | 役割 |
|---------|------|
| [azure-functions-openapi-python](https://github.com/yeongseon/azure-functions-openapi-python) | OpenAPI スペック生成と Swagger UI |
| **azure-functions-validation-python** | リクエスト/レスポンスのバリデーションとシリアライズ |
| [azure-functions-db-python](https://github.com/yeongseon/azure-functions-db-python) | SQLAlchemy ベースの DB 統合ヘルパー（ポーリングベースの擬似トリガー、入力/出力/クライアント注入） |
| [azure-functions-langgraph-python](https://github.com/yeongseon/azure-functions-langgraph-python) | Azure Functions 向け LangGraph デプロイアダプター |
| [azure-functions-scaffold-python](https://github.com/yeongseon/azure-functions-scaffold-python) | プロジェクトスキャフォールディング CLI |
| [azure-functions-logging-python](https://github.com/yeongseon/azure-functions-logging-python) | 構造化ロギングと可観測性 |
| [azure-functions-doctor-python](https://github.com/yeongseon/azure-functions-doctor-python) | デプロイ前診断 CLI |
| [azure-functions-cookbook-python](https://github.com/yeongseon/azure-functions-cookbook-python) | ドッグフード例 — ツールキット全体を活用する実行可能なレシピ |

## Disclaimer

このプロジェクトは独立したコミュニティプロジェクトであり、Microsoft と提携・承認・保守関係にはありません。

Azure および Azure Functions は Microsoft Corporation の商標です。

## License

MIT
