# Azure Functions Validation

Validate requests and serialize responses for native Azure Functions Python v2
HTTP handlers, using your Pydantic models.

Instead of repeating JSON parsing, exception handling and response conversion in
each handler, declare `@validate_http(body=Model, response_model=Result)` and keep
business logic in the function.

## Start here

1. **[Quickstart](getting-started.md)** — install the published package, run a
   complete handler offline, and see its real valid and invalid responses.
2. **[Usage](usage.md)** — request body, query, path, headers, response validation
   and serialization, custom errors, custom adapters, sync and async.
3. **[Pydantic behavior](pydantic-behavior.md)** — required versus nullable,
   strictness, nested values, errors and serialization boundaries.

## What you get

- Typed inputs from JSON bodies, query strings, route values and headers.
- Consistent request-error envelopes instead of per-handler formats.
- Declared response validation and serialization, for sync and async handlers.
- Opt-in body policies and custom error formatting.
- Endpoint metadata that an optional OpenAPI consumer can read.

## Choose the right layer

Use this package for `func.FunctionApp()` HTTP handlers. It does not own routing,
authentication, deployment, or business logic. It is not a replacement for
FastAPI's validation inside an ASGI application.

Runtime validation does **not** generate an OpenAPI document by itself.
[OpenAPI integration](openapi-integration.md) separates runtime contracts,
serialization, endpoint metadata and schema generation.

## Quick Copy-Paste Example

The complete, executable example lives in [Quickstart](getting-started.md#step-1-add-your-first-validated-handler).
One maintained example is easier to copy correctly than several almost-identical
landing-page variants.

## Why teams use this package

Keep Pydantic for the models; stop rewriting the HTTP boundary around every model.
Choose your own [strict boundary policy](strict-models.md), rather than assuming
coercion or extra-field rejection follows another framework's defaults.

## Feature Snapshot

<a id="request-validation-sources"></a>
<a id="response-validation"></a>

Read the [source-by-source guide](usage.md), then use
[Configuration](configuration.md) and [API Reference](api.md) for detail.
The [Architecture](architecture.md) page explains where failures leave the flow.

## Where to go next

- [Troubleshooting](troubleshooting.md) for unexpected responses or registration.
- [Deploying](deployment.md) after the service-free first run works.
- [Contributing](contributing.md) for development and maintainer guidance.

## Compatibility

Python **3.11–3.14**, Pydantic **2.11–<3**, Azure Functions Python **v2**.
The SDK dependency differs by Python version; see [Installation](installation.md)
and [SDK compatibility evidence](azure-functions-2.0-readiness.md).
A GitHub tag is not proof of a PyPI upload or a successful Azure deployment.

## Example Index

Start with [Basic validation](examples/basic_validation.md). Keep focused recipes
for their distinct behavior: [query/path/headers](examples/query_validation.md),
[async](examples/async_validation.md), [aggregation](examples/validation_aggregation.md),
[custom errors](examples/custom_error_handler.md), [custom adapters](examples/custom_adapter.md),
[body policies](examples/body_policies.md), [response overrides](examples/response_overrides.md),
and [response field aliases](examples/response_field_aliases.md).
The Examples navigation contains the remaining advanced recipes.

## Need help?

[Troubleshooting](troubleshooting.md) · [FAQ](faq.md) ·
[Report an issue](https://github.com/yeongseon/azure-functions-validation-python/issues)
