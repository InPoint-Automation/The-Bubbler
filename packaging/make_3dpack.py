#!/usr/bin/env python3
# Bubbler - Copyright (C) 2026 InPoint Automation Sp. z o.o.
# Licensed under the GNU General Public License v3 or later; see LICENSE.
#
# Python/OpenCASCADE.
from __future__ import annotations

import hashlib
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "bin"
WORK = BIN / "3dpack-build"

EMBED_VER = "3.12.10"
EMBED_URL = ("https://www.python.org/ftp/python/%s/python-%s-embed-amd64.zip"
             % (EMBED_VER, EMBED_VER))
EMBED_SHA = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"


def _const(path: Path, name: str) -> str:
    m = re.search(r'^%s\s*=\s*"([^"]*)"' % name,
                  path.read_text(encoding="utf-8"), re.MULTILINE)
    if not m:
        raise SystemExit("ERROR: %s not found in %s" % (name, path))
    return m.group(1)


STEP_PY = REPO / "bubbler" / "step.py"
LICENSES = REPO / "Third Party Licenses"
# OCP wheel carries none
PACK_LICENSES = ("ocp", "opencascade", "numpy", "python")
VERSION = _const(REPO / "bubbler" / "common.py", "VERSION")
STEP_PIN = _const(STEP_PY, "STEP_PIN")
PACK_ZIP = _const(STEP_PY, "PACK_ZIP")
PACK_TOP = _const(STEP_PY, "PACK_TOP")
VERSION_FILE = _const(STEP_PY, "VERSION_FILE")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def patch_pth(root: Path) -> None:
    for pth in root.glob("python*._pth"):
        lines = pth.read_text(encoding="utf-8").splitlines()
        lines = [ln for ln in lines if ln.strip() not in
                 ("#import site", "import site", "Lib\\site-packages")]
        pth.write_text("\n".join(lines + ["Lib\\site-packages", "import site"])
                       + "\n", encoding="utf-8")


def copy_licenses(root: Path) -> None:
    for name in PACK_LICENSES:
        shutil.copytree(LICENSES / name, root / "licenses" / name,
                        dirs_exist_ok=True)


def zip_pack(root: Path, out: Path) -> None:
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                rel = p.relative_to(root).as_posix()
                z.write(p, "%s/%s" % (PACK_TOP, rel))


def build(selftest: bool) -> Path:
    shutil.rmtree(WORK, ignore_errors=True)
    root = WORK / PACK_TOP
    root.mkdir(parents=True)
    emb = WORK / "embed.zip"
    print("Fetching", EMBED_URL)
    urllib.request.urlretrieve(EMBED_URL, emb)
    if sha256(emb) != EMBED_SHA:
        raise SystemExit("ERROR: embeddable Python checksum mismatch")
    with zipfile.ZipFile(emb) as z:
        z.extractall(root)
    patch_pth(root)
    site = root / "Lib" / "site-packages"
    major, minor = EMBED_VER.split(".")[:2]
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "--no-compile",
        "--target", str(site), "--platform", "win_amd64",
        "--python-version", major + minor, "--implementation", "cp",
        "--only-binary=:all:", "numpy", STEP_PIN])
    (root / VERSION_FILE).write_text(VERSION + "\n", encoding="utf-8")
    copy_licenses(root)
    if selftest:
        subprocess.check_call([str(root / "python.exe"), "-u",
                               str(REPO / "bubbler" / "step_worker.py"),
                               "--selftest"])
    out = BIN / PACK_ZIP
    zip_pack(root, out)
    Path(str(out) + ".sha256").write_text(
        "%s  %s\n" % (sha256(out), PACK_ZIP), encoding="utf-8")
    shutil.rmtree(WORK, ignore_errors=True)
    print("3D pack: %s (%.0f MB)" % (out, out.stat().st_size / 1e6))
    return out


def main() -> int:
    # self-test needs Windows
    build(selftest=platform.system() == "Windows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
