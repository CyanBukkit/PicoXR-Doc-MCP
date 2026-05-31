# -*- coding: utf-8 -*-
"""Build a standalone Windows exe for the Pico XR docs MCP server."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
CONDA_PREFIX = Path(sys.prefix)
LIBRARY_BIN = CONDA_PREFIX / "Library" / "bin"


def run(cmd):
    print("+ " + " ".join(str(x) for x in cmd))
    env = os.environ.copy()
    env["PATH"] = str(LIBRARY_BIN) + os.pathsep + env.get("PATH", "")
    subprocess.check_call(cmd, cwd=str(ROOT), env=env)


def add_binary_args():
    args = []
    for dll_name in ["libssl-3-x64.dll", "libcrypto-3-x64.dll", "zlib1.dll"]:
        dll_path = LIBRARY_BIN / dll_name
        if dll_path.exists():
            args.extend(["--add-binary", f"{dll_path};."])
    return args


def main():
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "pyinstaller"])
    run([
        sys.executable,
        "-m",
        "PyInstaller",
        "--clean",
        "--onefile",
        "--name",
        "pico-xr-docs-mcp",
        "--add-data",
        "data;data",
        *add_binary_args(),
        "server.py",
    ])
    print("\nDone: dist/pico-xr-docs-mcp.exe")


if __name__ == "__main__":
    main()
