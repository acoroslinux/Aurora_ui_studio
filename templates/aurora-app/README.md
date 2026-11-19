# Aurora application starter

A standalone project for the system-installed Aurora UI 1.0.0rc1 API. It does not depend on the original library checkout or its conversation history.

## Run

```bash
/usr/bin/python3 app.py
```

The `aurora-ui-studio` Debian package supplies the library and Qt dependencies. If using a virtual environment, create it with `--system-site-packages` so it can see apt-installed modules.

For an offscreen smoke check:

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software /usr/bin/python3 app.py --smoke-test
```

## Continue development

Open this directory as the new project. `AGENTS.md` provides instructions for a coding assistant; `PROJECT_CONTEXT.md` explains the starting point and supplies a prompt for a fresh conversation. Add your actual application requirements to that conversation.

Use English for the application interface, messages and documentation. No application domain or storage behavior is assumed by the starter.

## Reference

The bundled [API reference](docs/aurora-ui/api.md) and [professional features guide](docs/aurora-ui/professional.md) cover the available controls and their contracts. Other guides in that directory cover data, paging, navigation, settings, closing and distribution. The system installation also provides documentation under `/usr/share/doc/aurora-ui-studio/` and examples under `/usr/share/aurora-ui/examples/`.

The exported starter archive also includes the offline HTML portal under `docs/aurora-ui/html/index.html`. The installed portal opens with `aurora-ui-studio --docs`. The candidate remains a prerelease; consult the production readiness guide.
