#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
set -eu

SOURCE_DIR=$(pwd)
if [ -r /etc/os-release ]; then
    . /etc/os-release
else
    echo "Cannot identify distribution: /etc/os-release is missing" >&2
    exit 2
fi

case "$ID" in
    debian|ubuntu)
        apt-get update
        DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
            python3 python3-pip python3-venv libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 \
            libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 \
            libxcb-xkb1 libx11-xcb1 libdbus-1-3 libfontconfig1 libfreetype6 libglib2.0-0 \
            libxrender1 libxi6 libgssapi-krb5-2
        PYTHON=python3
        ;;
    arch)
        pacman --noconfirm -Syu python python-pip libglvnd libxkbcommon xcb-util-cursor krb5 \
            fontconfig freetype2 glib2 dbus libx11 libxcb mesa
        PYTHON=python
        ;;
    fedora)
        dnf -y install python3 python3-pip libglvnd-glx libglvnd-egl libxkbcommon-x11 \
            xcb-util-cursor krb5-libs fontconfig freetype glib2 dbus-libs libX11-xcb libxcb \
            mesa-libEGL mesa-libGL
        PYTHON=python3
        ;;
    opensuse-tumbleweed)
        zypper --non-interactive refresh
        zypper --non-interactive install --no-recommends python313 python313-pip Mesa-libEGL1 \
            Mesa-libGL1 libxkbcommon0 libxcb-cursor0 krb5 fontconfig libglib-2_0-0 \
            libgthread-2_0-0 dbus-1 libX11-xcb1 libxcb1 libX11-6
        PYTHON=python3.13
        ;;
    void)
        xbps-install -Syu python3 python3-pip libglvnd libxkbcommon libxkbcommon-x11 libxcb \
            mit-krb5-libs fontconfig freetype glib dbus libX11 xcb-util-cursor mesa
        PYTHON=python3
        ;;
    *)
        echo "Unsupported smoke-test distribution: $ID" >&2
        exit 2
        ;;
esac

"$PYTHON" -m venv /tmp/aurora-wheel-smoke
/tmp/aurora-wheel-smoke/bin/python -m pip install --disable-pip-version-check "$SOURCE_DIR"
cd /tmp
QT_QPA_PLATFORM=offscreen /tmp/aurora-wheel-smoke/bin/python "$SOURCE_DIR/tools/wheel_smoke.py"
