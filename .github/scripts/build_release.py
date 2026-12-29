"""
Build the release zip for the PcbIbomExport add-in.

Used by .github/workflows/release.yml, but you can also run it yourself
from the repo root to check a build before pushing:

    python .github/scripts/build_release.py --out dist

What it does:
  1. Reads the version number from PcbIbomExport/PcbIbomExport.manifest
     (the one place the version is set -- Fusion shows it in the Add-Ins
     list too) and checks it looks like 1.2.3.
  2. Checks that every file the add-in needs is actually there, including
     the bundled copy of InteractiveHtmlBom and its license. A release
     missing lib/ would install fine but fail on the first click, so we
     refuse to build one.
  3. Zips the PcbIbomExport folder as dist/PcbIbomExport-v<version>.zip,
     leaving out Python cache files and OS clutter. The zip keeps the
     PcbIbomExport/ folder at its top level, so unzipping it gives users
     a folder Fusion recognizes as-is.
  4. Adds the installers and install guide from install/ at the top level
     of the zip, next to the PcbIbomExport/ folder, with the Mac installer
     marked as runnable.

When run inside GitHub Actions, it also hands the version number to the
next workflow steps through the GITHUB_OUTPUT file.
"""

import argparse
import json
import os
import re
import sys
import zipfile

ADDIN = "PcbIbomExport"

# Everything the add-in can't work without, relative to the add-in folder.
REQUIRED = [
    f"{ADDIN}.py",
    f"{ADDIN}.manifest",
    f"Resources/{ADDIN}/16x16.png",
    f"Resources/{ADDIN}/32x32.png",
    f"Resources/{ADDIN}/64x64.png",
    "lib/InteractiveHtmlBom/__init__.py",
    "lib/InteractiveHtmlBom/generate_interactive_bom.py",
    "lib/InteractiveHtmlBom/ecad/fusion_eagle.py",
    "lib/InteractiveHtmlBom-LICENSE.txt",
]

# Installers and guide that go at the top level of the zip, from install/.
INSTALL_FILES = [
    "Install (Windows).bat",
    "Install (Mac).command",
    "HOW TO INSTALL.txt",
]

# Never ship these.
SKIP_DIRS = {"__pycache__", ".git", ".vscode", ".idea"}
# .env and .vscode/ are local editor settings Fusion creates for debugging,
# holding paths on the developer's own computer -- not part of the add-in.
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", ".env"}
SKIP_SUFFIXES = (".pyc", ".pyo")


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=".", help="repo root (default: current folder)")
    ap.add_argument("--out", default="dist", help="folder to write the zip into")
    args = ap.parse_args()

    addin_dir = os.path.join(args.repo, ADDIN)
    manifest_path = os.path.join(addin_dir, f"{ADDIN}.manifest")
    if not os.path.isfile(manifest_path):
        fail(f"{manifest_path} not found -- run this from the repo root")

    # 1. Version
    with open(manifest_path, encoding="utf-8") as f:
        try:
            manifest = json.load(f)
        except json.JSONDecodeError as e:
            fail(f"{manifest_path} is not valid JSON: {e}")
    version = str(manifest.get("version", "")).strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(f'manifest "version" must look like 1.2.3, got "{version}"')

    # 2. Required files, and the add-in's own code must at least compile.
    missing = [p for p in REQUIRED if not os.path.isfile(os.path.join(addin_dir, p))]
    install_dir = os.path.join(args.repo, "install")
    missing += [f"../install/{n}" for n in INSTALL_FILES
                if not os.path.isfile(os.path.join(install_dir, n))]
    if missing:
        fail("missing files (paths relative to the add-in folder):\n  " + "\n  ".join(missing))
    addin_py = os.path.join(addin_dir, f"{ADDIN}.py")
    try:
        # compile() only checks the code; it doesn't run it or write any
        # cache files into the folder we're about to zip.
        with open(addin_py, encoding="utf-8") as f:
            compile(f.read(), addin_py, "exec")
    except SyntaxError as e:
        fail(f"{ADDIN}.py has a syntax error on line {e.lineno}: {e.msg}")

    # 3. Zip
    os.makedirs(args.out, exist_ok=True)
    zip_path = os.path.join(args.out, f"{ADDIN}-v{version}.zip")
    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(addin_dir):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name in SKIP_FILES or name.endswith(SKIP_SUFFIXES):
                    continue
                full = os.path.join(root, name)
                arc = os.path.join(ADDIN, os.path.relpath(full, addin_dir))
                z.write(full, arc.replace(os.sep, "/"))
                count += 1
        for name in INSTALL_FILES:
            info = zipfile.ZipInfo.from_file(os.path.join(install_dir, name), name)
            info.compress_type = zipfile.ZIP_DEFLATED
            # Unix permissions live in the top 16 bits. 0o755 makes the Mac
            # installer double-clickable after unzipping; the rest get 0o644.
            mode = 0o755 if name.endswith(".command") else 0o644
            info.external_attr = (0o100000 | mode) << 16
            with open(os.path.join(install_dir, name), "rb") as f:
                z.writestr(info, f.read())
            count += 1

    print(f"version: {version}")
    print(f"built:   {zip_path} ({count} files, {os.path.getsize(zip_path):,} bytes)")

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"version={version}\n")
            f.write(f"zip={zip_path}\n")


if __name__ == "__main__":
    main()
