# Bubbler - Copyright (C) 2026 InPoint Automation Sp. z o.o.
# Licensed under the GNU General Public License v3 or later; see LICENSE.
#
# Optional STEP part preview pack.

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

from . import syspython
from .common import VERSION

STEP_PIN = "cadquery-ocp-novtk==7.9.3.*"
PACK_REPO = "InPoint-Automation/The-Bubbler"
PACK_ZIP = "Bubbler-3dpack-windows.zip"
PACK_TOP = "3dpack"
VERSION_FILE = "BUBBLER_VERSION"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_PRISTINE_ENV = dict(os.environ)


def _linux():
    return sys.platform.startswith("linux")


def _windows():
    return sys.platform.startswith("win")


def step_root():
    return os.path.join(os.path.expanduser("~"), ".bubbler", "step")


def venv_dir():
    return os.path.join(step_root(), "venv")


def cache_dir():
    return os.path.join(step_root(), "cache")


def runtime_dir():
    return os.path.join(step_root(), "runtime")


def pack_url(version=VERSION):
    return "https://github.com/%s/releases/download/v%s/%s" % (
        PACK_REPO, version, PACK_ZIP)


def venv_python():
    exe = "python.exe" if sys.platform.startswith("win") else "python"
    sub = "Scripts" if sys.platform.startswith("win") else "bin"
    return os.path.join(venv_dir(), sub, exe)


def _child_env():
    env = dict(_PRISTINE_ENV)
    for k in ("PYTHONHOME", "PYTHONPATH", "PYTHONEXECUTABLE",
              "PYTHONNOUSERSITE", "LD_PRELOAD",
              "NUITKA_ONEFILE_PARENT", "NUITKA_LAUNCH_TOKEN"):
        env.pop(k, None)
    for k in [k for k in env if k.startswith("QT_")]:
        env.pop(k, None)
    return env


def _find_python():
    return syspython.find(syspython.candidates(), _child_env())


def system_python():
    return _find_python()[0]


def worker_script():
    here = os.path.dirname(os.path.abspath(__file__))
    # onefile unpacks one level up
    cands = [os.path.join(here, "step_worker.py"),
             os.path.join(os.path.dirname(here), "step_worker.py")]
    try:
        cands.append(os.path.join(__compiled__.containing_dir,   # noqa: F821
                                  "step_worker.py"))
    except NameError:
        pass
    cands.append(os.path.join(os.path.dirname(sys.argv[0]), "step_worker.py"))
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def worker_python():
    if _windows():
        return os.path.join(runtime_dir(), "python.exe")
    return venv_python()


