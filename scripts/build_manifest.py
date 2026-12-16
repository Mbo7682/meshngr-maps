#!/usr/bin/env python3
"""Builds manifest/areas.json from areas/areas.json plus the per-area
<id>.json files published next to each map in the GitHub Release.

Areas without a published file are listed with status "pending" so the
app can show them as "coming soon". Usage:
  build_manifest.py <areas/areas.json> <dir with downloaded <id>.json> <out>
"""
import json, os, sys, datetime

areas_path, meta_dir, out = sys.argv[1:4]
spec = json.load(open(areas_path))
published = {}
if os.path.isdir(meta_dir):
    for name in os.listdir(meta_dir):
        if name.endswith('.json'):
            try:
                m = json.load(open(os.path.join(meta_dir, name)))
                if m.get('id') and m.get('url') and m.get('sha256') and m.get('size'):
                    published[m['id']] = m
            except Exception as e:
                print('skip', name, e, file=sys.stderr)

# Cross-check against the release: a map is only "ready" when its file is there with the announced size.
assets_tsv = os.path.join(meta_dir, 'assets.tsv')
if os.path.exists(assets_tsv):
    sizes = {}
    for line in open(assets_tsv):
        parts = line.rstrip('\n').split('\t')
        if len(parts) == 2:
            sizes[parts[0]] = int(parts[1])
    for aid in list(published):
        if sizes.get(aid + '.pmtiles') != published[aid]['size']:
            print('not ready (file missing or size differs):', aid, file=sys.stderr)
            del published[aid]

areas = []
for a in spec['areas']:
    m = published.get(a['id'])
    entry = {
        'id': a['id'], 'country': a['country'], 'name': a['name'], 'bbox': a['bbox'],
        'outline': a.get('outline', []),
        'minZoom': 0, 'maxZoom': (m or {}).get('maxZoom', 15),
        'status': 'ready' if m else 'pending',
        'url': m['url'] if m else None,
        'size': m['size'] if m else None,
        'sha256': m['sha256'] if m else None,
        'version': m['version'] if m else None,
    }
    if m and m.get('source'):
        entry['source'] = m['source']
    areas.append(entry)

manifest = {
    'format': 'meshngr-map-areas',
    'version': 1,
    'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    'attribution': '(c) OpenStreetMap contributors',
    'license': 'ODbL',
    'boundarySource': spec.get('boundarySource'),
    'countries': spec['countries'],
    'areas': areas,
}
os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
with open(out, 'w') as fh:
    json.dump(manifest, fh, ensure_ascii=False, separators=(',', ':'))
ready = sum(1 for a in areas if a['status'] == 'ready')
total = sum(a['size'] or 0 for a in areas)
print(f'{ready}/{len(areas)} areas ready, {total/1e9:.1f} GB published')

