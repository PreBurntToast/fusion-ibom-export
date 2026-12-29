# Contributing

## Working on the add-in

Load your clone's `PcbIbomExport/` folder in Fusion with **Utilities →
Scripts and Add-ins → Add-Ins tab → +** (from the Add-Ins tab, not the
Scripts tab), so edits in the repo take effect directly. If you also have
a copy installed in Fusion's own AddIns folder, remove one of them so
Fusion doesn't load two.

- **Names must match.** Fusion only recognizes the add-in if the folder,
  the `.py` file and the `.manifest` file share one name
  (`PcbIbomExport`). Rename all three together, or none.
- **Restart Fusion after editing.** Fusion caches the add-in's Python
  module, so Stop then Run in the same session doesn't reliably pick up
  code changes.
- **Bundled InteractiveHtmlBom** lives in `PcbIbomExport/lib/`. See
  [`lib/README.md`](PcbIbomExport/lib/README.md) for how to update it.
- **Logo:** `assets/make_logo.py` draws it and writes every size: the
  App Store icon (`assets/logo-120.png`) and the toolbar icons in
  `PcbIbomExport/Resources/PcbIbomExport/`. Change the logo there and
  re-run it rather than editing the PNGs by hand.
- **Installers** for the release zip are in `install/`.
  `.gitattributes` keeps their line endings right (CRLF for the `.bat`,
  LF for the `.command`).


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

## Autodesk App Store package (maintainers)

`PcbIbomExport/help.html` is the page behind the info (**i**) button in the add-in's
dialog (`Command.helpFile`, Fusion's version of F1 help). The build replaces
its `<!--PRIVACY-->` placeholder with `PRIVACY.md` rendered to HTML, so edit
the policy only in `PRIVACY.md`. The App Store checklist also asks for at least
1500 characters each in the description and usage instructions
(`appstore/LISTING.md`).

For an App Store submission, build the `.bundle` package alongside the
normal zip:

```
python .github/scripts/build_release.py --out dist --bundle
```

This adds `dist/PcbIbomExport-v<version>-appstore.zip`, containing
`PcbIbomExport.bundle/` with a `PackageContents.xml` and the add-in in
`Contents/`, the same layout as other App Store add-ins. The release
workflow builds it too and attaches it to every GitHub release. For
shipping App Store updates and handing the project over, see
[MAINTAINING.md](MAINTAINING.md).

- **Keep `BUNDLE_UPGRADE_CODE` in `build_release.py` unchanged, forever.**
  Windows installers use it to recognize new versions as upgrades. Each
  version's `ProductCode` is derived from the version number
  automatically.
- **Keep the manifest's `"id"` unchanged** for the same reason.
- **Privacy policy:** the App Store requires its full text inside the
  add-in. The build copies the repo's `PRIVACY.md` into both zips as
  `PRIVACY.txt`, so edit only `PRIVACY.md`.
- **Startup time:** Autodesk requires add-ins to load in under 0.005
  seconds. Only `os` and `adsk.core` are imported at the top of
  `PcbIbomExport.py`; everything else is imported inside the function
  that uses it. Keep it that way. To measure, run
  `setx APPLOG_FOR_PERFORMANCE yes`, restart Fusion, and search the newest
  log in `%LOCALAPPDATA%\Autodesk\Autodesk Fusion 360\<ID>\logs\` for
  "ran script". (1.3.0 measured 0.002 s load, 0.002 s run.)

