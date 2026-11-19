# Production readiness and release gates

Aurora UI **1.0.0rc2** is a release candidate, not an approved stable release. The candidate makes release checks reproducible and records limits explicitly. A configured workflow or a generated report is not proof that an external platform check ran.

## Ownership and licensing

Author and maintainer: **Manuel Rosa**, **manuelsilvarosa@gmail.com**. Project code, examples and documentation are licensed under **GPL-3.0-only**; see the complete LICENSE and COPYRIGHT files in the repository/distribution. Third-party dependencies retain their own licenses.

## Target matrix

| Target | Local evidence | Required before stable support |
| --- | --- | --- |
| Debian, Python 3.13, Qt 6.8.2, offscreen/software | Automated suite and scale/keyboard probes | Maintain a green repeatable gate |
| X11/xcb and display scales 1–2 | Probe implemented; local Xvfb cannot bind sockets in this session | Run the probe in a permitted X11/Xvfb environment |
| Wayland | Headless Weston runner implemented; Weston unavailable locally | Install the qt6-wayland platform plugin and run on Weston and an actual target desktop compositor |
| Python 3.10/3.13, Qt 6.8.3 and current compatible Qt | Forgejo matrix prepared | Execute on a configured CI runner and resolve failures |
| Windows/macOS | No supported-release evidence | Outside the first stable support declaration |

The local offscreen probe covers both themes at 1, 1.25, 1.5 and 2 device scale factors. It checks text input, Tab/Space activation, a native accessible input name and chart keyboard activation. It does not establish physical multi-monitor or screen-reader behavior.

## Required stable-release gates

| Gate | Evidence or command | Status at preparation |
| --- | --- | --- |
| Functional behavior | `python -m pytest -q` | Executed locally; retain the final report |
| Lint/format | Ruff check and format check | Executed locally |
| Python security patterns | Bandit over `src/` | Executed locally, including the optional source-only reference |
| Secret patterns | `python tools/check_secrets.py` | Repository scan; not a credential-safety certification |
| Dependency vulnerabilities | pip-audit with reachable advisory service | Blocked locally: tool unavailable/network restricted |
| API compatibility | Deterministic `tools/api_contract.py` snapshot | Cross-process stability regression test |
| Consumer typing | Valid and intentionally invalid Pyright examples | Executed with the system interpreter; Qt typing coverage depends on installed stubs |
| Offline documentation | Build, link/fragment checks, downloadable recipe smoke checks | Executed locally |
| Visual regression | Environment-matched reviewed light/dark baselines | Compare with `tools/visual_regression.py`; mismatches require review |
| Repeated native lifetimes | `tools/stress.py` | Bounded test, not prolonged real-user usage |
| Performance | `tools/benchmark.py` | Measurements recorded; no universal throughput guarantee |
| Package install/reinstall/purge | `tools/deb_lifecycle.py` in disposable Debian container | RC1 installation, upgrade, removal and reinstallation confirmed by the maintainer on the existing Debian host; clean-ISO validation deferred until the AçorOS builder is ready |
| Real prior-release upgrade | Same tool with `--previous previous-release.deb` | Requires the actual previous artifact and disposable target |
| Keyboard/assistive technology | Target desktop and screen reader | Manual sign-off required |
| CI execution | `.forgejo/workflows/quality.yml` | Requires repository Actions and a trusted registered runner |
| Remote source and documentation deployment | Verified push/deployment result | Main and pages branches pushed; online documentation confirmed by the maintainer |

Statuses must be updated from actual evidence. Do not mark the release stable while a required gate is unavailable or failing. Prefer a narrower explicit supported matrix to an untested broad claim.

## Run quality checks

```bash
python -m pip install -r requirements-docs.txt -r requirements-quality.txt
python tools/quality.py --tests
```

The runner writes `artifacts/quality/checks.json` and per-check logs. Missing tools/advisory access are blockers, not green checks. For a nonstandard Ruff location, set `AURORA_RUFF_BIN` to its executable. `release_approved` remains false because manual/platform gates require separate recorded sign-off.

## Performance and memory

```bash
python tools/benchmark.py --rows 100000 --iterations 3
python tools/benchmark.py --rows 100000 --iterations 1 --trace-memory \
  --output artifacts/quality/benchmarks-instrumented.json
python tools/stress.py --iterations 100 --rows 10000
```

Allocation tracing changes timing significantly. Compare only matching workloads, instrumentation modes, platforms and hardware. Plain timing runs record process peak RSS; tracing runs additionally record Python allocation peaks. Native Qt allocations are not fully represented by tracemalloc.

The bounded stress tool repeatedly creates/disposes applications, filters/sorts/edits models and adds/removes native fragments. A post-warmup RSS budget is configurable; success does not prove the absence of leaks in every workflow. Keep real-user soak testing as a separate gate.

For large or remote datasets, perform global filtering/sorting in the data provider and page the results. Local model operations remain synchronous and can block the UI on large datasets.

## Clean Debian lifecycle

Use an isolated disposable Docker container, never your workstation:

```bash
docker run --rm -e AURORA_DISPOSABLE_CONTAINER=1 \
  -v "$PWD:/source:ro" -w /source debian:13 \
  sh -c 'apt-get update && apt-get install -y python3 && python3 tools/deb_lifecycle.py --package /source/dist/aurora-ui-studio_1.0.0~rc2_all.deb --previous /source/dist/aurora-ui-studio_0.15.0_all.deb'
```

Provide real artifact paths. Without `--previous`, the tool tests install/reinstall/purge and explicitly reports upgrade as not run. The environment flag/root/container checks are safeguards, not permission to use a valuable existing container. Docker must be available and the host must allow the daemon connection; it is not usable in this session.

## API and maintenance policy

The release candidate can still receive reviewed breaking fixes. Before 1.0 stable, finalize the exported surface and record any migration requirements. After stable approval, target semantic versioning: backward-compatible fixes in patch releases, compatible additions in minor releases, and incompatible changes in a major release with migration notes. Internal modules, `_` names and direct native Qt integration are not covered by the same portability promise.

There is no current contractual support period or response-time SLA. Report vulnerabilities privately using SECURITY.md and ordinary defects through the Codeberg issue tracker.

## Online documentation

The maintainer has confirmed that the RC1 documentation is online at https://manuelr1.codeberg.page/aurora-ui-studio/. The RC2 documentation is built locally with the candidate; confirm its version when updating the public site.

A separate Site identity has been reserved and the static source is prepared under the independent `website/` checkout, with its registered identity mirrored in `packaging/documentation-site.json`. It is not a live deployment until source synchronization and a successful deployment complete. No public URL should be advertised as live based only on registration.

The repository can alternatively use Codeberg Pages. Its current service requires a git-pages webhook or an Actions deployment; simply pushing a `pages` branch is not sufficient to assume publication. See [Codeberg's Pages instructions](https://docs.codeberg.org/codeberg-pages/) and [runner requirements](https://docs.codeberg.org/ci/actions/).
