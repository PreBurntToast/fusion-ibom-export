#!/bin/bash
# PcbIbomExport add-in installer for Autodesk Fusion (macOS).
# Double-click to run. Copies the add-in into Fusion's own AddIns folder,
# where Fusion finds and loads it automatically. Running a newer copy of
# this installer also updates an older install.

cd "$(dirname "$0")" || exit 1
SRC="$PWD/PcbIbomExport"
BASE="$HOME/Library/Application Support/Autodesk"

finish() { echo; read -r -p "Press Return to close this window..." _; exit "$1"; }

echo
echo "Interactive PCB BOM - add-in installer for Autodesk Fusion"
echo "=========================================================="
echo

if [ ! -f "$SRC/PcbIbomExport.py" ]; then
  echo "Couldn't find the PcbIbomExport folder next to this installer."
  echo "Unzip the whole download first, then run this from the unzipped folder."
  finish 1
fi

# Older installs name the settings folder "Autodesk Fusion 360", newer ones
# "Autodesk Fusion"; use whichever exists.
DEST=""
for name in "Autodesk Fusion 360" "Autodesk Fusion"; do
  if [ -d "$BASE/$name/API" ]; then
    DEST="$BASE/$name/API/AddIns"
    break
  fi
done

if [ -z "$DEST" ]; then
  echo "Couldn't find Fusion's settings folder. Looked for:"
  echo "  $BASE/Autodesk Fusion 360/API"
  echo "  $BASE/Autodesk Fusion/API"
  echo
  echo "Start Fusion once so it creates that folder, then run this again."
  echo "Or install manually - see the README on GitHub."
  finish 1
fi

echo "Installing to:"
echo "  $DEST/PcbIbomExport"
echo

if ! { mkdir -p "$DEST" && rm -rf "$DEST/PcbIbomExport" && cp -R "$SRC" "$DEST/"; }; then
  echo "Copying failed. Quit Fusion and try again, or install manually -"
  echo "see the README on GitHub."
  finish 1
fi

# Files from a download carry macOS's "quarantine" flag; clear it on the
# installed copy so Fusion can load the add-in's files without complaint.
xattr -dr com.apple.quarantine "$DEST/PcbIbomExport" 2>/dev/null

echo "Done!"
echo
echo "Restart Fusion (quit and reopen it if it's open). The add-in loads by"
echo "itself: open a board in the PCB editor, go to the Utilities tab, and"
echo "find the \"Interactive PCB BOM\" button in the ADD-INS panel."
finish 0
