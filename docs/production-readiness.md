# Production readiness and release gates

Aurora UI Studio **1.0.0** is the stable release. This page records the checks completed for the release and the boundaries that remain. A report produced locally does not prove that a remote GitHub Actions run or PyPI upload succeeded; those are verified separately after publishing.

## Ownership and licensing

Author and maintainer: **Manuel Rosa**, **manuelsilvarosa@gmail.com**. Project code, examples and documentation are licensed under **GPL-3.0-only**; see LICENSE and COPYRIGHT. Third-party dependencies retain their own licenses.

## Validated Linux targets

| Target | Evidence |
| --- | --- |
| Debian 13, Python 3.13, Qt/PySide6 6.8.2 | Full functional suite, visual regression, scale/keyboard probes, X11/XCB under Xvfb, and Wayland with headless Weston |
| Debian 12 and Ubuntu 24.04 | Installed PyPI wheel and created/closed a Qt Quick window in disposable containers |
| Arch Linux and Fedora | Installed PyPI wheel and created/closed a Qt Quick window in disposable containers |
| openSUSE Tumbleweed and Void Linux glibc | Installed PyPI wheel and created/closed a Qt Quick window in disposable containers |

Cross-distribution checks are headless smoke tests, not complete desktop qualification. Native runtime package names for each tested distribution are listed in [Linux distribution and installation](distribution.md). Void musl, physical Wayland/X11 desktops, Windows and macOS are outside the validated scope. The PyPI PySide6 binary wheels tested here target glibc.

FreeBSD and OpenBSD probes are configured in a separate workflow using each operating system's native PySide6 package. They are experimental until that workflow has completed successfully. These BSD jobs do not gate PyPI publication because they do not use the published Linux PySide6 wheel.

The Debian 13 UI probe covers both themes at scales 1, 1.25, 1.5 and 2. It checks text input, Tab/Space activation, a native accessible input name and chart keyboard activation. It does not certify screen-reader conformance, physical multi-monitor behavior or every compositor.

## Completed release checks

The release preparation ran the following checks against this source tree:

| Gate | Result |
| --- | --- |
| Functional suite | 197 tests passed |
| Ruff lint and formatting | Passed with the project-pinned Ruff version |
| Pylint | Passed with errors-only checks and Qt stub false positives disabled |
| Bandit | Passed; no findings in the source scan |
| Dependency audit | `pip-audit` found no known vulnerabilities in project dependencies |
| API contract and typing examples | Passed |
| Offline documentation build and link checks | Passed |
| Light/dark visual regression | Passed, zero changed pixels against reviewed baselines |
| Bounded native lifetime stress | Passed 100 iterations with 10,000 rows |
| Performance benchmark | Completed for 100,000 rows; results are environment-specific |
| X11/XCB and Wayland probes | Passed in the Debian 13 headless environments described above |
| PyPI wheel smoke tests | Passed in Debian 12, Ubuntu 24.04, Arch, Fedora, openSUSE Tumbleweed and Void glibc |
| Debian package lifecycle | Passed install, 0.15.0 → 1.0.0 upgrade, reinstall and purge in disposable Debian 13 |

These are bounded checks, not a guarantee of zero defects or universal performance. Dependency audits do not cover the host distribution's native libraries; install their security updates through the distribution.

## Reproduce quality checks

```bash
python -m pip install -r requirements-docs.txt -r requirements-quality.txt
python tools/quality.py --tests
```

The runner writes `artifacts/quality/checks.json` and per-check logs. Its `release_approved` field remains false because remote publication and manual assistive-technology/platform checks are separate. A missing tool or advisory service is not a pass.

## Package lifecycle

The Debian package is a system integration package for Debian's Python and Qt packaging. It is not a self-contained executable. The PyPI wheel installs Python dependencies, including PySide6, but still depends on compatible system graphics/font libraries. See [distribution instructions](distribution.md) for native package names and the cross-distro smoke test scope.

Before deploying an application, test installation and removal on a disposable clean target, then test on the actual desktop/compositor and assistive technology used by its audience. Keep backups for application data and define your application's own database migrations.

## API and maintenance policy

Public names in `aurora_ui.__all__` and their documented signatures are the supported API. In the 1.x series, compatible additions and fixes are expected; breaking changes require a major version and migration notes. Internal modules, `_` names, undocumented members and direct Qt objects accessed through `.native` are implementation- or platform-specific.

There is no contractual support period or response-time SLA. Report security issues privately using SECURITY.md and ordinary defects through the [GitHub issue tracker](https://github.com/acoroslinux/Aurora_ui_studio/issues).

## Online documentation

GitHub Pages deployment is handled by `.github/workflows/docs-pages.yml`. The repository must have **Settings → Pages → Build and deployment → Source** set to **GitHub Actions**. Confirm that deployment workflow after publishing; a local build or successful Git push alone does not establish that the site is live.
