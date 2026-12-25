# Discussion record

## 2026-12-24 · Repeat gallery builds

Anthony asked in Codex on December 24, 2026

> What things can we speed up by 10x?

The [photo builder](scripts/build_gallery.py) can reuse the dimensions from a JPEG header when its bytes match the last build and all four smaller images are current. The test used all 42 gallery photos. The photo stage took 0.44 seconds instead of 27.98 seconds and produced identical photo records. This measurement excludes films, ZIP creation and publication.
