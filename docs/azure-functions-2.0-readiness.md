# azure-functions 2.0 readiness

This page describes **this package's** dependency and verification boundaries.
It is not a certification tracker for sibling packages.

## Current package contract

Published Validation **0.18.0** and the current `pyproject.toml` declare:

| Python | `azure-functions` SDK requirement |
| --- | --- |
| 3.11–3.12 | `>=1.21.0,<2.0.0` |
| 3.13–3.14 | `>=1.21.0,<3.0.0` |

The Python package range is `>=3.11,<3.15`; Pydantic is `>=2.11,<3`.
SDK **2.x** is not the same concept as the Functions Python **v2 programming
model**. Native decorator-based applications can use the supported SDK 1.x line.
The old SDK floor of 1.17 on this page was stale.

## Evidence, separated by boundary

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| Published wheel metadata | Installable Python/dependency ranges above | Host or deployed behavior |
| Service-free documentation checks, 2026-12-07 | Validation 0.18.0, SDK 1.26.0, Python 3.11: real SDK request objects, validation, serialization and OpenAPI 0.32.1 metadata consumption | SDK 2.x execution or Azure deployment |
| Configured `ci-test.yml` test matrix | Jobs are defined for Python 3.11–3.14 | A workflow definition is not a passing run |
| Configured wheel-based `azure-functions 2.x compat` matrix | Python 3.13/3.14 lanes install SDK `>=2,<3` and run the opt-in spike; the job participates in `ci-required` | A particular release's deployed certification |
| Candidate host and real-Azure release gates | Separate host/runtime verification tiers, documented in [Release Process](release_process.md) | No run was dispatched or certified by this documentation change |

The previous page called the 2.x lane both blocking and advisory. The checked-in
workflow includes `azure-functions-2x` in `ci-required`. Read the exact head's
check results before treating it as passing evidence.

No new SDK 2.x or real-Azure run was executed for these docs. Real-Azure
certification for a release needs that package's actual SDK version, Python
version, deployment target, ref and successful run record. Do not borrow a
sibling package's proof or infer it from dependency resolution.

## Why the cap exists

`@validate_http` creates a wrapper that must remain bindable by the Functions
worker. The worker-visible request/binding signature is distinct from the
validated models injected at invocation time. Changes to SDK registration or
worker introspection can therefore break indexing even when imports succeed.

The supported paths are guarded by WorkerCompat tests and the opt-in
[`test_worker_compat_2x_spike.py`](https://github.com/yeongseon/azure-functions-validation-python/blob/main/tests/test_worker_compat_2x_spike.py).
See [Architecture](architecture.md) and the
[worker-binding explanation](https://yeongseon.dev/azure-functions-python/platform/how-the-worker-binds-handlers/).

## The five worker-internal behaviors we depend on

The compatibility tests cover trigger discovery, the exposed signature, avoiding
`__wrapped__` traversal, resolved binding annotations and the unannotated request
slot. Refer to the source/tests rather than assuming one historical wrapper
signature describes every trigger argument name and binding combination.

## Cap-lift conditions

SDK 2.x is already allowed on Python 3.13–3.14; this is not a proposal to lift
the entire cap. Any future bound change needs installation, wheel, host and
deployment evidence for the affected Python/SDK combination. SDK 3.x is excluded.

## Fleet cap inventory

Only this repository's bounds are maintained here. Each toolkit package owns its
own dependencies, compatibility evidence and release schedule. Check the target
package rather than using a copied fleet table as resolver guidance.

## How to run the spike

This is a maintainer verification tier, not a Quickstart requirement. The spike
is excluded from the default service-free selection and requires an explicit
environment opt-in plus the intended SDK 2.x wheel environment. Use the existing
Makefile `test-spike-ci` entry point as configured by
[`ci-test.yml`](https://github.com/yeongseon/azure-functions-validation-python/blob/main/.github/workflows/ci-test.yml).
Record the actual versions and outcome; a skipped or unrun spike is not proof.

## CI proof lane (issue #351)

The configured matrix uses real Python 3.13 and 3.14 interpreters, builds the
candidate wheel, installs SDK `>=2,<3`, clears source-path injection and runs
the spike against the installed package. The aggregate includes its result.
It remains separate from real-Azure release verification. Outstanding release
evidence work is tracked in
[#701](https://github.com/yeongseon/azure-functions-validation-python/issues/701);
this page does not claim that unexecuted certification is complete.
