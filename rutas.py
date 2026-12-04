# ============================================================
# RUTAS DEL PROYECTO
# ============================================================

import os
import sys


def obtener_base_dir():
    """
    Devuelve la carpeta raíz del proyecto.

    En desarrollo:
        carpeta donde está rutas.py

    En EXE:
        carpeta donde está el .exe
    """

    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))

    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = obtener_base_dir()

# ============================================================
# RUNTIME
# ============================================================

RUNTIME_DIR = os.path.join(
    BASE_DIR,
    "runtime"
)

# ============================================================
# NODE
# ============================================================

NODE_DIR = os.path.join(
    RUNTIME_DIR,
    "node"
)

NODE_EXE = os.path.join(
    NODE_DIR,
    "node.exe"
)

NPM_CMD = os.path.join(
    NODE_DIR,
    "npm.cmd"
)

# ============================================================
# APPIUM
# ============================================================

APPIUM_DIR = os.path.join(
    RUNTIME_DIR,
    "appium"
)

APPIUM_COMMAND = os.path.join(
    APPIUM_DIR,
    "node_modules",
    ".bin",
    "appium.cmd"
)

APPIUM_HOME = APPIUM_DIR

# ============================================================
# ANDROID / ADB
# ============================================================

ANDROID_DIR = os.path.join(
    RUNTIME_DIR,
    "android"
)

# ============================================================
# PLATFORM TOOLS
# ============================================================

PLATFORM_TOOLS_DIR = os.path.join(
    ANDROID_DIR,
    "platform-tools"
)

ADB_EXE = os.path.join(
    PLATFORM_TOOLS_DIR,
    "adb.exe"
)

# ============================================================
# BUILD TOOLS
# ============================================================

BUILD_TOOLS_DIR = os.path.join(
    ANDROID_DIR,
    "build-tools",
    "36.0.0"
)

AAPT2_EXE = os.path.join(
    BUILD_TOOLS_DIR,
    "aapt2.exe"
)