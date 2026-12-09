#!/usr/bin/env python3
"""Check benchmark tooling and shared prompts. Optionally install llama.cpp.
No inference engine or model download is required by the protocol.
"""
import argparse
import hashlib
import tempfile
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(ROOT, "tools")
LLAMA_DIR = os.path.join(TOOLS_DIR, "llama.cpp")
CONFIG_PATH = os.path.join(ROOT, "config", "benchmark_types.json")
# llama.cpp marks its build tags (bNNNN) as *pre-releases*, so GitHub's
# /releases/latest endpoint returns a stub tag without binaries - scan the
# recent release list and pick the newest one that has usable assets.
GITHUB_API_RELEASES = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30"

IS_WIN = os.name == "nt"
SERVER_BIN = "llama-server.exe" if IS_WIN else "llama-server"


def _safe_streams():
    # Windows consoles often default to cp1252; degrade instead of crashing.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def step(title):
    print()
    print("== %s" % title)


# ------------------------------------------------------------- Python check --

def check_python():
    ver = "%d.%d.%d" % sys.version_info[:3]
    path = sys.executable or "(embedded)"
    if sys.version_info < (3, 9):
        print("Python %s at %s is too old - this repo needs Python 3.9+." % (ver, path))
        return False
    print("python: %s (%s) - ok" % (ver, path))
    if "WindowsApps" in path.replace("\\", "/"):
        print("warning: this looks like the Microsoft Store stub interpreter;")
        print("         a regular python.org install is more reliable for long downloads.")
    return True


# ------------------------------------------------------------- nvidia-smi ----

def nvidia_smi_path():
    p = shutil.which("nvidia-smi") or shutil.which("nvidia-smi.exe")
    if p:
        return p
    win_smi = r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
    if IS_WIN and os.path.isfile(win_smi):
        return win_smi
    return None


# ------------------------------------------------------- release download ----

def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "llm-community-benchmarks-setup"})
    last_err = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            last_err = exc
            time.sleep(3 * attempt)
    raise RuntimeError("cannot reach %s (%s)" % (url, last_err))


def _build_number(tag):
    m = re.match(r"^b(\d+)$", tag or "")
    return int(m.group(1)) if m else -1


def _match_version(name, pattern):
    """Match name against pattern. Returns the CUDA version tuple from group 1,
    an empty tuple when the pattern carries no version, None on no match."""
    m = re.match(pattern, name)
    if not m:
        return None
    if not m.lastindex:
        return ()
    return tuple(int(p) for p in m.group(1).split("."))


def pick_assets(releases, backend, cuda_version=None, max_cuda=None, system=None, machine=None):
    """Find a matching OS/architecture/backend, including exact CUDA runtime pairs.

    Never fall back to CPU or a mismatched CUDA archive. Unknown platforms and
    future naming schemes require a manual upstream installation.
    """
    system = system or platform.system()
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get((machine or platform.machine()).lower())
    all_names = sorted({a["name"] for r in releases for a in r.get("assets", []) if a.get("name")})
    if not arch:
        return None, None, all_names
    cv = r"(\d+(?:\.\d+)?)"
    if system == "Windows":
        host, ext = "win", r"\.zip"
    elif system == "Linux":
        host, ext = "ubuntu", r"\.tar\.gz"
    elif system == "Darwin" and backend == "metal":
        host, ext = "macos", r"\.tar\.gz"
    else:
        return None, None, all_names
    if backend == "cuda" and system in ("Windows", "Linux"):
        main = rf"^llama-b\d+-bin-{host}-cuda-{cv}-{arch}{ext}$"
        companion = rf"^cudart-llama(?:-b\d+)?-bin-{host}-cuda-{cv}-{arch}{ext}$"
    elif backend in ("cpu", "vulkan") and system in ("Windows", "Linux"):
        flavor = "-(?:cpu-)?" if backend == "cpu" and system == "Linux" else "-" + backend + "-"
        main = rf"^llama-b\d+-bin-{host}{flavor}{arch}{ext}$"
        # Older Linux builds used linux-x64 rather than ubuntu-x64.
        if backend == "cpu" and system == "Linux":
            main = main.replace("-ubuntu", "-(?:ubuntu|linux)")
        companion = None
    elif backend == "metal" and system == "Darwin":
        main = rf"^llama-b\d+-bin-macos-(?:metal-)?{arch}{ext}$"
        companion = None
    else:
        return None, None, all_names

    wanted = tuple(map(int, cuda_version.split("."))) if cuda_version else ()
    candidates = []
    for release in releases:
        tag = release.get("tag_name")
        build = _build_number(tag)
        if build < 0:
            continue
        assets = release.get("assets", [])
        for asset in assets:
            name = asset.get("name", "")
            ver = _match_version(name, main)
            if ver is None or (wanted and ver[:len(wanted)] != wanted) or (max_cuda and ver > max_cuda):
                continue
            bundle = [asset]
            if companion:
                runtime = next((a for a in assets if _match_version(a.get("name", ""), companion) == ver), None)
                if runtime is None:
                    continue
                bundle.append(runtime)
            candidates.append(((build, ver), bundle, tag))
    if not candidates:
        return None, None, all_names
    _, assets, tag = max(candidates, key=lambda c: c[0])
    return assets, tag, all_names


