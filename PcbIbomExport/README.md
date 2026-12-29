# PcbIbomExport (Add-In)

This is the toolbar-button version of the export script one level up in
this repo. Instead of running a script manually each time, this adds a
permanent **"Interactive HTML BOM"** button on its own tab in Fusion's PCB
(Board Layout) editor.

**No Python or pip install needed.** A copy of InteractiveHtmlBom ships
inside the add-in's `lib/` folder and runs in Fusion's own built-in Python.
(Thanks to [Bavo](https://github.com/PreBurntToast/fusion-ibom-export/issues/3)
for the idea.)

If you'd rather run a single file you can read top to bottom, use
[`fusion_ibom_export.py`](../fusion_ibom_export.py) instead — but that one
does need Python and InteractiveHtmlBom installed yourself.

## Why this needs an add-in, not just a script

Fusion's Electronics/PCB editor is Autodesk EAGLE running inside Fusion,
with its own legacy toolbar system. Getting a button to actually render
there (as opposed to silently existing but never showing up — which is
what happens if you get any of the steps below wrong) took a lot of
trial and error. The two things that matter most:

## Install

The easiest way: download `PcbIbomExport-vX.Y.Z.zip` from the
[latest release](https://github.com/PreBurntToast/fusion-ibom-export/releases/latest),
unzip it somewhere permanent, and add the resulting `PcbIbomExport` folder
from Fusion's **Add-Ins** tab (step 2 below). The details that matter:

**1. Folder and file names must match exactly.** Fusion requires the
containing folder, the main `.py` file, and the `.manifest` file to all
share the same base name:

```
PcbIbomExport/
  PcbIbomExport.py
  PcbIbomExport.manifest
  Resources/
    PcbIbomExport/
      16x16.png
      32x32.png
      64x64.png
  lib/
    InteractiveHtmlBom/      <- bundled copy, don't remove
```

If you rename anything, rename all three consistently, or Fusion's
Add-Ins browser won't recognize the folder as a valid add-in at all.
Keep the `lib/` folder with the rest — the add-in can't make BOMs
without it.

**2. Add it from the Add-Ins tab, not the Scripts tab.** In *Scripts and
Add-ins*, make sure you're on the **Add-Ins** tab before clicking the
green `+`. If you accidentally add it while the Scripts tab is active,
Fusion files it as a one-shot script instead — it'll still technically
run, but its UI won't reliably persist, and you won't get a "Run on
Startup" option.

**3. Reload with a full Fusion restart while developing.** Fusion caches
an add-in's Python module in memory. Clicking Stop then Run again in the
same session doesn't reliably pick up code changes — fully quit and
reopen Fusion first if something isn't behaving as expected after an edit.

## Usage

1. Open your PCB in the Board Layout editor.
2. Look for the **"BOM Export"** tab in the ribbon (a new top-level tab,
   not a panel within Design/Utilities/etc).
3. Click **Interactive HTML BOM**.
4. Check whichever options you want in the dialog that appears, then
   click OK.
5. Choose a folder when prompted; find `<board-name>.html` there.

## Requirements

Just Fusion 360 with the Electronics workspace. InteractiveHtmlBom
(v2.13.0) is bundled in `lib/` — see [`lib/README.md`](lib/README.md) for
its license and how to update it.

For `.brd` files, ibom only needs plain Python and the standard library;
its wxPython and jsonschema dependencies are never used, so they aren't
bundled. That also means there's no compiled code in `lib/` that could
break when Fusion updates its built-in Python.

Tested on Windows. macOS should work the same way but hasn't been
confirmed yet — if you try it there, please report back in the issues.

## Customizing BOM options

Clicking the button shows a small dialog first, with checkboxes for the
most commonly wanted options:

- **Include copper tracks** — draws copper traces on the board view
- **Include nets** — includes net names in the BOM
- **Dark mode** — dark color scheme
- **Extra fields** — a comma-separated list of extra columns pulled from
  component attributes (e.g. `MPN,Supplier`)

For anything not covered by those checkboxes, `PcbIbomExport.py` still
has an `EXTRA_IBOM_ARGS` list near the top you can edit by hand — it's
combined with whatever's checked in the dialog every time. See the
comment above that constant for details, or the full flag list in
[ibom's own wiki](https://github.com/openscopeproject/InteractiveHtmlBom/wiki/Usage).

## A known limitation, worth knowing about

The button lives on its own dedicated tab rather than tucked next to
other plugins like SnapEDA or UltraLibrarian on the Utilities tab. That
placement was attempted and specifically did not work in testing — new
panels attached to Fusion's pre-existing tabs in this workspace didn't
render at all, while a brand-new tab reliably does. If a future Fusion
update changes this, the fix lives entirely in the `_attempt_placement()`
function in `PcbIbomExport.py`.
