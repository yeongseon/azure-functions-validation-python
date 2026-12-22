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

## Evidence, separated by boundary

Each row names the SDK, Python version, target and run it covers. Rows describe
what the repository's workflows are configured to do; read the check results of
the exact commit or release before treating one as a passing run.

| Evidence | SDK / Python / target | What it establishes | What it does not establish |
| --- | --- | --- | --- |
| Published wheel metadata | SDK per the table above, Python 3.11-3.14, none | Installable Python/dependency ranges | Host or deployed behavior |
| `ci-test.yml` test matrix | resolved SDK (1.x on Python < 3.13), Python 3.11-3.14, CI runner | Service-free unit and integration tests | SDK 2.x execution on 3.11-3.12 (not installable) |
| `ci-test.yml` job `azure-functions 2.x compat (Py 3.13)` | SDK `>=2,<3`, **Python 3.13 only**, CI runner, wheel-installed | WorkerCompat spike passes against the built wheel; the job participates in `ci-required` | Python 3.14 with SDK 2.x, any host or deployment |
| `worker-nightly.yml` | latest pre-release `azure-functions`, Python 3.11, 3.12 and 3.14, CI runner | Early warning on upstream SDK changes (decorator and integration tests) | A release gate or deployed behavior |
| `e2e-azure.yml` (gates PyPI in `publish.yml`) | unpinned `azure-functions` installed for Python 3.12 (resolves to 1.x), Python 3.12, real Azure Functions app, Core Tools 4.12.0 | Deployed behavior of the candidate wheel on the SDK 1.x line | SDK 2.x deployed behavior; nothing here runs Python 3.13 or 3.14 |
| Candidate host smoke | Python 3.11 and 3.12 with a real `func` host, no cloud | Wheel installs and the host boots | Azure deployment, SDK 2.x |

No deployed run of Validation with SDK 2.x exists. A sibling package's deployed
proof does not certify Validation. Real-Azure certification of SDK 2.x needs this
package's actual SDK version, Python version, deployment target, ref and a
successful run record; do not infer it from dependency resolution. That work is
tracked in [#724](https://github.com/yeongseon/azure-functions-validation-python/issues/724).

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

The `azure-functions 2.x compat (Py 3.13)` job is a single lane on a real
Python 3.13 interpreter. It builds the candidate wheel, installs SDK `>=2,<3`,
clears source-path injection and runs the spike against the installed package.
The aggregate `ci-required` includes its result. Python 3.14 with SDK 2.x is
allowed by the package metadata but has no dedicated lane. The lane is separate
from real-Azure release verification; open evidence questions are tracked in
[#724](https://github.com/yeongseon/azure-functions-validation-python/issues/724).
