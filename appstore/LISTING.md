# Autodesk App Store listing text

Text submitted to the Autodesk App Store, field by field. Reuse it for the macOS
submission and for updates. Limits are the form's character limits.

## App Name (50)

```
Interactive PCB BOM
```

## App Short Description (200)

```
Turn the PCB open in Fusion into a clickable, browser-based BOM. Click a part in the list to see it on the board. Made for ordering parts and hand assembly.
```

## App Description (4000)

```
Interactive PCB BOM turns the board you have open in Fusion's PCB editor into a clickable bill of materials that opens in any web browser. Click a part in the list and it lights up on a picture of the board; click a part on the board and it's highlighted in the list. It's made for ordering parts and for hand assembly: DIY builders, kit makers, and anyone who'd rather see where each part goes than read reference designators off a spreadsheet.

Features:
- One click from Utilities > ADD-INS in the PCB editor.
- Options for copper tracks, net names, dark mode, and extra BOM columns from your parts' attributes (such as MPN or supplier).
- The result is a single, self-contained HTML file. Send it to whoever is assembling the board; they don't need Fusion or any other software to view it.
- Nothing else to install. The BOM engine is included and runs inside Fusion.
- Built-in help: the info (i) button in the add-in's dialog opens a help page.
- Collects no data and makes no network connections. Privacy policy: https://github.com/PreBurntToast/fusion-ibom-export/blob/main/PRIVACY.md

In the BOM page:
- Parts with the same value and footprint are grouped into one row with a quantity, ready to paste into a parts order. You can also ungroup them, or list them by net.
- Sourced and Placed checkboxes let you tick parts off as you order and solder them. The ticks are remembered in your browser, so you can close the page and pick up where you left off.
- Filter the list by value or footprint, or type a reference such as R5 to find one part.
- View the front, the back, or both sides side by side, and choose the layout that fits your screen.
- Pin 1 can be marked, and the board picture zooms and pans with the mouse.
- With tracks and nets included, click a net to highlight it across the board.

Requirements: Autodesk Fusion with the Electronics workspace, on Windows.

BOM generation is done by InteractiveHtmlBom by qu1ck (MIT license), an open-source project widely used with KiCad and other PCB tools. Interactive PCB BOM is free and open source: https://github.com/PreBurntToast/fusion-ibom-export
```

## Publisher Privacy Policy

```
https://github.com/PreBurntToast/fusion-ibom-export/blob/main/PRIVACY.md
```

## Version Number

```
1.3.3
```

## Version Description

```
First Autodesk App Store release. Button in Utilities > ADD-INS; options for tracks, nets, dark mode and extra fields; InteractiveHtmlBom 2.13.0 included, so no separate install is needed.
```

## General Usage Instructions

```
1. Open your board in Fusion's PCB editor. The add-in works on the board that is open and active, so switch to the board document first if you have a schematic or 3D design open.
2. Go to the Utilities tab. In the ADD-INS panel, click Interactive PCB BOM. A small options dialog opens.
3. Choose any options. All of them are optional, and the defaults make a plain BOM:
   - Include copper tracks: draws the copper traces on the board picture.
   - Include nets: adds net names, so you can highlight a whole net.
   - Dark mode: starts the BOM page in a dark color scheme.
   - Extra fields: extra BOM columns taken from your parts' attributes, comma-separated, such as MPN,Supplier. Leave it empty for none.
4. Click OK, then choose the folder to save the BOM in. The add-in exports the board and builds the BOM; this usually takes a few seconds, and a message tells you when it's done.
5. Open <board name>.html from that folder in any web browser.

Using the BOM page:
- Click a row to highlight that part on the board, or click a part on the board to find its row.
- Tick the Sourced and Placed checkboxes as you order and solder parts; your browser remembers them.
- Tracks and nets are hidden by default even when included. Click the gear (settings) icon in the page to show them.
- Send the HTML file to whoever is assembling the board. It is self-contained and needs no other software.

Help: click the info (i) button in the lower-left corner of the options dialog to open the help page, which also includes the full privacy policy. Run the add-in again any time the board changes, to get an up-to-date BOM.
```

## Installation/Uninstallation (1000)

```
The installer adds Interactive PCB BOM to Fusion's add-ins for the current user (%APPDATA%\Autodesk\ApplicationPlugins\PcbIbomExport.bundle). Fusion loads it automatically at startup; restart Fusion after installing. The button is on the PCB editor's Utilities tab, in the ADD-INS panel.

To uninstall, open Windows Settings > Apps > Installed apps, select Interactive PCB BOM, choose Uninstall, then restart Fusion.
```

## Support Information (1000)

```
Email: tittles.pewter-1f@icloud.com
Or open an issue on GitHub: https://github.com/PreBurntToast/fusion-ibom-export/issues

This is a free, open-source project maintained in spare time; replies are usually within a few days. When reporting a problem, please include your Fusion version and any error message shown.
```

## Additional Information (2000)

```
Source code, release notes and the plain-script version: https://github.com/PreBurntToast/fusion-ibom-export

The BOM is generated by InteractiveHtmlBom 2.13.0 (https://github.com/openscopeproject/InteractiveHtmlBom), included unmodified under its MIT license. The add-in exports the open board through Fusion's Electronics API and runs InteractiveHtmlBom inside Fusion's built-in Python, so no separate Python install is needed.
```

## Known Issues (1000)

```
- Uses Fusion's Electronics API, which Autodesk currently marks as preview; a future Fusion update could require an add-in update.
- Windows only for now. A macOS version is in testing.
- In the BOM page, copper tracks and nets are hidden by default even when included; turn them on with the gear (settings) icon.
```

## Learn More Url

```
https://github.com/PreBurntToast/fusion-ibom-export
```

## Commands: name / where / description

```
Interactive PCB BOM | PCB editor > Utilities tab > ADD-INS panel | Exports the open board and creates a clickable, browser-based BOM, with options for tracks, nets, dark mode and extra fields.
```
