#!/usr/bin/env python3
"""Builds the area list and cut-out polygons for the Meshngr offline maps.

Boundaries: Natural Earth 1:10m admin-1 states/provinces (public domain),
https://www.naturalearthdata.com. Output:
  areas/areas.json            one entry per downloadable area
  areas/regions/<id>.geojson  polygon handed to 'pmtiles extract --region'
Which countries are split is decided by SPLIT below (sized with
'pmtiles extract --dry-run' so each file stays well under GitHub's 2 GB limit).
"""
import json, math, os, re, sys, collections

SRC = sys.argv[1] if len(sys.argv) > 1 else 'ne_10m_admin_1_states_provinces.geojson'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'areas'

COUNTRIES = {
 'ALB': ('Albania','Albanien','Albanien'), 'AUT': ('Austria','Østrig','Österreich'),
 'BEL': ('Belgium','Belgien','Belgien'), 'BGR': ('Bulgaria','Bulgarien','Bulgarien'),
 'BIH': ('Bosnia and Herzegovina','Bosnien-Hercegovina','Bosnien und Herzegowina'),
 'CHE': ('Switzerland','Schweiz','Schweiz'), 'CYP': ('Cyprus','Cypern','Zypern'),
 'CZE': ('Czechia','Tjekkiet','Tschechien'), 'DEU': ('Germany','Tyskland','Deutschland'),
 'DNK': ('Denmark','Danmark','Dänemark'), 'ESP': ('Spain','Spanien','Spanien'),
 'EST': ('Estonia','Estland','Estland'), 'FIN': ('Finland','Finland','Finnland'),
 'FRA': ('France','Frankrig','Frankreich'), 'GBR': ('United Kingdom','Storbritannien','Vereinigtes Königreich'),
 'GRC': ('Greece','Grækenland','Griechenland'), 'HRV': ('Croatia','Kroatien','Kroatien'),
 'HUN': ('Hungary','Ungarn','Ungarn'), 'IRL': ('Ireland','Irland','Irland'),
 'ISL': ('Iceland','Island','Island'), 'ITA': ('Italy','Italien','Italien'),
 'LTU': ('Lithuania','Litauen','Litauen'), 'LUX': ('Luxembourg','Luxembourg','Luxemburg'),
 'LVA': ('Latvia','Letland','Lettland'), 'MDA': ('Moldova','Moldova','Moldau'),
 'MKD': ('North Macedonia','Nordmakedonien','Nordmazedonien'), 'MLT': ('Malta','Malta','Malta'),
 'MNE': ('Montenegro','Montenegro','Montenegro'), 'NLD': ('Netherlands','Nederlandene','Niederlande'),
 'NOR': ('Norway','Norge','Norwegen'), 'POL': ('Poland','Polen','Polen'),
 'PRT': ('Portugal','Portugal','Portugal'), 'ROU': ('Romania','Rumænien','Rumänien'),
 'SRB': ('Serbia','Serbien','Serbien'), 'SVK': ('Slovakia','Slovakiet','Slowakei'),
 'SVN': ('Slovenia','Slovenien','Slowenien'), 'SWE': ('Sweden','Sverige','Schweden'),
 'UKR': ('Ukraine','Ukraine','Ukraine'), 'XKS': ('Kosovo','Kosovo','Kosovo'),
 'USA': ('United States','USA','USA'), 'CAN': ('Canada','Canada','Kanada'),
}
NE_A3 = {'XKS': 'KOS'}
# Extra Natural Earth admin-0 codes folded into a country so the cut has no holes.
EXTRA_A3 = {'CYP': ['CYN']}

# Countries split into regions. 'adm1' = one area per admin-1 unit,
# 'group' = admin-1 units grouped by GROUPS[country].
SPLIT = json.loads(os.environ.get('MESHNGR_SPLIT', '{}')) or {
 'USA': 'adm1', 'CAN': 'adm1', 'DEU': 'adm1', 'FRA': 'group', 'GBR': 'group',
 'ESP': 'group', 'ITA': 'group', 'POL': 'adm1', 'FIN': 'adm1', 'NOR': 'adm1', 'SWE': 'adm1', 'UKR': 'adm1',
}

