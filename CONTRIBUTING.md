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
