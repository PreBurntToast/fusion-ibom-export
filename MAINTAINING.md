# Maintaining Interactive PCB BOM

This is the handover guide: everything needed to keep the project going
without the original maintainer. For how the code works and how to build it,
see [CONTRIBUTING.md](CONTRIBUTING.md).

## What exists, and where

| Thing | Where | Who controls it |
|---|---|---|
| Source code, issues, releases | [github.com/PreBurntToast/fusion-ibom-export](https://github.com/PreBurntToast/fusion-ibom-export), branch `main` (the only branch) | GitHub account `PreBurntToast` |
| Release builds | GitHub Actions ([release.yml](.github/workflows/release.yml)); runs on every push to `main` | The repo itself, no secrets needed |
| Autodesk App Store listing | "Interactive PCB BOM", App ID `5862040961963962830`, publisher **BurntToast Engineering**, Publisher Corner on the Autodesk App Store | The Autodesk account that owns the publisher profile |
| Support email | `tittles.pewter-1f@icloud.com`, an iCloud Hide My Email alias that forwards to the owner's private inbox | The owner's Apple ID |
| Repo social preview image | Repo Settings > General > Social preview (not stored in git; source file is [`assets/social-preview.png`](assets/social-preview.png)) | Repo admins |

There is one codebase. The GitHub release and the App Store upload are two
packagings of the same commit and the same version number, so they can't
drift apart.

## Shipping an update

1. Make the change and test it in Fusion (see CONTRIBUTING.md).
2. Bump `"version"` in `PcbIbomExport/PcbIbomExport.manifest`. Use three
   plain numbers (`1.4.0`, not `V1.4.0`); the App Store rejects anything
   else, and every App Store submission needs a new number.
3. Push to `main`. The workflow publishes release `v<version>` with:
   - `PcbIbomExport-v<version>.zip`: what users download from GitHub.
   - `PcbIbomExport-v<version>-appstore.zip`: the App Store package.
   - `fusion_ibom_export.py`: the plain script.
4. App Store: in Publisher Corner, open the app, **Edit** the Win64/English
   version, replace the App File with the `-appstore.zip` from the release,
   set the Version Number and Version Description, update any changed text
   from [`appstore/LISTING.md`](appstore/LISTING.md), then **Submit**.
   Autodesk reviews it (usually within a day) and emails a test link for
   the installer they build. Install it, check it, and approve it.

### App Store review checklist

Autodesk checks these on every submission (from their submission
guidelines):

- Description and General Usage Instructions are each at least 1500
  characters; at least 4 screenshots.
- Version is three plain numbers.
- Works in the current Fusion release; no crashes; errors are caught and
  shown in a message, not raised.
- Every input tolerates blanks, numbers and odd text.
- Help is reachable from the command: the info (i) button in the dialog
  (`help.html`).
- Uninstalling removes everything.
- Loads in under 0.005 s (see CONTRIBUTING.md for how to measure).
- The privacy policy is linked in the listing and in the app, and its full
  text ships inside the app (`PRIVACY.txt` and `help.html`, both generated
  from `PRIVACY.md`).

## Never change these

- `BUNDLE_UPGRADE_CODE` in `.github/scripts/build_release.py` and the
  `"id"` in the manifest. Windows and Fusion use them to recognize new
  versions as updates of the same app. Changing them makes users end up
  with two copies.
- The add-in's folder, `.py` and `.manifest` names (`PcbIbomExport`).
  Fusion requires them to match, and installed copies use this name.

## Handing over to a new owner

**GitHub.** Either add the new person as a collaborator (repo Settings >
Collaborators), or transfer the repo (Settings > General > Danger Zone >
Transfer ownership). GitHub redirects the old URL after a transfer, but
update the links listed below anyway.

**Autodesk App Store.** The listing belongs to the publisher account, not
to a person's Fusion licence. To hand it over, email Autodesk's App Store
team at `appsubmissions@autodesk.com` from the current publisher account,
with the App ID above, and ask them to move the app to the new owner's
publisher account. Don't delete the listing and resubmit: that loses the
App ID, reviews and download history.

**Support email.** The current address is a personal iCloud alias, so it
can't be handed over. The new owner should set up their own address and
replace it in all of these, then submit an App Store update:

- `PRIVACY.md` (Contact section; also update "Last updated")
- `PcbIbomExport/help.html` (Support section)
- `appstore/Help.txt` (Support section)
- `appstore/LISTING.md` (Support Information)
- `BUNDLE_SUPPORT_EMAIL` in `.github/scripts/build_release.py`
- The App Store form's Support Information field, and the publisher
  profile's support email in Publisher Corner

The old alias can then be deactivated in the old owner's iCloud settings.

**If the repo moves**, update every link to it, including `PRIVACY_URL` in
`PcbIbomExport.py` and `BUNDLE_URL` in `build_release.py`, plus the Privacy
Policy and Learn More URLs in the App Store form. This lists them all:

```
git grep -n "PreBurntToast/fusion-ibom-export"
```

The copyright line in `LICENSE` stays as it is; the MIT license already lets
a new owner keep developing and publishing the project.

## Open items

- **macOS:** the add-in is believed to work on macOS but hasn't been
  confirmed; tracked in [issue #3](https://github.com/PreBurntToast/fusion-ibom-export/issues/3).
  Once confirmed, add a Mac version to the same App Store listing (Publisher
  Corner > Add new OS/language version) rather than a new app. The bundle
  needs `BUNDLE_OS` set for Mac in `build_release.py`; check
  `PackageContents.xml` against an installed Mac App Store add-in first.
- **Electronics API:** Fusion's Electronics API is still marked preview by
  Autodesk. If a Fusion update breaks the board export, that is the place to
  look first (`export_and_generate_bom` in `PcbIbomExport.py`).