def driver_cuda_version():
    """Highest CUDA runtime version advertised by the installed NVIDIA driver."""
    smi = nvidia_smi_path()
    if not smi:
        return None
    try:
        out = subprocess.run([smi], capture_output=True, text=True, timeout=15, check=True).stdout
        match = re.search(r"CUDA Version:\s*(\d+)\.(\d+)", out)
        return tuple(map(int, match.groups())) if match else None
    except (OSError, subprocess.SubprocessError):
        return None


def download_with_progress(url, dest):
    """Download url to dest with resume support and progress output."""
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    for attempt in range(1, 4):
        headers = {"User-Agent": "llm-community-benchmarks-setup"}
        if have > 0:
            headers["Range"] = "bytes=%d-" % have
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                resumed = resp.status == 206 and have > 0
                if not resumed:
                    have = 0
                total = int(resp.headers.get("Content-Length", 0)) + have
                t0 = time.time()
                with open(part, "ab" if resumed else "wb") as fh:
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        fh.write(chunk)
                        have += len(chunk)
                        now = time.time()
                        if total and now - t0 > 0.5:
                            rate = have / max(now - t0, 1e-6) / (1 << 20)
                            sys.stdout.write("\r  %8d/%d MB (%3d%%)  %.1f MB/s   "
                                             % (have >> 20, total >> 20,
                                                min(99, have * 100 // max(total, 1)), rate))
                            sys.stdout.flush()
            if total and have != total:
                raise OSError("incomplete download")
            print("\r  downloaded %d MB%s" % (have >> 20, " (resumed)" if resumed else "") + " " * 24)
            os.replace(part, dest)
            return
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            if attempt == 3:
                raise RuntimeError("download failed after 3 attempts (%s); partial file kept at %s for resume"
                                   % (exc, part))
            print("\n  retrying in %ds (resume from %d MB): %s" % (5 * attempt, have >> 20, exc))
            time.sleep(5 * attempt)


def verify_archive(path, asset):
    """Verify release-provided size and SHA-256 when published."""
    size = asset.get("size")
    if size is not None and os.path.getsize(path) != size:
        raise RuntimeError("Downloaded archive has the wrong size")
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != digest[7:].lower():
            raise RuntimeError("Downloaded archive failed SHA-256 verification")


def extract_release(archive_path, destination):
    if archive_path.endswith(".zip"):
        with zipfile.ZipFile(archive_path) as zf:
            base = os.path.realpath(destination)
            for member in zf.infolist():
                name = member.filename.replace("\\", "/")
                target = os.path.realpath(os.path.join(base, name))
                if os.path.commonpath([base, target]) != base or ":" in name:
                    raise RuntimeError("Unsafe path in release archive")
            zf.extractall(destination)
    else:
        with tarfile.open(archive_path) as tf:
            if hasattr(tarfile, "data_filter"):
                tf.extractall(destination, filter="data")
            else:
                # Older Python versions: conservative extraction without links.
                base = os.path.realpath(destination)
                for member in tf.getmembers():
                    target = os.path.realpath(os.path.join(base, member.name))
                    if os.path.commonpath([base, target]) != base or not (member.isfile() or member.isdir()):
                        raise RuntimeError("Unsafe archive member; use a current Python or manual installation")
                tf.extractall(destination)


def server_in(directory):
    for root, _, files in os.walk(directory):
        if SERVER_BIN in files:
            return os.path.join(root, SERVER_BIN)
    return None


def install_llama_cpp(force, build_choice, cuda_version=None, plan=False):
    step("Optional llama.cpp installer")
    backend = build_choice
    detected_cuda = driver_cuda_version() if backend in ("auto", "cuda") and sys.platform != "darwin" else None
    if backend == "auto":
        if sys.platform == "darwin":
            backend = "metal"
        elif detected_cuda or cuda_version:
            backend = "cuda"
        else:
            print("No NVIDIA driver found. Choose --build vulkan or --build cpu explicitly, or use your own engine.")
            return False
    max_cuda = detected_cuda if backend == "cuda" else None
    if backend == "cuda" and not max_cuda and not cuda_version:
        print("CUDA driver capability is unknown; specify --cuda-version (from your driver), or install manually.")
        return False
    if cuda_version and backend != "cuda":
        print("--cuda-version is only valid with a CUDA build.")
        return False
    print("Requested backend:", backend, "| platform:", platform.system(), platform.machine())
    try:
        releases = http_get_json(GITHUB_API_RELEASES)
    except RuntimeError as exc:
        print("error:", exc)
        return False
    assets, tag, _names = pick_assets(releases, backend, cuda_version, max_cuda)
    if not assets:
        print("No compatible complete release bundle found. No CPU/other backend fallback.")
        print("Choose a compatible build from https://github.com/ggml-org/llama.cpp/releases or use your existing engine.")
        return False

    for asset in assets:
        print(tag, "|", asset["name"], "(%d MB)" % (int(asset.get("size", 0)) >> 20))
    if plan:
        print("Plan only: no artifacts downloaded or installed.")
        return True

    # Keep each build/backend isolated. Do not overwrite PATH binaries or an
    # existing server, even when --force-download is requested.
    prefix = assets[0]["name"].replace(".tar.gz", "").replace(".zip", "")
    os.makedirs(LLAMA_DIR, exist_ok=True)
    if not force:
        for name in sorted(os.listdir(LLAMA_DIR)):
            directory = os.path.join(LLAMA_DIR, name)
            if name.startswith(prefix + "-") and os.path.isfile(os.path.join(directory, ".installed")):
                path = server_in(directory)
                if path:
                    print("Matching build already installed:", path)
                    return True
    destination = tempfile.mkdtemp(prefix=prefix + "-", dir=LLAMA_DIR)
    try:
        for asset in assets:
            # Release names were matched against strict platform/arch patterns.
            archive_path = os.path.join(TOOLS_DIR, asset["name"])
            if not force and os.path.isfile(archive_path):
                verify_archive(archive_path, asset)
            else:
                download_with_progress(asset["browser_download_url"], archive_path)
                verify_archive(archive_path, asset)
            extract_release(archive_path, destination)
            os.remove(archive_path)
        path = server_in(destination)
        if not path:
            raise RuntimeError("llama-server not found in the new release directory")
        with open(os.path.join(destination, ".installed"), "w", encoding="utf8") as f:
            f.write(tag + "\n")
        print("Installed:", path)
        print("No server started. Configure it separately if you choose to use this engine.")
        return True
    except (RuntimeError, OSError, ValueError, zipfile.BadZipFile, tarfile.TarError) as exc:
        print("Installation failed:", exc)
        print("Existing installs left untouched. Partial files are under tools/.")
        return False


# ------------------------------------------------------------ repo sanity ----

def check_presets():
    step("pinned prompt presets")
    td = os.path.join(ROOT, "benchmarks", "inference-speed", "test-data")
    if not os.path.isdir(td):
        print("error: %s is missing - the repo checkout looks incomplete." % td)
        return False
    import speed_protocol
    with open(CONFIG_PATH,encoding='utf8') as fh:
        config=json.load(fh)['inference-speed']
    hashes=config['workload_hashes']
    workloads=config['workloads']
    files = sorted(hashes, key=lambda name: workloads[name])
    if not files:
        print("warning: no Prompt_*_tkn.txt presets found under test-data/.")
        return False
    for n in files:
        path=os.path.join(td,n)
        if not os.path.isfile(path) or speed_protocol.prompt_hash(path)!=hashes[n]:
            print('error: missing or modified shared workload:',n);return False
        size = os.path.getsize(path)
        shown = "%d MB" % (size >> 20) if size >= (1 << 20) else "%d KB" % (size >> 10)
        print("  %s (%s; %s nominal tokens)" % (n, shown, format(workloads[n], ",")))
    print("%d preset(s) present - ok" % len(files))
    return True


# -------------------------------------------------------------------- main ---

def main(argv=None):
    _safe_streams()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--install-llama-cpp", action="store_true", help="optional llama.cpp installer; not required for benchmarks")
    ap.add_argument("--build", choices=["auto", "cuda", "vulkan", "cpu", "metal"], default="auto",
                    help="optional llama.cpp backend (auto: NVIDIA CUDA or macOS Metal; otherwise select explicitly)")
    ap.add_argument("--cuda-version", help="restrict CUDA major or major.minor; never exceed detected driver capability")
    ap.add_argument("--plan", action="store_true", help="with --install-llama-cpp, resolve matching build without downloading")
    ap.add_argument("--force-download", action="store_true",
                    help="install a fresh copy in a separate release directory")
    args = ap.parse_args(argv)
    if args.cuda_version and not re.fullmatch(r"\d+(?:\.\d+)?", args.cuda_version):
        ap.error("--cuda-version must be a major or major.minor number")
    if not args.install_llama_cpp and (args.force_download or args.plan or args.cuda_version or args.build != "auto"):
        ap.error("installer options require --install-llama-cpp")

    print("llm-community-benchmarks setup (repo root: %s)" % ROOT)
    ok_python = check_python()
    ok_presets = check_presets() if ok_python else False
    ok_llama = install_llama_cpp(args.force_download, args.build, args.cuda_version, args.plan) if args.install_llama_cpp and ok_presets else not args.install_llama_cpp


    print()
    if ok_python and ok_llama and ok_presets:
        print("Setup complete. Next step:")
        print("    See README.md: configure your chosen engine, then run scripts/run_benchmark.py --help")
        return 0
    print("Setup finished with problems - see notes above.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
