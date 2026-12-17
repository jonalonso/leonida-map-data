# Leonida Map data mirror

Backup copy of the files the **Leonida Map** Android app reads, so the app keeps working if the
original source is unavailable. The app always tries the original first and only falls back here.

## Source and licence

Map data and tiles from **[Open GTA 6 Map](https://github.com/fbritoferreira/gta6)** by fbritoferreira
and contributors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
(full text in [LICENSE](LICENSE)). The files here are mirrored **unmodified**.

The pin sprites include glyphs from [Lucide](https://lucide.dev), under the ISC licence.

Grand Theft Auto, its names, logos, map art and in-game screenshots belong to Rockstar Games and
Take-Two Interactive. They are not part of this mirror and not covered by its licence; in-game
screenshots are not copied here.

## What is mirrored

| Path | Source |
|---|---|
| `mobile/version.json` | `https://gta6.fbritoferreira.com/mobile/version.json` |
| `mobile/geojson/*.geojson`, `mobile/sprite*` , `data/categories.json`, `data/l10n-es.json` | same paths on `gta6.fbritoferreira.com` |
| Release `tiles`: `leonida-day.pmtiles`, `leonida-night.pmtiles` | release `tiles` of the original repository |

## Sync

`.github/workflows/sync.yml` runs `scripts/sync.py` once a day. It downloads to a temporary folder,
validates every file (JSON parses, PNG signature, location count, PMTiles header) and only then
replaces the copy. If the source is down, missing or returns broken files, the job fails and the
last good copy stays in place.
