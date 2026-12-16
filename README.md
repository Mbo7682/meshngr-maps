# Meshngr maps

Offline map data for the Meshngr app.

- Release `maps-latest` holds `denmark.pmtiles` (Denmark, southern Sweden, northern Germany, z0-15) and `manifest.json`.
- The "Publish Denmark map" workflow rebuilds it monthly from the Protomaps daily planet build.

Map data (c) OpenStreetMap contributors, licensed under the ODbL (https://www.openstreetmap.org/copyright). Tiles derived from Protomaps builds (https://protomaps.com).

> Note: `pending/publish-denmark-map.yml` is the monthly publish workflow. It must be moved to `.github/workflows/` by a token with the `workflow` scope (the box's GitHub login lacks it).