GB = {
 'Scotland': ('Scotland','Skotland','Schottland', ['Eastern','South Western','North Eastern','Highlands and Islands']),
 'Wales': ('Wales','Wales','Wales', ['West Wales and the Valleys','East Wales']),
 'Northern Ireland': ('Northern Ireland','Nordirland','Nordirland', ['Northern Ireland']),
 'London': ('London','London','London', ['Greater London']),
 'North East England': ('North East England','Nordøstengland','Nordostengland', ['North East']),
 'North West England': ('North West England','Nordvestengland','Nordwestengland', ['North West']),
 'Yorkshire and the Humber': ('Yorkshire and the Humber','Yorkshire and the Humber','Yorkshire and the Humber', ['Yorkshire and the Humber']),
 'East Midlands': ('East Midlands','East Midlands','East Midlands', ['East Midlands']),
 'West Midlands': ('West Midlands','West Midlands','West Midlands', ['West Midlands']),
 'East of England': ('East of England','Østengland','Ostengland', ['East']),
 'South East England': ('South East England','Sydøstengland','Südostengland', ['South East']),
 'South West England': ('South West England','Sydvestengland','Südwestengland', ['South West']),
}
FR = {r: (r, r, r, [r]) for r in ['Hauts-de-France','Grand Est',"Provence-Alpes-Côte-d'Azur",'Auvergne-Rhône-Alpes','Nouvelle-Aquitaine','Occitanie','Bourgogne-Franche-Comté','Pays de la Loire','Normandie','Centre-Val de Loire','Île-de-France']}
FR['Bretagne'] = ('Brittany','Bretagne','Bretagne',['Bretagne'])
FR['Corse'] = ('Corsica','Korsika','Korsika',['Corse'])
FR['Normandie'] = ('Normandy','Normandiet','Normandie',['Normandie'])
ES_NAMES = {'Foral de Navarra':('Navarre','Navarra','Navarra'),'País Vasco':('Basque Country','Baskerlandet','Baskenland'),
 'Cataluña':('Catalonia','Catalonien','Katalonien'),'Andalucía':('Andalusia','Andalusien','Andalusien'),
 'Castilla y León':('Castile and León','Castilla y León','Kastilien und León'),'Valenciana':('Valencia','Valencia','Valencia'),
 'Canary Is.':('Canary Islands','De Kanariske Øer','Kanarische Inseln'),'Islas Baleares':('Balearic Islands','Balearerne','Balearen'),
 'Castilla-La Mancha':('Castile-La Mancha','Castilla-La Mancha','Kastilien-La Mancha'),'Ceuta':('Ceuta and Melilla','Ceuta og Melilla','Ceuta und Melilla')}
ES = {}
for r in ['Foral de Navarra','País Vasco','Aragón','Cataluña','Extremadura','Andalucía','Galicia','Castilla y León','Valenciana','Murcia','Asturias','Cantabria','Canary Is.','Islas Baleares','La Rioja','Castilla-La Mancha','Madrid','Ceuta']:
    n = ES_NAMES.get(r, (r, r, r))
    ES[r] = (n[0], n[1], n[2], ['Ceuta','Melilla'] if r == 'Ceuta' else [r])
IT_NAMES = {'Apulia':('Apulia','Apulien','Apulien'),'Sicily':('Sicily','Sicilien','Sizilien'),'Sardegna':('Sardinia','Sardinien','Sardinien'),
 'Toscana':('Tuscany','Toscana','Toskana'),'Lombardia':('Lombardy','Lombardiet','Lombardei'),'Piemonte':('Piedmont','Piemonte','Piemont'),
 'Trentino-Alto Adige':('Trentino-South Tyrol','Trentino-Sydtyrol','Trentino-Südtirol'),'Valle d\'Aosta':('Aosta Valley','Aostadalen','Aostatal'),
 'Lazio':('Lazio','Lazio','Latium'),'Campania':('Campania','Campania','Kampanien'),'Calabria':('Calabria','Calabrien','Kalabrien')}
IT = {}
for r in ["Valle d'Aosta",'Piemonte','Lombardia','Trentino-Alto Adige','Liguria','Emilia-Romagna','Marche','Veneto','Friuli-Venezia Giulia','Abruzzo','Molise','Apulia','Basilicata','Calabria','Campania','Lazio','Toscana','Sicily','Sardegna','Umbria']:
    n = IT_NAMES.get(r, (r, r, r)); IT[r] = (n[0], n[1], n[2], [r])
GROUPS = {'GBR': GB, 'FRA': FR, 'ESP': ES, 'ITA': IT}

FRA_OVERSEAS = {'Guyane française','Martinique','Guadeloupe','Réunion','Mayotte'}
NOR_SKIP = {'Svalbard','Bouvet Island','Jan Mayen'}

def slug(s):
    s = s.lower()
    for a, b in (('ł','l'),('æ','ae'),('ø','oe'),('å','aa'),('ä','ae'),('ö','oe'),('ü','ue'),('ß','ss')):
        s = s.replace(a, b)
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def polys(geom):
    if geom['type'] == 'Polygon':
        return [geom['coordinates']]
    if geom['type'] == 'MultiPolygon':
        return geom['coordinates']
    return []

def keep_poly(a3, poly):
    xs = [p[0] for p in poly[0]]
    if a3 == 'USA' and max(xs) > 0:      # Aleutian islands west of 180
        return False
    if a3 == 'NLD' and min(xs) < -30:   # Caribbean Netherlands
        return False
    return True

def ring_area(r):
    return abs(sum(r[i][0]*r[i-1][1] - r[i-1][0]*r[i][1] for i in range(len(r)))) / 2

