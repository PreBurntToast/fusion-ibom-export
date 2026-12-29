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
  4. Copies the repo's PRIVACY.md into the add-in folder of the zip as
     PRIVACY.txt: the App Store requires the privacy policy's full text to
     ship inside the app, and the add-in's options dialog links to it.
     Copying at build time keeps PRIVACY.md the single source of truth.
  5. Adds the installers and install guide from install/ at the top level
     of the zip, next to the PcbIbomExport/ folder, with the Mac installer
     marked as runnable.

With --bundle, it also builds dist/PcbIbomExport-v<version>-appstore.zip:
the add-in laid out as an Autodesk App Store ".bundle" (PackageContents.xml
plus a Contents/ folder) with appstore/Help.txt beside it, in the same format as App Store add-ins such as
SnapEDA and UltraLibrarian. This is for App Store submissions only; it is
not attached to GitHub releases.

When run inside GitHub Actions, it also hands the version number to the
next workflow steps through the GITHUB_OUTPUT file.
"""

import argparse
import json
import uuid
import os
import re
import sys
import zipfile

ADDIN = "PcbIbomExport"

# Everything the add-in can't work without, relative to the add-in folder.
REQUIRED = [
    f"{ADDIN}.py",
    f"{ADDIN}.manifest",
    "help.html",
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

# App Store bundle identity. UPGRADE_CODE must NEVER change: Windows
# installers use it to recognize every version as the same product, so
# installing a new version replaces the old one. Each version gets its own
# PRODUCT_CODE, derived from the version number so rebuilding the same
# version always gives the same code.
# Folder/namespace name (no spaces) vs. the name shown to users, like
# UltraLibrarian's package: folder "UltraLibrarianSymDownloader", name "Ultra Librarian".
BUNDLE_NAME = "PcbIbomExport"
DISPLAY_NAME = "Interactive PCB BOM"
BUNDLE_UPGRADE_CODE = "{09CE4283-75FB-411D-8A53-42D87C876037}"
BUNDLE_PRODUCT_CODE_NAMESPACE = uuid.UUID("c4027391-1c87-496d-8bca-a12bcfba4e1a")
BUNDLE_URL = "https://github.com/PreBurntToast/fusion-ibom-export"
# Public support address shown on the App Store listing and in the package
# (an iCloud Hide My Email alias that forwards to the maintainer).
BUNDLE_SUPPORT_EMAIL = "tittles.pewter-1f@icloud.com"
# Platforms declared in the App Store package. Windows only for now:
# macOS is still being tested (see issue #3). Once it's confirmed, change
# this to "win64|mac". (The add-in's own manifest already allows macOS,
# so GitHub users on a Mac can run it in the meantime.)
BUNDLE_OS = "win64"

PACKAGE_CONTENTS = '''<?xml version="1.0" encoding="utf-8"?>
<ApplicationPackage SchemaVersion="1.0"
	ProductType="Application"
	AutodeskProduct="Fusion360"
	Name="{display_name}"
	Description="{description}"
	AppVersion="{version}"
	Author="{author}"
	AppNameSpace="com.autodesk.exchange.Fusion360.{name}"
	OnlineDocumentation="{url}"
	ProductCode="{product_code}"
	UpgradeCode="{upgrade_code}" >

	<CompanyDetails Name="{author}"
		Phone=" "
		Url="{url}"
		Email="{email}" />

	<RuntimeRequirements OS="{os}" Platform="Fusion360" SeriesMin="" />

	<Components>
		<RuntimeRequirements OS="{os}" Platform="Fusion360" SeriesMin="" />
		<ComponentEntry AppName="{display_name}" Version="{version}" ModuleName="./Contents/{addin}.manifest" AppDescription="{description}" />
	</Components>

</ApplicationPackage>
'''

# Never ship these.
SKIP_DIRS = {"__pycache__", ".git", ".vscode", ".idea"}
# .env and .vscode/ are local editor settings Fusion creates for debugging,
# holding paths on the developer's own computer -- not part of the add-in.
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", ".env"}
SKIP_SUFFIXES = (".pyc", ".pyo")


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def addin_files(addin_dir):
    """Yield (full path, path relative to the add-in folder, with forward
    slashes) for every file that belongs in a release, skipping caches,
    local editor settings and OS clutter."""
    for root, dirs, files in os.walk(addin_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name in SKIP_FILES or name.endswith(SKIP_SUFFIXES):
                continue
            full = os.path.join(root, name)
            yield full, os.path.relpath(full, addin_dir).replace(os.sep, "/")


def privacy_text(path):
    """PRIVACY.md as Windows-friendly plain text (CRLF line endings), so it
    opens cleanly in Notepad when the add-in's dialog links to it."""
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    return text.replace("\n", "\r\n").encode("utf-8")


