# Design note: retiring the legacy `validation` metadata namespace (issue #700)

Status: **Proposed** (no code removed, no runtime warning added) · Scope:
`azure-functions-validation` · Issue:
[#700](https://github.com/yeongseon/azure-functions-validation-python/issues/700)

## Context

`@validate_http` writes two namespaces under `_azure_functions_metadata`:

- `endpoint`: versioned, JSON-compatible, OpenAPI-ready. See
  [METADATA_SPEC.md](../METADATA_SPEC.md). This is the supported documentation payload.
- `validation`: the original payload (`version`, `body`, `query`, `path`, `headers`,
  `response_model`). It holds the Python model **classes** the user passed to the decorator.

`src/azure_functions_validation/_metadata.py` defines `ValidationMetadata`,
`set_validation_metadata` and `read_validation_metadata`; the decorator calls
`set_validation_metadata` once at decoration time (never per request).
None of these helpers is exported from `azure_functions_validation.__init__`; the observable
contract is the dict under the convention attribute.

## Inventory (verified against origin/main of each repository)

| Consumer | Reads `validation`? | Evidence |
| --- | --- | --- |
| `azure-functions-openapi` (verified with published 0.32.1) | No. Only `endpoint` is read; a handler with just `validation` registers nothing; an unsupported `endpoint` version is not repaired from `validation`. `scan_validation_metadata` is a deprecated alias for `scan_endpoint_metadata`. | its `tests/test_bridge_endpoint.py` (`test_scan_ignores_validation_only_namespace`); Validation fixture `absent-endpoint-namespace` |
| `azure-functions-logging`, `azure-functions-db` | No. Their tests use a `validation` key only as an unrelated foreign namespace to prove merge preservation. | `tests/test_toolkit_metadata.py` in each |
| `azure-functions-langgraph` | No (owns `langgraph` and `endpoint`). | `src/azure_functions_langgraph/_metadata.py` |
| `azure-functions-doctor`, `azure-functions-scaffold` | No references. | repository search |
| `azure-functions-cookbook` | Conformance test checks namespaces and versions, does not consume model classes. | `tests/test_decorator_composition_conformance.py` |
| External wrappers/tools | **Unknown.** They can read the attribute without importing this package, so no search can prove absence. | |

In this repository the namespace is covered by `tests/test_metadata.py`,
`tests/test_metadata_contract.py` and `tests/test_toolkit_metadata.py`.

## Fields that `endpoint` cannot recover

| `validation` field | Closest `endpoint` data | Not recoverable |
| --- | --- | --- |
| `body` | `request_body` JSON Schema, `request_body_required` | The model class, validators and behavior not expressible in JSON Schema |
| `query`, `path`, `headers` | `parameters` entries with `in` of `query`, `path`, `header` | The model class; field order grouping; `query` is `None` for `query_params` shorthand while `endpoint` still lists the parameters |
| `response_model` | `responses[<success status>]` schema | The annotation itself (unions, generics); the class |
| `version` | `endpoint.version` | Independent versions; not comparable |

Migration guidance for a consumer: read `_azure_functions_metadata["endpoint"]`, check its
`version` (1 or 2) and treat an unknown version as unsupported rather than as v1. A consumer
that truly needs the Python classes must import them from its own application code or ask for a
new, explicitly versioned namespace; none is planned.

## Decision (proposed)

1. **Deprecation boundary.** The `validation` namespace would be **deprecated for documentation and
   schema purposes** from this note onward. It remains written, with unchanged
   shape and `version: 1`, for now.
2. **No runtime warning.** The payload is a passive attribute read by third parties. This package
   cannot observe reads, and a warning at decoration time would fire for every application,
   including those that never read it. Observability is documentation only: this note,
   [METADATA_SPEC.md](../METADATA_SPEC.md) and the release notes.
3. **Removal criteria.** Remove the write and the helpers only in a release that is explicitly
   marked as a breaking change and only when all hold:
   - the deprecation has been published in at least two released minor versions;
   - the supported OpenAPI consumer range declared in the docs ignores `validation`
     (true for 0.32.1; confirm the minimum before removal);
   - cookbook composition conformance and the replayable fixtures (#690) pass without it;
   - a maintainer records the decision on #700.
4. **Never silently changed.** Until then the shape, namespace key and merge-without-clobber
   behavior of `validation` stay as they are, and foreign namespaces (`logging`, `db`, others)
   are never modified.

Open question for the maintainer: whether the compatibility period should be counted in minors
(proposed above) or tied to the 1.0 line.

## Transition checks

`tests/test_toolkit_metadata.py` asserts that both namespaces are present together, that foreign
namespaces survive, and that an outer `functools.wraps` wrapper keeps all of them. The #690
fixtures replay the `endpoint` v1/v2 payloads and the absent-namespace case through the published
OpenAPI consumer.
