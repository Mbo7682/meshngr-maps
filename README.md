# Meshngr maps

Offline map data for the [Meshngr](https://meshngr.com) app.

The map is [OpenStreetMap](https://www.openstreetmap.org) data packaged as a single [PMTiles](https://docs.protomaps.com/pmtiles/) archive. It covers **Denmark, southern Sweden and northern Germany** (bounding box 7.5, 53.0 to 16.5, 58.5) from zoom 0 to 15, which is street level. The app downloads it once and then shows maps without any internet connection.

## Download

Both files are public and need no sign-in. They live in the `maps-latest` release, which is always the newest map.

| File | Address |
| --- | --- |
| Manifest (what the app reads first) | <https://github.com/Mbo7682/meshngr-maps/releases/download/maps-latest/manifest.json> |
| Map | <https://github.com/Mbo7682/meshngr-maps/releases/download/maps-latest/denmark.pmtiles> |

The map file is about 2 GB. Downloads redirect to GitHub's file storage, so use `curl -L`.

## Manifest fields

`manifest.json` describes the map, so the app can check what it downloaded.

| Field | Meaning |
| --- | --- |
| `name` | Map name, `denmark` |
| `version` | Date of the Protomaps build the map was cut from, as `YYYYMMDD` |
| `url` | Where to download `denmark.pmtiles` |
| `bbox` | Coverage as west, south, east, north in degrees |
| `minZoom`, `maxZoom` | Zoom range, 0 to 15 |
| `size` | File size in bytes |
| `sha256` | SHA-256 of the map file, which the app verifies after download |
| `attribution` | Text to show on the map |
| `license` | Data licence, `ODbL` |
| `source` | The Protomaps build the map was extracted from |

To check a download yourself: `sha256sum denmark.pmtiles` should print the `sha256` value from the manifest.


## Map areas (all launch countries)

Since December 2026 the app can save a map anywhere in the 41 launch countries. Each country is one map file, and big countries are split into regions so every file stays well under GitHub's 2 GB limit:

| Split | How |
| --- | --- |
| USA | 50 states and District of Columbia |
| Canada | 13 provinces and territories |
| Germany, Poland, Finland, Norway, Sweden, Ukraine | first-level regions (states, voivodeships, regions, counties, län, oblasts) |
| France | 13 mainland regions (including Corsica) |
| United Kingdom | Scotland, Wales, Northern Ireland, London and the 8 other English regions |
| Spain, Italy | autonomous communities / regions |

| File | Address |
| --- | --- |
| Area list (what the app reads) | <https://raw.githubusercontent.com/Mbo7682/meshngr-maps/main/manifest/areas.json> |
| Map files | release [maps-2026-12](https://github.com/Mbo7682/meshngr-maps/releases/tag/maps-2026-12), one `<area id>.pmtiles` per area |

`manifest/areas.json` (format `meshngr-map-areas`, version 1) lists every country and every area with: `id`, `country`, `name` (en/da/de), `bbox`, `outline` (coarse rings used to find the area around a position), `minZoom`, `maxZoom`, `status` (`ready` or `pending`), `url`, `size`, `sha256`, `version` (Protomaps build date) and `source`. Areas still being built are `pending` with no URL; the app shows them as "coming soon".

How it is built: `scripts/prepare_areas.py` turns Natural Earth 1:10m admin-1 boundaries (public domain, naturalearthdata.com) into the cut polygons in `areas/regions/` and the list `areas/areas.json`. The *Build map areas* workflow (`.github/workflows/build-areas.yml`, started by hand under Actions) cuts each area from a Protomaps planet build with `pmtiles extract --region` (range requests only, zoom 0 to 15, or 14 if a file would pass 1.95 GB), uploads it to the release and rebuilds `manifest/areas.json` with `scripts/build_manifest.py`.

The Denmark file and `manifest.json` in `maps-latest` stay as they are for app builds up to 39.

## How the map is built

The workflow *Publish Denmark map* (`.github/workflows/publish-denmark-map.yml`) runs on the 1st of every month at 06:17 UTC, and can be started by hand under Actions. It:

1. Finds the latest daily planet build at build.protomaps.com.
2. Cuts the Denmark area out of it with the `pmtiles extract` command, zoom 0 to 15.
3. Writes `manifest.json` with the size, checksum and this repository's download address.
4. Replaces the `maps-latest` release with the new files.

It never reads from tile.openstreetmap.org.

> Status: the workflow file is currently staged in `pending/` and is not active yet. See [pending/README.md](pending/README.md).

## How the app uses it

When you ask for a map, the app fetches `manifest.json`, downloads the area you chose from `denmark.pmtiles`, checks its SHA-256 and stores it on the device. Nothing about you is sent beyond what any HTTPS request reveals, such as your IP address.

## Attribution and licence

Map data (c) [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the [Open Database Licence (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). Tiles are derived from [Protomaps](https://protomaps.com) builds. If you reuse the map, keep that attribution.

## Related repositories

- [meshngr-web](https://github.com/Mbo7682/meshngr-web): the meshngr.com website.
- The app itself is developed in a private repository.
