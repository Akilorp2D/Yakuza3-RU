# Polivanov naming variant (1.3)

The default 1.2 manual content is unchanged. This variant reuses an exact historical manual payload, first reproduces the audited 1.0 names migration on all eight affected text resources (5,641 name contexts, zero blocked), then proves the current 1.2 bytes by re-applying the known later subtitle correction and karaoke tutorial patches. Only after that verification are those same corrections applied to the historical Polivanov text. The historical payload itself mixed five proper names; the included clean_names.py normalizes these using an explicit same-length glossary while preserving Russian culinary loanwords and the non-Japanese name Jin. This final cleanup does not alter timing anchor positions. The five 2048x512 HD character title textures use the same complete 33-letter brush alphabet and layout algorithm. Eleven resources retain exact 1.2 bytes, including the no-log runtime; the karaoke text and language selector behavior remain unchanged by the naming variant.

Prerequisites: Python 3.13, Pillow 12.3.0; exact historical pre-name-revision full payload ZIP as identified by the existing localization manifest; exact final 1.2 manual ZIP; a verified clean stock resource directory matching the pinned stock hashes. Do not copy or overwrite a running game.

From the repository root, run:

    python -B -X utf8 Localization/Names-Revision/Polivanov/build_polivanov.py --repo . --previous <historical-payload.zip> --current <final-1.2-manual.zip> --stock <clean-resource-dir> --out <new-dir>

This creates a full offline manual ZIP, the alternate installer manifest, and an overlay ZIP containing eleven Y3D1 stock-to-variant deltas. The builder checks source/resource hashes, patch ranges, title metadata, reconstructed overlay hashes and every manual ZIP entry.

The checked-in alternate HD DDS files are reproducible using the included render_titles.py and the existing full brush glyph atlas. The optional renderer verifies that a supplied directory of approved default HD PNGs reproduces pixel-identically before making alternate titles. Compress the new PNGs with Microsoft's DirectXTex texconv dec2026 as documented in texconv-provenance.json:

    texconv -nologo -f BC3_UNORM -m 1 -dx9 -bc u -o <new-dds-dir> <new-png-dir>/*.png

The DDS and PNG sources are included for reproducibility. The proprietary full game files, previous archive, stock data, texconv executable, and built manual ZIP are not part of this source folder.

Scope of evidence: static text comparisons, DDS dimensions/format and alpha bounds, exact delta rebuild and manual archive checks. Native game verification remains separate.

## Additional regional graphics
The final alternate edition also applies nine exact, SHA-checked DDS byte-region patches via `regional_graphics.py` and `regional-patches.json`. These cover map labels, karaoke cover, coliseum rules, and captions in two 2D archives. Only targeted entries receive replacement data; all untargeted PAR entries are preserved exactly. The final overlay contains 11 modified resources (eleven shared resources remain byte-identical to current v1.2).
