# Contributing

Aurora UI is authored by Manuel Rosa and licensed under GPL-3.0-only. Contributions must be compatible with that license. Keep code, interface text, errors and documentation in English.

## Development setup

Use Python 3.10+ with PySide6 6.8+. The Debian packaging tools additionally use Python 3.11+ and dpkg-deb.

```bash
python -m pip install -e '.[dev]'
python -m pip install -r requirements-docs.txt -r requirements-quality.txt
python tools/quality.py --tests
```

For Debian's system Python, use an environment with `--system-site-packages` if you reuse apt-installed Qt. Documentation build tools are build-time dependencies only.

## Before submitting a change

1. Fix the problem with a focused change and appropriate behavior tests.
2. Run Ruff, Bandit, typing checks, the API contract and relevant tests. Use the full suite before a release.
3. Update documentation and runnable examples when behavior changes.
4. Review a contract change before using `tools/api_contract.py --update`; do not update it simply to silence an unexpected failure.
5. Keep generated artifacts, credentials, application data and local environments out of Git.

After editing the public API, regenerate stubs with `tools/generate_stubs.py` and validate consumer examples. Do not invent return types: align annotations with actual behavior. Maintain `.get()` defensive copies, atomic validation, source-coordinate table behavior and UI-thread ownership.

The Codeberg project already contains a placeholder Initial commit. The first implementation commit should preserve that history and include the reviewed project files, not reset or force-push it.

## Releases

Release candidates remain prereleases until all required gates in the production readiness guide are satisfied. Local offscreen screenshots are useful evidence, but do not replace supported compositor, real assistive-technology or clean-package lifecycle checks. Never describe a configured CI workflow as an executed result.
