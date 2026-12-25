# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `FontData.NFTR` in the player's own ROM | the game itself | the game's | only as a patch against it (the file is not in this repo) | all text | `tools/font_en.py`: own widths for ASCII; `M W N m w l & @ % # * + $ ~ " '` and the backtick drawn for this project (MIT, same as repo) |
| `tools/gfx_font.py` | drawn for this project | MIT, same as repo | yes | lettering of the redrawn sprites (`tools/gfx_en.py`) | none |
