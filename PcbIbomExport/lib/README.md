# Bundled dependencies

`InteractiveHtmlBom/` is an unmodified copy of
[InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)
**v2.13.0** by qu1ck, taken from its PyPI release. It's MIT-licensed; the
license is in `InteractiveHtmlBom-LICENSE.txt` next to this file.

It runs inside Fusion's built-in Python, so users don't need to install
Python or pip. For `.brd` files, ibom uses only pure Python and the standard
library: its wxPython and jsonschema dependencies are never loaded, so they
aren't bundled.

## Updating to a newer ibom version

```
pip download --no-deps InteractiveHtmlBom -d tmp
```

Unzip the downloaded `.whl` (it's a zip file), replace the
`InteractiveHtmlBom/` folder here with the new one, copy its
`*.dist-info/licenses/LICENSE` over `InteractiveHtmlBom-LICENSE.txt`, and
update the version number above. Don't commit any `__pycache__` folders.
