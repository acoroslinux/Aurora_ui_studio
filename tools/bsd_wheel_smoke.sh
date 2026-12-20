#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
set -eu

SOURCE_DIR=$(pwd)
case "$(uname -s)" in
    FreeBSD)
        sudo pkg update -f
        sudo pkg install -y python311 py311-pip py311-setuptools py311-pyside6
        PYTHON=python3.11
        ;;
    OpenBSD)
        sudo pkg_add -I python%3.13 py3-pip py3-setuptools pyside6
        PYTHON=python3.13
        ;;
    *)
        echo "Unsupported BSD smoke-test system: $(uname -s)" >&2
        exit 2
        ;;
esac

"$PYTHON" -m venv --system-site-packages /tmp/aurora-bsd-smoke
/tmp/aurora-bsd-smoke/bin/python -m pip install --disable-pip-version-check --upgrade setuptools
/tmp/aurora-bsd-smoke/bin/python -m pip install --disable-pip-version-check \
    --no-deps --no-build-isolation "$SOURCE_DIR"
cd /tmp
QT_QPA_PLATFORM=offscreen /tmp/aurora-bsd-smoke/bin/python "$SOURCE_DIR/tools/wheel_smoke.py"
