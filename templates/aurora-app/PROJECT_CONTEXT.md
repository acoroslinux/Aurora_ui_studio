# Application project context

This is a fresh application project using Aurora UI, a Python API for modern Qt Quick desktop interfaces. Install the matching library on the Debian host using `aurora-ui-studio_1.0.0~rc2_all.deb`. Its Python import is `aurora_ui`.

The application can be developed independently of the library repository and the conversation in which that library was created. `AGENTS.md` explains the API conventions and runtime. `docs/aurora-ui/` contains the portable English reference.

The current `app.py` is a minimal running starter, with a main window, card, text input, live binding and notification. It performs no application-data writes. Product requirements will be provided in the new conversation; replace or extend this starter to implement them.

All authored product text, documentation and code comments should be in English. Preserve user-entered content as provided.

## Start a new conversation

After opening this project directory, a suitable first instruction is:

> Read AGENTS.md and PROJECT_CONTEXT.md, then use the bundled Aurora UI reference. Build the application described below with the installed Aurora UI API and keep the interface in English.

Follow that instruction with the application's actual purpose and requested features. No previous chat transcript needs to be copied.

## Verify the installation

```bash
/usr/bin/python3 -c 'import aurora_ui; print(aurora_ui.__file__)'
dpkg-query -W aurora-ui-studio
/usr/bin/python3 app.py
```