def md_to_html(md):
    """A tiny Markdown-to-HTML converter, just enough for PRIVACY.md:
    headings, paragraphs, "- " bullet lists, **bold** and [links](url)."""
    import html as _html
    def inline(text):
        text = _html.escape(text, quote=False)
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    out, para, items = [], [], []
    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
    for line in md.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped.startswith("#"):
            flush()
            level = len(stripped) - len(stripped.lstrip("#"))
            # The page already has its own h1/h2, so the policy's headings
            # sit one level lower.
            out.append(f"<h{level + 1}>{inline(stripped[level:].strip())}</h{level + 1}>")
        elif stripped.startswith("- "):
            if para:
                flush()
            items.append(stripped[2:])
        elif items and line.startswith("  "):
            items[-1] += " " + stripped      # continuation of a bullet
        else:
            para.append(stripped)
    flush()
    return "\n".join(out)


def help_html(addin_dir, privacy_path):
    """help.html (the page behind the info (i) button in the add-in's dialog) with
    the full privacy policy rendered into it, so the policy's text is
    readable from inside the app. PRIVACY.md stays the single source."""
    with open(os.path.join(addin_dir, "help.html"), encoding="utf-8") as f:
        page = f.read()
    if "<!--PRIVACY-->" not in page:
        fail("help.html is missing its <!--PRIVACY--> placeholder")
    with open(privacy_path, encoding="utf-8") as f:
        md = f.read()
    # Drop the policy's own title line; the page's "Privacy" heading
    # already introduces it.
    md = re.sub(r"\A# [^\n]*\n", "", md)
    policy = md_to_html(md)
    return page.replace("<!--PRIVACY-->", policy).encode("utf-8")


def build_bundle(addin_dir, manifest, version, out_dir, privacy_path):
    """Build the Autodesk App Store bundle zip:
        PcbIbomExport.bundle/
          PackageContents.xml
          Contents/          <- everything from the add-in folder
    The add-in's .py and .manifest sit directly in Contents/, as in other
    App Store add-ins; the add-in finds its icons and lib/ relative to its
    own file, so nothing in the code changes."""
    def xml_escape(text):
        return (str(text).replace("&", "&amp;").replace('"', "&quot;")
                .replace("<", "&lt;").replace(">", "&gt;"))
    product_code = "{" + str(uuid.uuid5(BUNDLE_PRODUCT_CODE_NAMESPACE, version)).upper() + "}"
    package_contents = PACKAGE_CONTENTS.format(
        name=BUNDLE_NAME,
        display_name=DISPLAY_NAME,
        description=xml_escape(manifest.get("description", {}).get("", "")),
        version=version,
        author=xml_escape(manifest.get("author", "")),
        url=BUNDLE_URL,
        product_code=product_code,
        upgrade_code=BUNDLE_UPGRADE_CODE,
        addin=ADDIN,
        os=BUNDLE_OS,
        email=BUNDLE_SUPPORT_EMAIL,
    )
    root = f"{BUNDLE_NAME}.bundle"
    zip_path = os.path.join(out_dir, f"{ADDIN}-v{version}-appstore.zip")
    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{root}/PackageContents.xml", package_contents.replace("\n", "\r\n"))
        count += 1
        for full, rel in addin_files(addin_dir):
            if rel == "help.html":
                z.writestr(f"{root}/Contents/{rel}", help_html(addin_dir, privacy_path))
            else:
                z.write(full, f"{root}/Contents/{rel}")
            count += 1
        z.writestr(f"{root}/Contents/PRIVACY.txt", privacy_text(privacy_path))
        count += 1
        # The App Store's upload form asks for a help file (txt, doc, html
        # or pdf) in the zip alongside the app, from appstore/Help.txt.
        help_path = os.path.join(os.path.dirname(addin_dir), "appstore", "Help.txt")
        if not os.path.isfile(help_path):
            fail("appstore/Help.txt is missing -- the App Store upload needs a help file")
        z.write(help_path, "Help.txt")
        count += 1
    print(f"bundle:  {zip_path} ({count} files, {os.path.getsize(zip_path):,} bytes)")
    return zip_path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=".", help="repo root (default: current folder)")
    ap.add_argument("--out", default="dist", help="folder to write the zip into")
    ap.add_argument("--bundle", action="store_true",
                    help="also build the Autodesk App Store .bundle zip")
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
    privacy_path = os.path.join(args.repo, "PRIVACY.md")
    if not os.path.isfile(privacy_path):
        missing.append("../PRIVACY.md")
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
        for full, rel in addin_files(addin_dir):
            if rel == "help.html":
                z.writestr(f"{ADDIN}/{rel}", help_html(addin_dir, privacy_path))
            else:
                z.write(full, f"{ADDIN}/{rel}")
            count += 1
        z.writestr(f"{ADDIN}/PRIVACY.txt", privacy_text(privacy_path))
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

    bundle_path = ""
    if args.bundle:
        bundle_path = build_bundle(addin_dir, manifest, version, args.out, privacy_path)

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"version={version}\n")
            f.write(f"zip={zip_path}\n")
            f.write(f"bundle={bundle_path}\n")


if __name__ == "__main__":
    main()
