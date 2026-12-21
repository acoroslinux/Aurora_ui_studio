# Security policy

## Supported release scope

Aurora UI Studio 1.1.0 is a stable feature release validated for Debian 13 x86-64 with Python 3.13 and Qt/PySide6 6.8.2. This does not constitute a security certification. The supported target and remaining security boundaries are recorded in `docs/production-readiness.md`.

## Reporting a vulnerability

Report suspected vulnerabilities privately to Manuel Rosa at **manuelsilvarosa@gmail.com**. Include the affected version, platform, a minimal reproducer and the impact you observed. Do not post credentials, private application data or an unredacted database in a public issue. No response-time guarantee is currently offered.

## Trust boundaries

- Application Python code and Markdown documentation sources are trusted code/build input.
- Component state is validated data, not executable QML. Do not replace this boundary with evaluation of user-supplied Python/QML.
- Run filesystem/network/database work with the application's privileges and validate domain data in the application service.
- Qt image codecs, native dialogs and remote resources remain subject to Qt/platform security updates. Install distribution security updates and review dependencies before shipping.
- Settings stores ordinary JSON preferences, not encrypted secrets or a credential vault.
- The inventory reference is optional source-only code and is excluded from Debian, wheel and source distributions.

## Checks and their limits

`tools/quality.py` runs Ruff, Bandit, public contract checks, typing examples and a repository secret-pattern scan. Dependency auditing uses pip-audit when installed and online advisory data is reachable. Missing tools or unavailable advisory data are recorded as blockers, never a successful audit. Bandit focuses on Python sources, not a complete audit of Qt binaries or native plugins.

`requirements-quality.txt` lists the check tools. The Python dependency audit does not replace the operating system's native Qt/security update process. Passing static checks does not certify that an application is free of vulnerabilities.
