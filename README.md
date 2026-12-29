# <img src="assets/logo-120.png" width="48" height="48" alt="" align="top"> Interactive PCB BOM for Fusion

![The BOM in a web browser: click a part in the list and it lights up on the board](assets/screenshots/bom.png)

<p>
<img src="assets/screenshots/toolbar.png" height="160" alt="The Interactive PCB BOM button in Fusion's PCB editor, Utilities tab, ADD-INS panel">
&nbsp;
<img src="assets/screenshots/dialog.png" height="160" alt="The options dialog">
</p>

A Fusion 360 add-in that turns the PCB you have open into a browser-based,
clickable bill of materials — for ordering parts and for hand assembly.
Click a part in the list and it lights up on a picture of the board, and
vice versa. Handy for DIY builders, kit assembly, or anyone who'd rather
see where parts go than read reference designators off a spreadsheet.

It's built on [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)
by qu1ck, which does the BOM generation; this project connects it to
Fusion. (This repo is `fusion-ibom-export`; the add-in is called
**Interactive PCB BOM**.)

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
| Run | Click a permanent button in the Utilities tab | From *Scripts and Add-ins → Scripts*, each time |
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

1. Download `PcbIbomExport-vX.Y.Z.zip` from the
   [latest release](https://github.com/PreBurntToast/fusion-ibom-export/releases/latest)
   and extract it (Windows: right-click → **Extract All…**).
2. Run the installer for your computer:
   - **Windows:** double-click `Install (Windows).bat`. If Windows shows
     "Windows protected your PC", click **More info → Run anyway**.
   - **Mac:** double-click `Install (Mac).command`. The first time, macOS
     may block it because it was downloaded: open **System Settings →
     Privacy & Security**, scroll down, and click **Open Anyway**.
3. Restart Fusion.

That's it. The installer copies the add-in into Fusion's own add-ins
folder, where Fusion finds it and starts it automatically every time —
no **+** button, no "Run on Startup" checkbox. **To update**, run a newer
release's installer the same way; it replaces the old version.

**Installed an older version with the + button?** Remove that entry
first so Fusion doesn't load two copies: **Utilities → Scripts and
Add-ins → Add-Ins tab**, select PcbIbomExport, click **Stop**, then
**−**. Then run the installer.

### Other ways to install

- **Copy it in yourself:** put the `PcbIbomExport` folder from the zip
  into Fusion's add-ins folder, then restart Fusion.
  - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns` (paste
    into File Explorer's address bar)
  - Mac: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns`
    (Finder → **Go → Go to Folder…**, paste)
  - If you have an `Autodesk Fusion` folder without the "360", use that
    one instead.
- **Keep it anywhere, with the + button:** for example if you've changed
  Fusion's add-in location in Preferences. In **Utilities → Scripts and
  Add-ins**, switch to the **Add-Ins** tab (not Scripts — an add-in added
  from the Scripts tab won't keep its button), click **+**, select the
  `PcbIbomExport` folder, then **Run**. Keep the whole folder together,
  including `lib/`.

## Usage (add-in)

1. Open your PCB in the Board Layout editor.
2. Go to the **Utilities** tab. The **Interactive PCB BOM** button is in
   the **ADD-INS** panel, next to Fusion's Scripts and Add-Ins button.
3. Click **Interactive PCB BOM**.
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

## Platforms

Tested on **Windows**. **macOS is in testing**: the add-in and its Mac
installer should work, but haven't been confirmed on a real Mac yet. If
you try it there, please report back in
[issue #3](https://github.com/PreBurntToast/fusion-ibom-export/issues/3).

## Privacy

Interactive PCB BOM collects no data and makes no network connections.
Everything runs on your computer. See the full
[privacy policy](PRIVACY.md).

## Maintainers

How releases and Autodesk App Store updates are shipped, and how to hand
the project over: [MAINTAINING.md](MAINTAINING.md). Code and build
details: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