def pack_version():
    try:
        with open(os.path.join(runtime_dir(), VERSION_FILE),
                  encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def is_stale():
    """Windows pack from another Bubbler version."""
    return (_windows() and os.path.exists(worker_python())
            and pack_version() != VERSION)


def is_installed():
    if not os.path.exists(worker_python()) or worker_script() is None:
        return False
    return not is_stale()


def selftest(on_line=None):
    wk = worker_script()
    if not wk:
        return False, "step_worker.py missing from this build"
    try:
        r = subprocess.run([worker_python(), "-u", wk, "--selftest"],
                           env=_child_env(), capture_output=True, text=True,
                           timeout=180, creationflags=_NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        return False, "3D pack does not start: %s" % e
    tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-1:]
    if on_line and tail:
        on_line(tail[0])
    if r.returncode != 0:
        return False, "3D pack self-test failed: %s" % (
            tail[0] if tail else r.returncode)
    return True, "installed"


def install(on_line=None):
    if _windows():
        return _install_download(on_line)
    return _install_venv(on_line)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fetch(url, dst, on_line=None):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Bubbler"})
    tmp = dst + ".part"
    with urllib.request.urlopen(req, timeout=60) as r:
        size = int(r.headers.get("Content-Length") or 0)
        done, shown = 0, -1
        with open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                mb = done >> 20
                if on_line and mb // 5 != shown:
                    shown = mb // 5
                    on_line("Downloading 3D pack: %d / %d MB"
                            % (mb, size >> 20))
    if size and done != size:
        os.remove(tmp)
        raise RuntimeError("incomplete download (%d of %d bytes)"
                           % (done, size))
    os.replace(tmp, dst)


def _expected_sha(sha_file):
    with open(sha_file, encoding="utf-8") as f:
        word = (f.read().split() or [""])[0].lower()
    if len(word) != 64:
        raise ValueError("bad checksum file")
    return word


def _install_download(on_line=None):
    url = pack_url()
    try:
        os.makedirs(step_root(), exist_ok=True)
    except OSError as e:
        return False, "cannot create %s: %s" % (step_root(), e)
    zpath = os.path.join(step_root(), PACK_ZIP)
    try:
        _fetch(url + ".sha256", zpath + ".sha256")
        _fetch(url, zpath, on_line)
    except Exception as e:
        return False, "download failed (%s): %s" % (url, e)
    try:
        return install_from_file(zpath, on_line)
    finally:
        for p in (zpath, zpath + ".sha256"):
            try:
                os.remove(p)
            except OSError:
                pass


def install_from_file(zpath, on_line=None):
    """Offline route, checks any .sha256 beside it."""
    sha_file = zpath + ".sha256"
    if os.path.exists(sha_file):
        try:
            want = _expected_sha(sha_file)
        except (OSError, ValueError) as e:
            return False, "cannot read %s: %s" % (sha_file, e)
        if _sha256(zpath) != want:
            return False, "checksum mismatch: the download is damaged"
    old = runtime_dir() + ".old"
    try:
        os.makedirs(step_root(), exist_ok=True)
        _unpack(zpath, on_line)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        return False, str(e)
    ok, msg = selftest(on_line)
    if ok:
        shutil.rmtree(old, ignore_errors=True)
        return ok, msg
    shutil.rmtree(runtime_dir(), ignore_errors=True)
    if os.path.isdir(old):
        os.replace(old, runtime_dir())
    return ok, msg


def _unpack(zpath, on_line=None):
    new = runtime_dir() + ".new"
    shutil.rmtree(new, ignore_errors=True)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        for n in names:
            parts = n.replace("\\", "/").split("/")
            if n.startswith(("/", "\\")) or ":" in parts[0] or \
                    ".." in parts or parts[0] != PACK_TOP:
                raise ValueError("not a Bubbler 3D pack: %s" % n)
        top = PACK_TOP + "/"
        try:
            ver = z.read(top + VERSION_FILE).decode("utf-8").strip()
        except KeyError:
            raise ValueError("not a Bubbler 3D pack (no %s)" % VERSION_FILE)
        if ver != VERSION:
            raise ValueError("this 3D pack is for Bubbler %s, this is "
                             "Bubbler %s: get %s from the v%s release"
                             % (ver, VERSION, PACK_ZIP, VERSION))
        if on_line:
            on_line("Unpacking 3D pack...")
        for info in z.infolist():
            rel = info.filename[len(top):]
            if not rel:
                continue
            dst = os.path.join(new, *rel.split("/"))
            if info.is_dir():
                os.makedirs(dst, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 20)
    # old kept until self-test passes
    shutil.rmtree(runtime_dir() + ".old", ignore_errors=True)
    if os.path.isdir(runtime_dir()):
        os.replace(runtime_dir(), runtime_dir() + ".old")
    os.replace(new, runtime_dir())


def _install_venv(on_line=None):
    py, tried = _find_python()
    if not py:
        return False, syspython.not_found(tried, _linux())
    try:
        os.makedirs(step_root(), exist_ok=True)
    except OSError as e:
        return False, "cannot create %s: %s" % (step_root(), e)
    env = _child_env()

    def run(cmd):
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=env,
                             cwd=step_root(), text=True, bufsize=1)
        for line in p.stdout:
            if on_line:
                on_line(line.rstrip())
        return p.wait()

    if not os.path.exists(venv_python()):
        if run([py, "-m", "venv", venv_dir()]) != 0:
            return False, ("venv failed (need the python3-venv package)"
                           if _linux() else "venv failed (%s)" % py)
    vpy = venv_python()
    run([vpy, "-m", "pip", "install", "--upgrade", "pip"])
    if run([vpy, "-m", "pip", "install", "numpy", STEP_PIN]) != 0:
        return False, "3D pack (OpenCASCADE) install failed"
    return selftest(on_line)


def uninstall():
    shutil.rmtree(step_root(), ignore_errors=True)


def _cache_key(step_path, up, size):
    try:
        mt = os.path.getmtime(step_path)
    except OSError:
        mt = 0
    raw = "%s|%s|%s|%s" % (os.path.realpath(step_path), mt, up, size)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _cached_pair(key):
    from .stepshade import _VIEWS
    out = {}
    for name in _VIEWS:
        p = os.path.join(cache_dir(), "%s_%s.png" % (key, name))
        if not os.path.exists(p):
            return None
        out[name] = p
    return out


def _shade_to_cache(verts, tris, up, size, key):
    from . import stepshade
    os.makedirs(cache_dir(), exist_ok=True)
    pair = stepshade.render_pair(verts, tris, up=up, size=size)
    out = {}
    for name, img in pair.items():
        p = os.path.join(cache_dir(), "%s_%s.png" % (key, name))
        img.save(p)
        out[name] = p
    return out


def _tessellate(step_path):
    import numpy as np
    wk = worker_script()
    if not wk or not os.path.exists(worker_python()):
        return None
    out_npz = os.path.join(cache_dir(), "_mesh_%d.npz" % os.getpid())
    try:
        os.makedirs(cache_dir(), exist_ok=True)
        r = subprocess.run([worker_python(), "-u", wk, step_path, out_npz],
                           env=_child_env(), capture_output=True, timeout=120,
                           creationflags=_NO_WINDOW)
        if r.returncode != 0 or not os.path.exists(out_npz):
            return None
        with np.load(out_npz) as d:
            verts, tris = d["verts"], d["tris"]
        return verts, tris
    except Exception:
        return None
    finally:
        try:
            os.remove(out_npz)
        except OSError:
            pass


def render(step_path, up="z", size=320):
    if not step_path or not os.path.exists(step_path):
        return None
    key = _cache_key(step_path, up, size)
    hit = _cached_pair(key)
    if hit is not None:
        return hit
    if not is_installed():
        return None
    mesh = _tessellate(step_path)
    if mesh is None:
        return None
    return _shade_to_cache(mesh[0], mesh[1], up, size, key)
