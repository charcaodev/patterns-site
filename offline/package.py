"""Build a standalone release on the target operating system (maintainer tool)."""

import base64
import hashlib
from importlib.metadata import distribution
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen

OFFLINE = Path(__file__).resolve().parent
REPO = OFFLINE.parent
DIST = REPO / "dist"
SITE = REPO / "site"
ZIG = "0.15.2"
JDK = "21.0.13.1"
JDK_BUILD = "2"
PYODIDE = "0.26.4"


def metadata(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def download(url, destination, expected, algorithm="sha256"):
    print(f"Downloading {destination.name}", flush=True)
    digest = hashlib.new(algorithm)
    with urlopen(url, timeout=60) as response, destination.open("wb") as file:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            file.write(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {url}")
    return destination


def unpack(archive, destination):
    if archive.suffix == ".zip":
        shutil.unpack_archive(archive, destination)
    else:
        shutil.unpack_archive(archive, destination, filter="data")


def toolchains(bundle, work, system, machine):
    zip_platform = system == "windows"
    arch = {"x86_64": "x64", "aarch64": "aarch64"}[machine]
    jdk_os = "mac" if system == "macos" else system
    jdk_name = (f"OpenJDK21U-jdk_{arch}_{jdk_os}_hotspot_{JDK}_{JDK_BUILD}"
                + (".zip" if zip_platform else ".tar.gz"))
    jdk_url = ("https://github.com/adoptium/temurin21-binaries/releases/download/"
               f"jdk-{JDK}%2B{JDK_BUILD}/{jdk_name}")
    with urlopen(jdk_url + ".sha256.txt", timeout=30) as response:
        checksum = response.read().decode("ascii").split()[0]
    jdk = work / "jdk"
    unpack(download(jdk_url, work / jdk_name, checksum), jdk)
    compiler = next(path for path in jdk.rglob("javac" + (".exe" if zip_platform else ""))
                    if path.parent.name == "bin")
    tool_root = bundle / "toolchains"
    shutil.copytree(compiler.parent.parent, tool_root / "jdk", symlinks=True)

    zig_info = metadata("https://ziglang.org/download/index.json")[ZIG][f"{machine}-{system}"]
    zig_url = zig_info["tarball"]
    zig = work / "zig"
    unpack(download(zig_url, work / zig_url.rsplit("/", 1)[1], zig_info["shasum"]), zig)
    shutil.copytree(next(zig.iterdir()), tool_root / "zig", symlinks=True)


def site_files(bundle, work):
    subprocess.run([sys.executable, "authoring/build.py"], cwd=REPO, check=True)
    site = bundle / "site"
    site.mkdir()
    for page in SITE.glob("*.html"):
        # Browser system fonts keep the release independent of Google Fonts.
        html = page.read_text(encoding="utf-8")
        html = "\n".join(line for line in html.split("\n") if "fonts.googleapis.com" not in line)
        (site / page.name).write_text(html, encoding="utf-8")
    for folder in SITE.glob("*practice"):
        if folder.is_dir():
            shutil.copytree(folder, site / folder.name, ignore=shutil.ignore_patterns(".*"))
    shutil.copy2(SITE / "runner-config.js", site)
    shutil.copy2(SITE / "tree-preview.js", site)
    shutil.copy2(SITE / "progress.js", site)

    npm = metadata(f"https://registry.npmjs.org/pyodide/{PYODIDE}")["dist"]
    algorithm, checksum = npm["integrity"].split("-", 1)
    archive = download(npm["tarball"], work / "pyodide.tgz",
                       base64.b64decode(checksum).hex(), algorithm)
    unpack(archive, work / "pyodide")
    vendor = site / "vendor" / "pyodide"
    vendor.mkdir(parents=True)
    files = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json",
             "python_stdlib.zip", "package.json")
    source = work / "pyodide" / "package"
    for name in files:
        shutil.copy2(source / name, vendor / name)
    for name in ("LICENSE", "README.md"):
        if (source / name).exists():
            shutil.copy2(source / name, vendor / name)


def include_notices(bundle):
    notices = bundle / "licenses"
    notices.mkdir()
    sources = {
        "CPython.txt": f"https://raw.githubusercontent.com/python/cpython/v{platform.python_version()}/LICENSE",
        "Pyodide.txt": f"https://raw.githubusercontent.com/pyodide/pyodide/{PYODIDE}/LICENSE",
    }
    for name, url in sources.items():
        with urlopen(url, timeout=30) as response:
            (notices / name).write_bytes(response.read())
    installer = distribution("PyInstaller")
    license_file = next(path for path in installer.files if path.name == "COPYING.txt")
    shutil.copy2(installer.locate_file(license_file), notices / "PyInstaller.txt")


def main():
    system = {"darwin": "macos", "linux": "linux", "windows": "windows"}[platform.system().lower()]
    machine = {"amd64": "x86_64", "x86_64": "x86_64",
               "arm64": "aarch64", "aarch64": "aarch64"}[platform.machine().lower()]
    label = f"Patterns-{system}-{machine}"
    DIST.mkdir(exist_ok=True)
    bundle = DIST / label
    if bundle.exists():
        raise SystemExit(f"Move the previous build out of {bundle} before rebuilding.")
    with tempfile.TemporaryDirectory(prefix="patterns-release-") as temp:
        work = Path(temp)
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--name", "Patterns",
            "--distpath", str(work / "built"), "--workpath", str(work / "build"),
            "--specpath", str(work), "--add-data", f"{OFFLINE / 'Harness.java'}:.",
            "--add-data", f"{OFFLINE / 'harness.cpp'}:.", str(OFFLINE / "launcher.py"),
        ], check=True)
        build = work / "built" / "Patterns"
        toolchains(build, work, system, machine)
        site_files(build, work)
        shutil.copy2(OFFLINE / "START.txt", build)
        shutil.copy2(REPO / "LICENSE", build)
        include_notices(build)
        shutil.move(build, bundle)
    archive = shutil.make_archive(str(DIST / label), "zip" if system == "windows" else "gztar",
                                  root_dir=DIST, base_dir=label)
    print(archive)


if __name__ == "__main__":
    main()
