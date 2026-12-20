#!/usr/bin/env python3
# Bubbler - Copyright (C) 2026 InPoint Automation Sp. z o.o.
# Licensed under the GNU General Public License v3 or later; see LICENSE.
#
# Portable archive
from __future__ import annotations

import os
import platform
import re
import stat
import sys
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "bin"

_txt = (REPO / "bubbler" / "common.py").read_text(encoding="utf-8")
_m = re.search(r'^APP_NAME\s*=\s*"([^"]*)"', _txt, re.MULTILINE)
NAME = _m.group(1) if _m else "Bubbler"

_OS_TAG = {"Windows": "windows", "Linux": "linux", "Darwin": "macos"}


def archive_name(osname: str) -> str:
    tag = _OS_TAG.get(osname, osname.lower())
    # tar.gz keeps exec bit
    ext = ".zip" if osname == "Windows" else ".tar.gz"
    return f"{NAME}-{tag}-portable{ext}"


def _zip(src: Path, out: Path, top: str) -> None:
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as z:
        for p in sorted(src.rglob("*")):
            if p.is_dir():
                continue
            z.write(p, f"{top}/{p.relative_to(src).as_posix()}")


def _tgz(src: Path, out: Path, top: str) -> None:
    with tarfile.open(out, "w:gz", compresslevel=6) as t:
        t.add(src, arcname=top)


def make_portable(src: Path, out_dir: Path, osname: str) -> Path:
    """Archive src"""
    out = out_dir / archive_name(osname)
    if out.exists():
        out.unlink()
    if osname == "Windows":
        _zip(src, out, NAME)
    else:
        _tgz(src, out, NAME)
    return out


def main() -> int:
    osname = platform.system()
    if osname == "Darwin":
        print("macOS ships the app in a .dmg.")
        return 0
    src = BIN / f"{NAME}.dist"
    exe = src / (f"{NAME}.exe" if osname == "Windows" else NAME)
    if not exe.is_file():
        print(f"ERROR: {exe} not found. Run build.py first.")
        return 1
    if osname != "Windows" and not os.access(exe, os.X_OK):
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    out = make_portable(src, BIN, osname)
    print(f"Portable archive: {out} ({out.stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