def dp(points, eps):
    if len(points) > 3 and points[0] == points[-1]:
        x0, y0 = points[0]
        far = max(range(len(points)), key=lambda i: (points[i][0]-x0)**2 + (points[i][1]-y0)**2)
        return dp_open(points[:far + 1], eps)[:-1] + dp_open(points[far:], eps)
    return dp_open(points, eps)

def dp_open(points, eps):
    if len(points) < 3:
        return points
    stack = [(0, len(points) - 1)]; keep = {0, len(points) - 1}
    while stack:
        s, e = stack.pop(); x1, y1 = points[s]; x2, y2 = points[e]
        dmax, idx = 0, None
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1e-12
        for i in range(s + 1, e):
            x, y = points[i]
            d = abs(dy*x - dx*y + x2*y1 - y2*x1) / L
            if d > dmax: dmax, idx = d, i
        if idx is not None and dmax > eps:
            keep.add(idx); stack += [(s, idx), (idx, e)]
    return [points[i] for i in sorted(keep)]

def rnd(r, n):
    return [[round(x, n), round(y, n)] for x, y in r]

def make_area(aid, a3, names, pls):
    pls = [p for p in pls if p and p[0]]
    xs = [pt[0] for p in pls for pt in p[0]]; ys = [pt[1] for p in pls for pt in p[0]]
    bbox = [round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)]
    # Cut polygon: outer rings only, lightly simplified (extract includes whole tiles anyway).
    cut = [[rnd(dp(p[0], 0.002), 4)] for p in pls]
    cut = [c for c in cut if len(c[0]) >= 4]
    # Outline for "which area am I in": biggest parts, coarsely simplified.
    parts = sorted(pls, key=lambda p: -ring_area(p[0]))
    total = sum(ring_area(p[0]) for p in parts) or 1
    outline = []
    for p in parts[:8]:
        if ring_area(p[0]) < total * 0.002 and outline:
            break
        r = rnd(dp(p[0], 0.04), 2)
        if len(r) >= 4: outline.append(r)
    return {'id': aid, 'country': a3, 'name': {'en': names[0], 'da': names[1], 'de': names[2]},
            'bbox': bbox, 'outline': outline,
            'cut': {'type': 'MultiPolygon', 'coordinates': cut}}

def main():
    feats = json.load(open(SRC))['features']
    by = collections.defaultdict(list)
    for f in feats:
        by[f['properties']['adm0_a3']].append(f)
    areas = []
    seen = set()
    for a3, cn in COUNTRIES.items():
        src = list(by[NE_A3.get(a3, a3)])
        for x in EXTRA_A3.get(a3, []): src += by[x]
        if a3 == 'FRA': src = [f for f in src if f['properties'].get('region') not in FRA_OVERSEAS]
        if a3 == 'NOR': src = [f for f in src if f['properties']['name'] not in NOR_SKIP]
        def fpolys(fs):
            return [p for f in fs for p in polys(f['geometry']) if keep_poly(a3, p)]
        mode = SPLIT.get(a3)
        if not mode:
            areas.append(make_area(a3, a3, cn, fpolys(src)))
        elif mode == 'adm1':
            for f in src:
                p = f['properties']; en = p.get('name_en') or p['name']; de = p.get('name_de') or en
                pl = fpolys([f])
                if not pl: continue
                da = p['name'] if a3 in ('DEU','POL','NLD','NOR','SWE') else en
                if a3 == 'USA': en = p['name']
                aid = a3 + '-' + slug(en)
                if aid in seen:
                    kind = p.get('type_en') or p.get('postal') or 'x'
                    aid += '-' + slug(kind); en = en + ' (' + kind.lower() + ')'
                    de = de + ' (' + kind.lower() + ')'; da = da + ' (' + kind.lower() + ')'
                seen.add(aid)
                areas.append(make_area(aid, a3, (en, da, de), pl))
        else:
            for key, (en, da, de, regs) in GROUPS[a3].items():
                fs = [f for f in src if f['properties'].get('region') in regs]
                if not fs: print('WARN empty group', a3, key, file=sys.stderr); continue
                areas.append(make_area(a3 + '-' + slug(en), a3, (en, da, de), fpolys(fs)))
            used = {r for v in GROUPS[a3].values() for r in v[3]}
            left = [f['properties']['name'] for f in src if f['properties'].get('region') not in used]
            if left: print('WARN ungrouped', a3, left, file=sys.stderr)
    os.makedirs(OUT + '/regions', exist_ok=True)
    ids = [a['id'] for a in areas]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for a in areas:
        with open(f"{OUT}/regions/{a['id']}.geojson", 'w') as fh:
            json.dump(a.pop('cut'), fh, separators=(',', ':'))
    with open(OUT + '/areas.json', 'w') as fh:
        countries = [{'id': k, 'name': {'en': v[0], 'da': v[1], 'de': v[2]}} for k, v in COUNTRIES.items()]
        json.dump({'boundarySource': 'Natural Earth 1:10m admin-1 (public domain)', 'countries': countries, 'areas': areas}, fh, ensure_ascii=False, separators=(',', ':'))
    print(len(areas), 'areas')

main()

