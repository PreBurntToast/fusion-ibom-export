# fusion-ibom-export

<img width="299" height="157" alt="image" src="https://github.com/user-attachments/assets/9266d9c9-ef51-40ba-a1f3-b851edcb8302" />

Export the board open in Fusion 360's Electronics workspace to an
EAGLE-compatible `.brd` file and generate an
[Interactive HTML BOM](https://github.com/openscopeproject/InteractiveHtmlBom)
from it, without leaving Fusion.

## Two ways to use this

**Use the add-in** unless you have a specific reason not to. It puts a
permanent button in Fusion's PCB editor, and it doesn't need Python or
anything else installed. Download it from the
[latest release](https://github.com/PreBurntToast/fusion-ibom-export/releases/latest),
then follow [Install (add-in)](#install-add-in) below.

| | [`PcbIbomExport/`](PcbIbomExport/) add-in — **recommended** | [`fusion_ibom_export.py`](fusion_ibom_export.py) script |
|---|---|---|
| Type | Add-in with a toolbar button | Plain script |
| Setup | Add one folder — no Python or pip needed, InteractiveHtmlBom is bundled | Copy one file in, plus install Python and InteractiveHtmlBom yourself |
| Run | Click a permanent button in a "BOM Export" tab | From *Scripts and Add-ins → Scripts*, each time |
| Options | Checkboxes in a dialog | Edit a list in the file |
| Best for | Most people — one click, nothing else to install | People who already have Python, or want one short file they can read |

Both do the same export + BOM generation underneath.

## What this does

Fusion 360's Electronics API (`adsk.electron`) can export the currently open
PCB straight to EAGLE 9.6.2 `.brd` format. InteractiveHtmlBom already parses
`.brd` files natively. This script wires the two together: export, then call
`generate_interactive_bom` for you, in one step from Fusion's Scripts menu.

## Requirements

- Fusion 360 with the Electronics workspace. Fusion's Electronics API is
  currently in **preview** — see
  [Autodesk's docs](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ElectronicsIntro.htm).
- **Add-in:** nothing else. It ships with its own copy of
  InteractiveHtmlBom and runs in Fusion's built-in Python. (Thanks to
  [Bavo](https://github.com/PreBurntToast/fusion-ibom-export/issues/3)
  for the idea.)
- **Script only:** [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)
  installed for a **standalone Python on your system PATH** — not
  Fusion's own bundled Python. Fusion embeds Python inside its own
  process rather than launching a separate `python.exe`, so there's
  nothing to install into there, and even if there were, Fusion replaces
  its entire bundled-Python folder on every update anyway.

  ```
  # Windows
  py -m pip install InteractiveHtmlBom wxpython jsonschema

  # Mac/Linux
  python3 -m pip install InteractiveHtmlBom wxpython jsonschema
  ```

  The script will tell you this exact command if it can't find
  InteractiveHtmlBom. (Thanks to
  [Funkenjaeger](https://github.com/Funkenjaeger) for catching and
  diagnosing this.)

## Install (script)

1. Download `fusion_ibom_export.py` from this repo (or `git clone` it).
2. In Fusion 360: **Utilities tab → Scripts and Add-ins → Scripts tab → +**
   (green plus) → select the downloaded file.

## Usage (script)

1. Open your PCB in Fusion's Electronics workspace (Board editor).
2. Run this script from the Scripts and Add-ins dialog.
3. Choose a folder to save the BOM in when prompted.
4. Find `<board-name>.html` in that folder.

## Install (add-in)

Fusion is strict about add-in folder structure, more so than for scripts.
Get these details right or the Add-Ins browser won't recognize the
folder at all:

1. Download `PcbIbomExport-vX.Y.Z.zip` from the
   [latest release](https://github.com/PreBurntToast/fusion-ibom-export/releases/latest)
   and unzip it somewhere permanent (Fusion loads the add-in from wherever
   you put it, so don't leave it in Downloads). You'll get a ready-to-use
   `PcbIbomExport/` folder. (Or `git clone` the repo and use its
   `PcbIbomExport/` folder.)
2. The folder name, the main `.py` file, and the `.manifest` file must
   all share the same base name — this repo already ships them correctly
   matched:
   ```
   PcbIbomExport/
     PcbIbomExport.py
     PcbIbomExport.manifest
     Resources/
       PcbIbomExport/
         16x16.png, 32x32.png, 64x64.png
     lib/
       InteractiveHtmlBom/      <- bundled copy, keep it with the rest
   ```
   If you rename anything, rename all three consistently, and copy the
   whole folder including `lib/`.
3. In Fusion: **Utilities tab → Scripts and Add-ins → Add-Ins tab**
   (not the Scripts tab — this matters, see note below) **→ +** (green
   plus) → select the `PcbIbomExport` folder.
4. Select it in the list and click **Run**. Check **Run on Startup** if
   you want it to load automatically every time you open Fusion.

**Why the Add-Ins tab specifically matters:** if you add this folder
while the Scripts tab is active instead, Fusion files it as a one-shot
script rather than a persistent add-in. It'll still technically run, but
the toolbar button won't reliably survive, and you won't get a "Run on
Startup" option. If that happens, remove it from the Scripts list (select
it, click `-`) and re-add it from the Add-Ins tab instead.

**While developing/testing:** Fusion caches an add-in's Python module in
memory. Clicking Stop then Run again in the same session doesn't always
pick up code changes — fully quit and reopen Fusion if something seems
stale after an edit.

## Usage (add-in)

1. Open your PCB in the Board Layout editor.
2. Look for the **"BOM Export"** tab in the ribbon — a new top-level tab,
   not a panel tucked inside Design/Utilities/etc.
3. Click **Interactive HTML BOM**.
4. Check whichever options you want in the dialog, then click OK.
5. Choose a folder when prompted; find `<board-name>.html` there.

No separate install needed — the add-in uses its bundled copy of
InteractiveHtmlBom.

## Customizing BOM options

InteractiveHtmlBom supports many more options than just where to save the
file — drawing copper tracks, adding extra columns from your component
data, dark mode, and more.

- **Add-in:** clicking the button shows a dialog with checkboxes for the
  common options (include tracks, include nets, dark mode, extra fields)
  — no file editing needed.
- **Script:** `fusion_ibom_export.py` has an `EXTRA_IBOM_ARGS` list near
  the top you can edit by hand to add any of ibom's command-line flags:

  ```python
  EXTRA_IBOM_ARGS = ["--include-tracks", "--include-nets"]
  ```

Both have an `EXTRA_IBOM_ARGS`-style escape hatch for anything not
covered by the add-in's dialog. See the comment above that constant in
either file for more examples, or the full flag list in
[ibom's own wiki](https://github.com/openscopeproject/InteractiveHtmlBom/wiki/Usage).

## Why not just run the ibom script directly?

You still can — InteractiveHtmlBom already supports Eagle/Fusion360 `.brd`
files natively. This just automates the manual **File → Export → EAGLE →
Board (.brd)** step in Fusion so you don't have to do it by hand every time
you want an updated BOM.

## Releasing a new version (maintainers)

Releases are automatic. Bump `"version"` in
`PcbIbomExport/PcbIbomExport.manifest` (e.g. `1.0.0` → `1.1.0`) and push to
`main`. The [release workflow](.github/workflows/release.yml) builds
`PcbIbomExport-v<version>.zip`, checks that everything the add-in needs is
in it, and publishes a GitHub release with the zip and the plain script
attached. Pushes that don't change the version just run the build as a
check. To test a build locally first:

```
python .github/scripts/build_release.py --out dist
```

## License

MIT
