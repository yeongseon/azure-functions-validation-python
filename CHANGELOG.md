# Changelog

All notable changes to this project will be documented in this file.
## [0.18.1](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.18.0...v0.18.1) (2026-12-17)


### Bug Fixes

* **endpoint-metadata:** document error_format_version and the malformed-JSON 400 response ([#738](https://github.com/yeongseon/azure-functions-validation-python/issues/738)) ([2e46768](https://github.com/yeongseon/azure-functions-validation-python/commit/2e4676865891bd7bcedbf4884b9060f8a2b15a92))

## [0.18.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.17.0...v0.18.0) (2026-12-01)


### Features

* **validation:** reuse common settings across HTTP handlers ([#712](https://github.com/yeongseon/azure-functions-validation-python/issues/712)) ([d63496c](https://github.com/yeongseon/azure-functions-validation-python/commit/d63496c0380838b202e8f89138063ae42e41aa35))

## [0.17.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.16.0...v0.17.0) (2026-11-01)


### ⚠ BREAKING CHANGES

* **adapter:** ValidationAdapter gains a new required method, serialize_response(). Existing custom adapter implementations must add it before upgrading; a thin pass-through to serialize() is sufficient for a backend that never configures response_model. Per this pre-1.0 package's compatibility policy, this ships as a minor release.

### Features

* **errors:** allow validation-error status and media type overrides ([#622](https://github.com/yeongseon/azure-functions-validation-python/issues/622)) ([fb6f8b6](https://github.com/yeongseon/azure-functions-validation-python/commit/fb6f8b66e464b98811cd527b756a9ff90658f19c))
* **query:** add opt-in scalar query parameters without a BaseModel ([#621](https://github.com/yeongseon/azure-functions-validation-python/issues/621)) ([722369c](https://github.com/yeongseon/azure-functions-validation-python/commit/722369ceeda53f5a774cc93febeb2eaacde29133))
* **response:** support per-return status and headers without bypassing response_model ([#623](https://github.com/yeongseon/azure-functions-validation-python/issues/623)) ([c2a489c](https://github.com/yeongseon/azure-functions-validation-python/commit/c2a489cb7de05a3e768fbb4656d02799ec603406))


### Bug Fixes

* **adapter:** honor AliasChoices precedence when multiple header aliases are present ([#563](https://github.com/yeongseon/azure-functions-validation-python/issues/563)) ([62ec67e](https://github.com/yeongseon/azure-functions-validation-python/commit/62ec67e60f44ec0c2accbab1d8384d1b41dfe153)), closes [#562](https://github.com/yeongseon/azure-functions-validation-python/issues/562)
* **adapter:** honor custom response backends during preparation and serialization ([#553](https://github.com/yeongseon/azure-functions-validation-python/issues/553)) ([6a4e08c](https://github.com/yeongseon/azure-functions-validation-python/commit/6a4e08cb86ea6816782cfb247527d8ea58e917d2))
* **adapter:** honor validation aliases in query and header normalization ([#555](https://github.com/yeongseon/azure-functions-validation-python/issues/555)) ([9bb5fd3](https://github.com/yeongseon/azure-functions-validation-python/commit/9bb5fd39d3b7aeedf9127e989cc22e709186e237))
* **adapter:** isolate missing-body error locations between requests ([#557](https://github.com/yeongseon/azure-functions-validation-python/issues/557)) ([cb3e6d1](https://github.com/yeongseon/azure-functions-validation-python/commit/cb3e6d1be7a8d91c1562936f1138729dfe84c45c))
* **adapter:** return 400 for JSON nested beyond a portable depth limit ([#583](https://github.com/yeongseon/azure-functions-validation-python/issues/583)) ([a8856ad](https://github.com/yeongseon/azure-functions-validation-python/commit/a8856ad481f3ed85442a2d1e3024a778a5e2fce8))
* **ci:** stop printing WEBSITE_RUN_FROM_PACKAGE verbatim when it carries a package URL/SAS token ([#565](https://github.com/yeongseon/azure-functions-validation-python/issues/565)) ([1bc5b45](https://github.com/yeongseon/azure-functions-validation-python/commit/1bc5b454aa70d36fe0a0e4c3508fe63b1881904c)), closes [#564](https://github.com/yeongseon/azure-functions-validation-python/issues/564)
* diagnose mismatched injected model parameters early ([#609](https://github.com/yeongseon/azure-functions-validation-python/issues/609)) ([236f5c7](https://github.com/yeongseon/azure-functions-validation-python/commit/236f5c737619afe5f5864244d06cf35b3ec919df))
* **metadata:** emit endpoint contracts for supported generic model annotations ([#550](https://github.com/yeongseon/azure-functions-validation-python/issues/550)) ([78fb588](https://github.com/yeongseon/azure-functions-validation-python/commit/78fb5889e6386bdda46a03e932762596ac165e44))
* **pipeline:** contain unexpected adapter serialization and formatter faults ([#556](https://github.com/yeongseon/azure-functions-validation-python/issues/556)) ([7a31529](https://github.com/yeongseon/azure-functions-validation-python/commit/7a31529838446923d38575654bb29cc47865e89f))
* **query:** normalize singleton values for nullable list fields ([#554](https://github.com/yeongseon/azure-functions-validation-python/issues/554)) ([42a1c96](https://github.com/yeongseon/azure-functions-validation-python/commit/42a1c96f13ae930f575d256f4201fad85b945cda))
* return sanitized 400 for oversized JSON integers ([#591](https://github.com/yeongseon/azure-functions-validation-python/issues/591)) ([654f502](https://github.com/yeongseon/azure-functions-validation-python/commit/654f5022adba875ec35f91280a7b1404aa3063ff))
* **worker:** preserve custom http trigger parameter names ([#552](https://github.com/yeongseon/azure-functions-validation-python/issues/552)) ([a6c0d2e](https://github.com/yeongseon/azure-functions-validation-python/commit/a6c0d2e58e1e055038cff86f69d1039ccfd327b0))


### Performance

* avoid importing Pydantic v1 for v2 handlers ([#604](https://github.com/yeongseon/azure-functions-validation-python/issues/604)) ([e0ec300](https://github.com/yeongseon/azure-functions-validation-python/commit/e0ec30008dd7af3ef98dffa63d1d5a4f86645cec))
* reject legacy models without eagerly importing pydantic v1 ([e0ec300](https://github.com/yeongseon/azure-functions-validation-python/commit/e0ec30008dd7af3ef98dffa63d1d5a4f86645cec))
* reuse decorator-owned static body TypeAdapters ([#611](https://github.com/yeongseon/azure-functions-validation-python/issues/611)) ([206720a](https://github.com/yeongseon/azure-functions-validation-python/commit/206720ad4d26a1d10122efe4fdef29c32ad755dd))

## [0.16.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.15.0...v0.16.0) (2026-10-13)


### ⚠ BREAKING CHANGES

* **response:** Non-string dict keys such as `{None: 1}` now serialize as `{"null": 1}` (previously `{"None": 1}`). Sufficiently deep plain structures can now succeed where they previously produced a formatted 500.
* **deps:** The supported Pydantic floor is raised from 2.0 to 2.11 because `TypeAdapter.dump_python(..., fallback=...)` requires it. Consumers pinned below 2.11 must upgrade before installing the next release.

### Features

* **validation:** aggregate request-source errors on opt-in ([#535](https://github.com/yeongseon/azure-functions-validation-python/issues/535)) ([6572975](https://github.com/yeongseon/azure-functions-validation-python/commit/6572975e8751246f3f901f0f475d369977260d31))


### Bug Fixes

* **deps:** require pydantic 2.11 for response serialization ([c972c84](https://github.com/yeongseon/azure-functions-validation-python/commit/c972c8403258f55032938f0d5d1b4cd95bc155db)), closes [#521](https://github.com/yeongseon/azure-functions-validation-python/issues/521)
* **response:** handle cycle and depth errors in direct responses ([696a9ff](https://github.com/yeongseon/azure-functions-validation-python/commit/696a9ffbf5be35f42510ed6f14f108822dec1ee0))
* **response:** serialize nested models by alias in direct responses ([70097f2](https://github.com/yeongseon/azure-functions-validation-python/commit/70097f2256371a539609bd604d5c84daf3c50588))


### Performance

* **response:** encode plain JSON responses in one pass ([cf79aa0](https://github.com/yeongseon/azure-functions-validation-python/commit/cf79aa0347556680e7962b80fe83c7badf0b5f2a)), closes [#527](https://github.com/yeongseon/azure-functions-validation-python/issues/527)

## [0.15.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.14.0...v0.15.0) (2026-10-11)


### ⚠ BREAKING CHANGES

* **pipeline:** classify binding and adapter failures as server errors ([#513](https://github.com/yeongseon/azure-functions-validation-python/issues/513))
* **errors:** sanitize exceptions passed to custom 5xx formatters ([#512](https://github.com/yeongseon/azure-functions-validation-python/issues/512))

### Features

* **adapter:** publish a validation adapter conformance contract ([#514](https://github.com/yeongseon/azure-functions-validation-python/issues/514)) ([ccc66c0](https://github.com/yeongseon/azure-functions-validation-python/commit/ccc66c0032182404262ff1cf028d472461b8109d))
* **body:** add opt-in body size and media-type policies ([#516](https://github.com/yeongseon/azure-functions-validation-python/issues/516)) ([fcba78e](https://github.com/yeongseon/azure-functions-validation-python/commit/fcba78ee89127c18dcbbce0c2f8f21a6d75e9aef))
* **response:** expose validated serialization options ([#515](https://github.com/yeongseon/azure-functions-validation-python/issues/515)) ([be9da39](https://github.com/yeongseon/azure-functions-validation-python/commit/be9da39f04aeed9cf30c397248d003663ae65076))


### Bug Fixes

* **errors:** sanitize exceptions passed to custom 5xx formatters ([#512](https://github.com/yeongseon/azure-functions-validation-python/issues/512)) ([b811d95](https://github.com/yeongseon/azure-functions-validation-python/commit/b811d95f1adf820c4399b6941e202d3efbf4d0f3)), closes [#503](https://github.com/yeongseon/azure-functions-validation-python/issues/503)
* **pipeline:** classify binding and adapter failures as server errors ([#513](https://github.com/yeongseon/azure-functions-validation-python/issues/513)) ([7806cd4](https://github.com/yeongseon/azure-functions-validation-python/commit/7806cd40d2cb92f7cb0870dea438544f2c596dba)), closes [#504](https://github.com/yeongseon/azure-functions-validation-python/issues/504)

## [0.14.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.13.4...v0.14.0) (2026-10-06)


### Features

* **python:** require Python 3.11 or newer ([e6cbb8b](https://github.com/yeongseon/azure-functions-validation-python/commit/e6cbb8b7afcd0b7a63a8f2ef7c7b01005ad8819f))

## [0.13.4](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.13.3...v0.13.4) (2026-10-05)


### Bug Fixes

* **deps:** align azure-functions floor at 1.21.0 ([#483](https://github.com/yeongseon/azure-functions-validation-python/issues/483)) ([cb5ba52](https://github.com/yeongseon/azure-functions-validation-python/commit/cb5ba525de904f5c5c252a72e3ed8138000401f8))

## [0.13.3](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.13.2...v0.13.3) (2026-10-03)


### Bug Fixes

* **decorator:** reject pydantic.v1 models at decoration time ([#473](https://github.com/yeongseon/azure-functions-validation-python/issues/473)) ([3880e93](https://github.com/yeongseon/azure-functions-validation-python/commit/3880e93f85665e4615aeae2b7ed1ededb4af52b9))
* **pipeline:** log unexpected input parsing errors ([#476](https://github.com/yeongseon/azure-functions-validation-python/issues/476)) ([41bd935](https://github.com/yeongseon/azure-functions-validation-python/commit/41bd93586a12d7c11e34c970a37afe8b4597417c))
* **query:** accept a single value for list query fields ([#475](https://github.com/yeongseon/azure-functions-validation-python/issues/475)) ([7515cf4](https://github.com/yeongseon/azure-functions-validation-python/commit/7515cf403428b6fe9950542466f6838c06d92e7f))
* **response:** emit standards-compliant JSON for non-finite floats ([#474](https://github.com/yeongseon/azure-functions-validation-python/issues/474)) ([fd2e7d6](https://github.com/yeongseon/azure-functions-validation-python/commit/fd2e7d60b32753ce7131117396ccd5320afa98a6))

## [0.13.2](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.13.1...v0.13.2) (2026-10-03)


### Bug Fixes

* **decorator:** keep context in the worker-visible signature ([#468](https://github.com/yeongseon/azure-functions-validation-python/issues/468)) ([6492277](https://github.com/yeongseon/azure-functions-validation-python/commit/6492277adb2003b3c896d0b191db55afd5599a41))
* **response:** serialize through the declared response model ([#470](https://github.com/yeongseon/azure-functions-validation-python/issues/470)) ([3af0eee](https://github.com/yeongseon/azure-functions-validation-python/commit/3af0eeed74c1183fcddc85a8d068c2261c89360f))

## [0.13.1](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.13.0...v0.13.1) (2026-10-02)


### Bug Fixes

* **body:** validate body annotations with TypeAdapter ([#455](https://github.com/yeongseon/azure-functions-validation-python/issues/455)) ([04fd21a](https://github.com/yeongseon/azure-functions-validation-python/commit/04fd21a42551acde81ce4e0778fb7aa20088df6f))
* **query:** preserve repeated URL query keys ([#458](https://github.com/yeongseon/azure-functions-validation-python/issues/458)) ([0842ae3](https://github.com/yeongseon/azure-functions-validation-python/commit/0842ae3ba505063d70c3b2ab0610153ac3a95779))
* **response:** serialize JSON-compatible Python types ([#459](https://github.com/yeongseon/azure-functions-validation-python/issues/459)) ([80154b7](https://github.com/yeongseon/azure-functions-validation-python/commit/80154b7b157b4f8a8384a44e0ae9f6c182ef7251))

## [0.13.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.12.0...v0.13.0) (2026-10-01)


### Bug Fixes

* **compat:** deprecate Python 3.10 ahead of its removal ([#440](https://github.com/yeongseon/azure-functions-validation-python/issues/440)) ([09cd134](https://github.com/yeongseon/azure-functions-validation-python/commit/09cd1345d8ff72e46f46dbd1d24ec3c69349c34c))
* **errors:** locate malformed JSON errors at the body ([#444](https://github.com/yeongseon/azure-functions-validation-python/issues/444)) ([d51f74d](https://github.com/yeongseon/azure-functions-validation-python/commit/d51f74d43fe16b08fd5b9e776255e45428702ffb))
* **headers:** match header models case-insensitively ([#443](https://github.com/yeongseon/azure-functions-validation-python/issues/443)) ([895d132](https://github.com/yeongseon/azure-functions-validation-python/commit/895d1326a679db1655d9406900979c9af97c8c82))
* **validation:** enforce a required response_model when the handler returns None ([#441](https://github.com/yeongseon/azure-functions-validation-python/issues/441)) ([68c186e](https://github.com/yeongseon/azure-functions-validation-python/commit/68c186ea593332bb3d5b87d8c3a04b6153a73446))
* **validation:** serialize nested models inside dataclass responses ([#442](https://github.com/yeongseon/azure-functions-validation-python/issues/442)) ([9625109](https://github.com/yeongseon/azure-functions-validation-python/commit/9625109ae0472ba41f576eb5c8b9e35d3e615644))


### Miscellaneous Tasks

* release 0.13.0 ([26569d0](https://github.com/yeongseon/azure-functions-validation-python/commit/26569d0c75ab3cf970144c083ef3f116bcf21172))

## [0.12.0](https://github.com/yeongseon/azure-functions-validation-python/compare/v0.11.2...v0.12.0) (2026-09-30)


### Features

* **deps:** lift azure-functions &lt;2.0.0 cap on Python 3.13+ ([#390](https://github.com/yeongseon/azure-functions-validation-python/issues/390)) ([19c29e2](https://github.com/yeongseon/azure-functions-validation-python/commit/19c29e2b76f0b0150cae9bfe1a00ee92eb52cd3e))


### Bug Fixes

* **ci:** align canonical azure/login pin with the bumped v3.1.0 SHA ([#408](https://github.com/yeongseon/azure-functions-validation-python/issues/408)) ([4ea359a](https://github.com/yeongseon/azure-functions-validation-python/commit/4ea359a7c84a9bbd9f89b7f0e66194780945b4e5))
* **ci:** bump azure/login canonical pin to v3.0.2 to match e2e-azure.yml ([#378](https://github.com/yeongseon/azure-functions-validation-python/issues/378)) ([52727e9](https://github.com/yeongseon/azure-functions-validation-python/commit/52727e9b4483fd37316c4271baf47d851fe5a460)), closes [#377](https://github.com/yeongseon/azure-functions-validation-python/issues/377)
* **ci:** gate the azure-functions 2.x lane, correct release wording and stale inputs ([#417](https://github.com/yeongseon/azure-functions-validation-python/issues/417)) ([df0291d](https://github.com/yeongseon/azure-functions-validation-python/commit/df0291d704af941c637335fa454f41f724880235))
* **ci:** run test matrix on real interpreters, not the pinned hatch env ([#379](https://github.com/yeongseon/azure-functions-validation-python/issues/379)) ([bfa18c6](https://github.com/yeongseon/azure-functions-validation-python/commit/bfa18c654a8e62f698e03123308664ce92784d54)), closes [#375](https://github.com/yeongseon/azure-functions-validation-python/issues/375)
* **ci:** stop the changed-file format gate failing open ([#413](https://github.com/yeongseon/azure-functions-validation-python/issues/413)) ([da00cdc](https://github.com/yeongseon/azure-functions-validation-python/commit/da00cdc54f7c72850fcce3cbe5c07f6ed8c97293))
* **decorator:** resolve passthrough annotations per-parameter ([#341](https://github.com/yeongseon/azure-functions-validation-python/issues/341)) ([7168b71](https://github.com/yeongseon/azure-functions-validation-python/commit/7168b71575bab0f782a8627ecd6c802aa2740087)), closes [#340](https://github.com/yeongseon/azure-functions-validation-python/issues/340)
* **deps:** drop unsupported semver cooldown keys for github-actions ecosystem ([#386](https://github.com/yeongseon/azure-functions-validation-python/issues/386)) ([4fa8d33](https://github.com/yeongseon/azure-functions-validation-python/commit/4fa8d33829aa200415b36131f5213b894a46e432))
* **endpoint:** report request_body_required truthfully ([#347](https://github.com/yeongseon/azure-functions-validation-python/issues/347)) ([#349](https://github.com/yeongseon/azure-functions-validation-python/issues/349)) ([16f9acb](https://github.com/yeongseon/azure-functions-validation-python/commit/16f9acbce5faf5d4731c799b5171aad39174839d))
* **templates:** use Conventional Commit prefixes in issue forms ([#419](https://github.com/yeongseon/azure-functions-validation-python/issues/419)) ([e4a95db](https://github.com/yeongseon/azure-functions-validation-python/commit/e4a95db2bb982a5835dde324b183dfb18c32b578))
* **testing:** preserve Content-Type headers regardless of casing (fixes [#399](https://github.com/yeongseon/azure-functions-validation-python/issues/399)) ([#400](https://github.com/yeongseon/azure-functions-validation-python/issues/400)) ([a0a88cf](https://github.com/yeongseon/azure-functions-validation-python/commit/a0a88cfbdfacf55f2e9cf05530f06839dfad413e))

## [0.11.2] - 2026-08-14

### ⚙️ Miscellaneous Tasks

- Stop auto-deploying docs to GitHub Pages (#335) 
- Skip test matrix for docs-only PRs via ci-required aggregator (#329) 
- *(ci)* Normalize action version-comment labels (#328) 
- Add fleet-wide workflow pin-hygiene lint (#327) 
- Automate release-gate action floor bumps via Renovate (#326) 
- *(deps)* Document azure-functions 2.0 readiness and add opt-in compat spike (#324) 
- Add release-gate workflow drift lint (#317) 
- Normalize release-gate action pins to canonical SHAs (#316) 
- Rename cookbook-local-e2e to cookbook-host-smoke and correct tier claims (#309) 
- Add local func-host e2e + real-Azure certification gates to publish (#302) 
- Bump ruff to 0.16.2 and repair pre-commit hooks (#300) 
- Gate PyPI publish on library + cookbook verification (#301) 

### 💼 Other

- Bump version to 0.11.2 

### 📚 Documentation

- Add 'Why not just use Pydantic directly?' section (#337) 
- Consolidate official documentation URL onto yeongseon.dev (#333) 
- *(i18n)* Adopt best-effort translation policy with staleness banners (#325) 
- *(metadata)* Reframe endpoint metadata doc as a convention (#323) 
- Sync docs with deprecated request_model and public adapter exports (#311) 
## [0.11.1] - 2026-08-12

### ⚙️ Miscellaneous Tasks

- Stop tracking .sisyphus orchestration artifacts 

### 🐛 Bug Fixes

- *(decorator)* Raise RuntimeError when @validate_http wraps a FunctionBuilder (#299) 

### 💼 Other

- Bump version to 0.11.1 

### 📚 Documentation

- Update changelog 
## [0.11.0] - 2026-08-12

### 💼 Other

- Bump version to 0.11.0 

### 📚 Documentation

- Update changelog 
- Add Branch Hygiene section to AGENTS.md 

### 🚀 Features

- *(decorator)* Let @validate_http compose with extra input/output bindings (#298) 
## [0.10.1] - 2026-08-11

### 💼 Other

- Bump version to 0.10.1 

### 📚 Documentation

- Update changelog 
- *(metadata)* Use absolute URL for endpoint schema link to fix strict mkdocs build 
- Backfill changelog history and require cookbook dogfood verification on release 
## [0.10.0] - 2026-08-11

### 🐛 Bug Fixes

- *(metadata)* Drop dead schema $id and remove public-contract claims (#289) 

### 💼 Other

- Bump version to 0.10.0 

### 📚 Documentation

- Update changelog 
- *(metadata)* Drop 'same release train' wording from versioning section (#296) 
- *(metadata)* Separate generic endpoint convention from validation-specific 422/Pydantic rules (#292) 

### 🚀 Features

- *(endpoint)* Document 422 validation-error contract in endpoint metadata (#286) 

### 🚜 Refactor

- *(schemas)* Drop __all__ from internal schemas subpackage (#294) 

### 🧪 Testing

- *(decorator)* Lock worker-indexing for (req, context) handlers (#287) 
## [0.9.1] - 2026-08-09

### 🐛 Bug Fixes

- *(build)* Drop src/-prefixed force-include so wheel builds from sdist 

### 💼 Other

- Bump version to 0.9.1 

### 📚 Documentation

- Update changelog 
## [0.9.0] - 2026-08-09

### ⚙️ Miscellaneous Tasks

- *(deps)* Cap azure-functions below 2.0.0 (#285) 
- *(deps)* Bump github/codeql-action/analyze from 4.37.3 to 4.37.6 (#281) 
- *(deps)* Bump github/codeql-action/init from 4.37.3 to 4.37.6 (#280) 
- *(deps)* Bump ruff from 0.16.0 to 0.16.1 (#279) 
- *(deps)* Bump azure/login from 3.0.0 to 3.0.1 (#282) 

### 💼 Other

- Bump version to 0.9.0 

### 📚 Documentation

- Update changelog 

### 🚀 Features

- *(decorator)* Warn when @validate_http is applied above @with_context (#278) 
- *(decorator)* Write endpoint namespace in _make_wrapper (#275) 
- *(metadata)* Define endpoint namespace SPEC and JSON Schema (#274) 

### 🧪 Testing

- *(metadata)* Add _metadata_helpers byte-identical drift test (#276) 
## [0.8.1] - 2026-08-06

### ⚙️ Miscellaneous Tasks

- Track issue priority via priority:* labels instead of body line (#269) 

### 🐛 Bug Fixes

- Correct wrong-order detection, 500 log attribution, and error-envelope stability 

### 💼 Other

- Bump version to 0.8.1 

### 📚 Documentation

- Update changelog 
## [0.8.0] - 2026-08-04

### Deprecate

- *(api)* Warn on request_model in favor of body (#228) 

### ⚙️ Miscellaneous Tasks

- Normalize imports and formatting after PR integration 
- *(deps)* Bump actions/stale from 10.4.0 to 11.0.0 
- *(deps)* Bump github/codeql-action/init from 4.37.1 to 4.37.3 (#248) 
- *(deps)* Bump actions/setup-node from 6.4.0 to 7.0.0 (#247) 
- *(deps)* Bump actions/checkout from 7.0.0 to 7.0.1 (#245) 
- *(deps)* Bump ruff from 0.15.22 to 0.16.0 (#244) 
- *(deps)* Bump actions/setup-python from 6.3.0 to 7.0.0 (#243) 
- *(worker)* Add nightly WorkerCompat matrix against azure-functions pre-release (#230) 

### 🐛 Bug Fixes

- *(errors)* Source-prefix error loc and correct PRD v2 syntax 
- *(decorator)* Warn instead of silently disabling on wrong order 
- *(pipeline)* Log response-validation 500s with exc_info 
- *(ci)* Replace fragile Core Tools apt install with pinned npm (#227) 

### 💼 Other

- Bump version to 0.8.0 
- Pin azure-functions>=1.17 and drop optional-import rule 

### 📚 Documentation

- Update changelog 
- *(agents)* Consolidate AGENT.md into AGENTS.md 
- Sync translated Quick Start with English README 
- Require translation sync in the same PR as English changes (Closes #241) (#242) 
- Merge redundant Features list into What it does (#240) 
- Add blank line after JSON block in Quick Start (#238) 
- Correct azure-functions-db description in ecosystem table (#236) 
- Trim Quick Start boilerplate and fold Before section (#233) (#234) 

### 🚀 Features

- *(testing)* Ship MockHttpRequest test helper 
- *(errors)* Add error_format_version stability field to error envelope 
- *(decorator)* Support status_code and public HttpError 
- *(api)* Export ValidationAdapter and PydanticAdapter 

### 🚜 Refactor

- *(adapter)* Hoist missing-body model to module constant 
- *(decorator)* Adopt canonical copy_identity_attrs helper (#231) (#232) 
- *(metadata)* Type the validation cross-package metadata contract (#229) 
## [0.7.7] - 2026-07-18

### ⚙️ Miscellaneous Tasks

- *(deps)* Bump github/codeql-action/analyze from 4.36.3 to 4.37.1 (#218) 
- *(deps)* Bump github/codeql-action/init from 4.36.3 to 4.37.1 (#216) 
- *(deps)* Bump actions/setup-python from 6.2.0 to 6.3.0 (#206) 
- *(deps)* Bump softprops/action-gh-release from 3.0.1 to 3.0.2 (#213) 
- *(deps)* Bump actions/stale from 10.3.0 to 10.4.0 (#214) 
- *(deps)* Bump ruff from 0.15.20 to 0.15.22 (#215) 
- *(deps)* Bump mypy from 2.1.0 to 2.3.0 (#217) 
- *(ci)* Pin external actions to commit SHAs and document policy (#204) 
- *(deps)* Bump github/codeql-action init+analyze to v4.36.3 (#202) 
- *(deps)* Bump actions/checkout from 6 to 7 (#196) 
- *(deps)* Bump softprops/action-gh-release from 3.0.0 to 3.0.1 (#198) 
- *(deps)* Bump ruff from 0.15.16 to 0.15.20 (#199) 
- *(deps)* Bump codecov/codecov-action from 6.0.1 to 7.0.0 (#194) 
- *(deps)* Bump mypy from 2.0.0 to 2.1.0 (#177) 
- *(deps)* Bump ruff from 0.15.12 to 0.15.16 (#189) 
- *(deps)* Bump github/codeql-action from 4.35.4 to 4.36.2 (#188) 
- *(deps)* Bump codecov/codecov-action from 6.0.0 to 6.0.1 (#182) 
- *(deps)* Bump actions/stale from 10.2.0 to 10.3.0 (#181) 

### 💼 Other

- Bump version to 0.7.7 

### 📚 Documentation

- Update changelog 
- Add e2e_app README, verify links, and substantiate Azure claim (#220) 
- Correct pipeline sequence diagram and add README flow diagram (#221) 
- Add discoverability metadata (pepy badge + llms.txt) (#226) 
- *(ci)* Document e2e-azure OIDC federated credential setup (#192) 
- Fix stale llms metadata and codecov badge (#191) 

### 🚜 Refactor

- *(pipeline)* Decouple adapter contract and harden worker-compat (#210) (#224) 

### 🧪 Testing

- Unskip error-location test and add shared conftest fixtures (#222) 
## [0.7.6] - 2026-05-23

### 🐛 Bug Fixes

- *(decorator)* Isolate wrapper __dict__ from func to prevent metadata leak 

### 💼 Other

- Bump version to 0.7.6 

### 📚 Documentation

- Update changelog 
## [0.7.5] - 2026-05-14

### ⚙️ Miscellaneous Tasks

- *(deps)* Bump mypy from 1.20.2 to 2.0.0 
- *(deps)* Bump ruff from 0.15.11 to 0.15.12 
- *(deps)* Bump github/codeql-action from 4.35.2 to 4.35.4 
- *(release)* Fix changelog template and decouple version test from literals 

### 💼 Other

- Bump version to 0.7.5 

### 📚 Documentation

- Update changelog 
- *(agents)* Remove stale manual version-test instruction 
- Fix ecosystem table names, badges, and Part of intro line 
- Mark cookbook as dogfood, fix ecosystem table description 
- Fix ecosystem table — add knowledge row, fix labels and links 

### 🧪 Testing

- Raise coverage to 95%+ and enforce via AGENTS.md and pyproject.toml 
## [0.7.4] - 2026-04-30

### 🐛 Bug Fixes

- Handle FunctionBuilder from azure-functions SDK in validate_http decorator (#173) 

### 📚 Documentation

- *(agents)* Add Issue Conventions section to AGENTS.md 
## [0.7.3] - 2026-04-26

### ⚙️ Miscellaneous Tasks

- *(deps)* Bump mypy from 1.20.1 to 1.20.2 (#166) 
- Replace stale repo-slug links and broken badge references (#171) 
- *(deps)* Bump github/codeql-action from 4.35.1 to 4.35.2 
- *(deps)* Bump mypy from 1.20.0 to 1.20.1 
- *(deps)* Bump softprops/action-gh-release from 2.6.1 to 3.0.0 
- *(deps)* Bump actions/upload-artifact from 7.0.0 to 7.0.1 
- *(deps)* Bump ruff from 0.15.10 to 0.15.11 

### 💼 Other

- Bump version to 0.7.3 and align test assertion 

### 📚 Documentation

- Update changelog 
- Explain repo (-python) vs PyPI (no suffix) vs import naming (#172) 
- Fix GitHub Pages base URL after repo rename (#170) 

### 🚜 Refactor

- Remove redundant metadata tests, consolidate into test_toolkit_metadata 
## [0.7.1] - 2026-04-10

### ⚙️ Miscellaneous Tasks

- *(deps)* Bump actions/github-script from 8.0.0 to 9.0.0 (#147) 
- *(deps)* Bump softprops/action-gh-release from 2.2.2 to 2.6.1 (#146) 
- Bump ruff from 0.15.9 to 0.15.10 (#150) 

### 🐛 Bug Fixes

- Strengthen merge regression tests to seed metadata before decoration (#158) 

### 💼 Other

- Bump version to 0.7.1 

### 📚 Documentation

- Update changelog 
- Apply Oracle review fixes to Before/After section (#152) 
- Standardize ecosystem table in README 

### 🚀 Features

- Expose ValidationMetadata for OpenAPI bridge integration (#153) 

### 🚜 Refactor

- Rename metadata attr to _azure_functions_metadata (#157) 

### 🧪 Testing

- Add dedicated toolkit metadata convention tests 
## [0.7.0] - 2026-04-07

### ⚙️ Miscellaneous Tasks

- Add automatic GitHub Release creation on tag push (#112) 
- *(deps)* Bump github/codeql-action from 4.34.1 to 4.35.1 (#113) 
- *(deps)* Bump mypy from 1.19.1 to 1.20.0 (#114) 
- *(deps)* Bump ruff from 0.15.8 to 0.15.9 (#115) 

### 🐛 Bug Fixes

- Align terminology with Oracle-reviewed openapi PR #146 
- Apply Oracle terminology — 'runtime exposure' for cross-repo consistency 
- Switch Mermaid fence format to fence_div_format for rendering 
- Add type annotation to caplog parameter for mypy strict mode (#120) 
- Handle custom error formatter exceptions safely (#119) 
- Replace internal missing-body validation construction (#118) 

### 💼 Other

- Bump version to 0.7.0 

### 📚 Documentation

- Update changelog 
- Document ValidationMetadata and get_validation_metadata public API 
- Add llms.txt for LLM-friendly documentation (#141) (#142) 
- Normalize storage naming rule to use en-dash (3–24) 
- Rewrite deployment guide for developer-friendly Azure Functions experience 
- Fix invalid-JSON status code (422→400) and add Azure verification note (#137) 
- Add Azure-verified sample output to README (#136) 
- Add deployment guide with validation examples (#134) 
- Align ecosystem positioning with toolkit restructuring 
- Pin Mermaid JS version and add site_url 
- Standardize architecture.md sections and fix factual accuracy (#127) 
- Add architecture diagram, MS Learn sources, and cross-repo See Also links (#125) 
- Add release process to AGENTS.md 

### 🚀 Features

- Write convention-based _azure_functions_toolkit_metadata for toolkit interop 
- Expose ValidationMetadata for OpenAPI bridge integration (#143) 

### 🧪 Testing

- Update version assertion to 0.7.0 for upcoming release 
## [0.6.0] - 2026-03-29

### ⚙️ Miscellaneous Tasks

- Release v0.6.0 
- *(deps)* Bump github/codeql-action from 4.33.0 to 4.34.1 (#96) 
- *(deps)* Bump ruff from 0.15.7 to 0.15.8 (#95) 
- *(deps)* Bump anchore/sbom-action from 0.23.1 to 0.24.0 (#94) 
- *(deps)* Bump codecov/codecov-action from 5.5.3 to 6.0.0 (#93) 
- Use standard pypi environment name for Trusted Publisher 
- Rename publish environment from production to release 
- Rename release.yml to publish-pypi.yml 

### 📚 Documentation

- Update README with Azure Functions Python DX Toolkit branding 

### 🚀 Features

- Normalize error paths in validation pipeline (#104) 
- Support broader return types in response serialization (#102) 
- Cache TypeAdapter at decoration time to avoid per-request allocation (#101) 

### 🧪 Testing

- Add docs-runtime sync verification for README examples (#110) 
- Add golden snapshot tests for error response shapes (400/422/500) (#109) 
## [0.5.7] - 2026-03-21

### ⚙️ Miscellaneous Tasks

- Release v0.5.7 
- Remove nonexistent docs/agent-playbook.md ref from AGENTS.md, standardize .gitignore (#88) 
- Fix ruff version, coverage threshold, pre-commit refs, mkdocstrings version, add CodeQL and codecov (#87) 
- *(deps)* Bump azure/login from 2.3.0 to 3.0.0 (#83) 
- *(deps)* Bump github/codeql-action from 4.32.6 to 4.33.0 (#84) 
- *(deps)* Bump codecov/codecov-action from 5.5.2 to 5.5.3 (#85) 
- *(deps)* Bump ruff from 0.15.6 to 0.15.7 (#86) 
- *(deps)* Bump anchore/sbom-action from 0.23.0 to 0.23.1 (#78) 
- *(deps)* Update mkdocstrings[python] requirement from <1.0 to <2.0 (#80) 
- *(deps)* Bump ruff from 0.15.5 to 0.15.6 (#81) 

### 🐛 Bug Fixes

- Clear wrapper __annotations__ to prevent FunctionLoadError on Azure 
- *(e2e)* Build local wheel and pre-install with --no-build to avoid PyPI stale version 
- Set __signature__ on wrapper to hide **_kw from Azure Functions worker 
- *(e2e)* Add [DIAG] module-level logging to diagnose empty _function_builders on Azure 
- *(e2e)* Switch to remote build deployment to fix azure namespace package conflict 
- *(e2e)* Switch to local build deployment and add Application Insights diagnostics 
- *(ci)* Add az webapp log to capture worker errors in e2e workflow 
- *(e2e)* Remove 'from __future__ import annotations' from function_app.py 

### 📚 Documentation

- Add mermaid diagrams to architecture and README 
- Add mermaid support to mkdocs configuration 
## [0.5.6] - 2026-03-17

### 🐛 Bug Fixes

- Remove __annotations__ copy in _make_wrapper to prevent NameError in Azure Functions worker 
- *(ci)* Add environment: azure-e2e to e2e workflow for OIDC tag support 
## [0.5.5] - 2026-03-17

### 🐛 Bug Fixes

- Replace exec()-based wrapper with closure to fix Azure Functions registration 
- *(e2e)* Use PydanticAdapter directly in e2e_app to avoid decorator Azure registration issue 
## [0.5.4] - 2026-03-16

### ⚙️ Miscellaneous Tasks

- Trigger e2e only on release tag push (v*) 

### 🐛 Bug Fixes

- Remove __wrapped__ from validate_http wrapper to fix Azure Functions worker registration 
- *(e2e)* Pin pydantic<2.12 in e2e_app, improve log capture in workflow 

### 📚 Documentation

- Add real Azure e2e test section to testing.md and CHANGELOG 

### 🚀 Features

- *(e2e)* Use @validate_http decorator directly in e2e app, bump to v0.5.3 
## [0.5.3] - 2026-03-16

### ⚙️ Miscellaneous Tasks

- Upgrade GitHub Actions to Node.js 24 compatible versions 
- Probe5 — direct adapter API, no @validate_http decorator 
- Probe4 — full function_app with @validate_http 
- Probe3 — pydantic models only, no decorator apply 
- Import probe — report azure_functions_validation import error via health 
- Minimal probe — health only, no library import 
- *(e2e)* Add host/status + Kudu logstream diagnostics, enable AppInsights 
- *(e2e)* Minimal probe build to isolate infra vs library import failure 
- Enforce coverage fail_under = 97 
- Add keywords to pyproject.toml 
- Add AGENTS.md, Typing classifier, test_public_api, Dev Status 4-Beta, .venv-review in .gitignore 

### 🐛 Bug Fixes

- Restore correct co_argcount in @validate_http wrapper for Azure Functions worker 
- *(e2e)* Add import error capture for diagnostics, revert to --build remote 
- *(e2e)* Disable SCM_DO_BUILD_DURING_DEPLOYMENT before --no-build publish 
- *(e2e)* Switch to local build to eliminate oryx pydantic resolution 
- Restore full validation e2e app with pydantic<2.10 pin 
- Add log capture step and startup log to diagnose worker initialization failure 
- Pin pydantic<2.10 in e2e_app to avoid typing-inspection incompatibility on Azure Functions host 
- Add restart step after deploy to force function discovery on Consumption plan 
- Add post-deploy wait and status probe for Consumption cold-start diagnosis 
- Extend warmup timeout to 300s for Consumption plan cold starts 
- Fix e2e warmup to wait for 200 instead of non-5xx 
- Add --no-cov and pytest-html artifact to e2e workflow 

### 🚀 Features

- *(e2e)* Full function_app without try/except guard 
- Add real Azure e2e tests and CI workflow 
## [0.5.2] - 2026-03-15

### ⚙️ Miscellaneous Tasks

- Add production environment to release.yml for trusted publishing 

### 💼 Other

- Bump version to 0.5.2 

### 📚 Documentation

- Remove openapi pairing references from documentation 
- Remove openapi integration sections from DESIGN.md and PRD.md 

### 🚀 Features

- Add py.typed marker for PEP 561 compliance (#82) 
## [0.5.1] - 2026-03-14

### ⚙️ Miscellaneous Tasks

- Update pre-commit hook versions and unify forbid-korean targets 

### 🎨 Styling

- Unify tooling — remove black, standardize pre-commit and Makefile 
- Modernize type annotations to PEP 604 

### 🐛 Bug Fixes

- Harden error handling and sanitize server error responses 
- Use absolute GitHub URL for CODE_OF_CONDUCT link in contributing docs 

### 💼 Other

- Bump version to 0.5.1 

### 📚 Documentation

- Overhaul documentation to production quality 
- Sync translated READMEs (ko, ja, zh-CN) with English 
- Unify README — Title Case H1, manual Python badge, add Ecosystem, reorder sections 
- Add example-first design section to PRD 
- Fix stale tool versions in contributing.md and development.md 
- Fix stale test counts, tool versions, and missing CRUD entry across docs 
- Align documentation with v0.5.0 API and add CRUD example page 
- Add CRUD API example with smoke tests 
- Expand example pages and installation with working code 
- Elevate validation documentation to production quality 
- Add localized README translations 
- Replace openapi_aligned_validation reference with custom_error_handler in index 
- *(examples)* Replace stale openapi_aligned_validation with custom_error_handler 
- *(readme)* Move disclaimer before license section 
- *(readme)* Add Microsoft trademark disclaimer 

### 🚜 Refactor

- Use TypeAdapter and pass through native Pydantic error types 

### 🧪 Testing

- Cover UnicodeDecodeError, error hierarchy branches, and 500 sanitization 
## [0.5.0] - 2026-03-11

### ⚙️ Miscellaneous Tasks

- Remove invalid secrets reference from workflow if condition 
- Do not fail build on codecov upload errors 
- Restore validation lint and test hygiene 
- Add pytest-anyio to dev deps and include test app in pythonpath 
- Use trusted publishing for validation releases 
- Ci: 
- Support manual validation releases 
- Chore: 
- Remove validation scratch files 
- Pin validation docs dependencies 
- Align validation docs dependencies 
- Align validation maintenance workflows 
- Apply remaining dependabot updates 
- *(deps)* Bump ruff from 0.14.14 to 0.15.5 
- *(deps)* Bump black from 26.1.0 to 26.3.0 
- Align tooling and repository maintenance 
- Align workflows and tooling 

### 🐛 Bug Fixes

- Correct _map_error_type inversion for greater_than/less_than mappings 
- Align tests with updated openapi examples and registry specificity 
- Remove unused imports in test files 
- Prevent serialize() infinite recursion and fix TypeError message 
- Handle generic response models in validate_http 
- Prevent caller kwargs from overwriting validated inputs 
- Resolve HttpRequest from keyword arguments 
- Raise ResponseValidationError and fix adapter type hints and error mapping 
- Improve error handler registry to prefer most specific exception type 
- Remove no-op try/except wrapper from parse_inputs 
- Support async validation handlers without asyncio.run 
- Guard against request param name conflicting with injected inputs 
- Relax HttpRequest handler signature constraints 
- Allow dependabot branch names 

### 📚 Documentation

- *(changelog)* Add v0.5.0 release notes 
- *(readme)* Align Features and Why-Use-It with public API (validate_http, ErrorFormatter, ResponseValidationError) 
- *(readme)* Replace OpenAPI-scoped pain point with validation-scoped wording 
- Update api.md and DESIGN.md for v0.5.0 module structure 
- *(prd)* Rewrite PRD for v0.4 scope 
- Update openapi example with bridge helper usage 
- Document package ownership boundary and expand API reference 
- Expand focused validation example docs 
- Docs: 
- Docs: 
- Expand validation example coverage 
- Strengthen validation README problem framing 
- Capture validation improvement priorities 
- Docs: 
- Standardize repository planning documents 
- Slow down validation demo and add final snapshot 
- Fix validation demo rendering workflow 
- Use workspace-based validation demo setup 
- Refine validation demo output 
- Simplify validation demo scenario 
- Add README validation demo 
- Document validation example policy 
- Position validation for Azure Functions Python v2 
- Refresh documentation structure 

### 🚀 Features

- Reduce public API to validation core for v0.4.0 
- Add OpenAPI bridge helper and multi-source validation support 
- Define validation contract metadata helpers 

### 🚜 Refactor

- Split decorator into pipeline/errors modules for v0.5.0 
- Align OpenAPI helpers with validation metadata 
- Use validated body params and remove sys.path hacks in tests 
- Remove dead code and expand openapi validation examples 
- Reuse parsed request inputs in validation decorator 

### 🧪 Testing

- Achieve 97% coverage with comprehensive test additions 
- Add complex validation example coverage 
- Raise validation coverage for adapter paths 
- Cover validation example app 
- Improve contract coverage and logging behavior 
## [0.3.0] - 2026-01-31

### ⚙️ Miscellaneous Tasks

- Bump version to 0.3.0 and complete v0.3 features 
- Bump version to 0.2.0 and establish version management 
- Update package version to 0.1.0 and export public API (#27) 
- Update condition for codecov upload 
- *(deps)* Bump ruff from 0.14.13 to 0.14.14 
- Add GitHub templates (#12) 
- Add CI workflow (#9) 
- Add repo tooling (#8) 
- Scaffold package layout (#7) 

### 🐛 Bug Fixes

- Resolve code quality issues in HTTP validation implementation 

### 📚 Documentation

- Add process improvement documentation 
- Update PRD and TDD based on feedback 
- Add project metadata (#10) 
- Clarify PRD injection rules 
- Update PRD error handling 
- Add initial PRD 

### 🚀 Features

- Add contract testing utilities MVP 
- Add OpenAPI integration utilities for 422 error schemas 
- Add global error handler registration 
- Add custom error formatter hook 
- Implement comprehensive HTTP validation for Azure Functions 
- Implement core validation adapter with Pydantic v2 
- *(docs)* Create Technical Design Document 

### 🚜 Refactor

- Move json import to top level per code review 

### 🧪 Testing

- Fix failing tests and improve code quality 
- Add scaffolding (#11)
