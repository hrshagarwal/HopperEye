"""Export OSM route-engine outputs (beats GeoJSON, depots GeoJSON, route stats JSON) into ../public/geo/.
Run from routing/:
    python export_geo.py
"""
import json, pathlib
import osmnx as ox
import geopandas as gpd
from shapely.geometry import LineString, Point
from routemap import analyse

OUT_GEO = pathlib.Path(__file__).resolve().parent.parent / 'public' / 'geo'
OUT_GEO.mkdir(parents=True, exist_ok=True)

AREAS = {
    'kardhani': ((26.9525358, 75.7104088), 'Kardhani, Ward 44, Jaipur'),
    'saidapet': ((13.0215, 80.2230), 'Saidapet, Chennai'),
}


def export_area(key: str, centre: tuple[float, float], label: str, radius: int = 650, beats: int = 5):
    G = ox.graph_from_point(centre, dist=radius + 350, network_type='all')
    S, el, lab, seeds, _, st = analyse(G, centre, radius=radius, K=beats)
    crs = ox.project_graph(G).graph['crs']
    feats = []
    for (u, v, d), k in zip(el, lab):
        geom = d.get('geometry') or LineString([
            (S.nodes[u]['x'], S.nodes[u]['y']),
            (S.nodes[v]['x'], S.nodes[v]['y']),
        ])
        feats.append({
            'geometry': geom,
            'beat': int(k),
            'length_m': round(float(d['length']), 1),
            'name': str(d.get('name', '')) if d.get('name') is not None else '',
        })
    gdf = gpd.GeoDataFrame(feats, geometry='geometry', crs=crs).to_crs(4326)
    gdf.to_file(OUT_GEO / f'{key}_streets.geojson', driver='GeoJSON')
    depots = gpd.GeoDataFrame(
        [{'beat': k, 'geometry': Point(S.nodes[s]['x'], S.nodes[s]['y'])} for k, s in enumerate(seeds)],
        geometry='geometry',
        crs=crs,
    ).to_crs(4326)
    depots.to_file(OUT_GEO / f'{key}_depots.geojson', driver='GeoJSON')
    with open(OUT_GEO / f'{key}_stats.json', 'w', encoding='utf-8') as f:
        json.dump(dict(name=label, centre=list(centre), radius_m=radius, **st), f, indent=1)
    print(f'{key}: {len(gdf)} segments, {st["L_streets"]:.1f} km, eff={st["efficiency"]*100:.1f}%')


if __name__ == '__main__':
    for k, (ctr, nm) in AREAS.items():
        export_area(k, ctr, nm)
