"""HopperEye route engine: OSM street graph -> balanced Dijkstra beats + Chinese-postman deadhead.
Run from routing/:
    python routemap.py --lat 26.9525358 --lon 75.7104088 --name kardhani
"""
import argparse, itertools, json, os
import numpy as np
import networkx as nx
import osmnx as ox
import geopandas as gpd
from shapely.geometry import Point

ox.settings.requests_timeout = 300


def analyse(G, centre_latlon, radius=650, K=5):
    """Split an undirected OSM street network around `centre_latlon` into `K` length-balanced beats
    and compute greedy Chinese-postman deadhead distance."""
    Gp = ox.project_graph(G)
    crs = Gp.graph['crs']
    centre = gpd.GeoSeries([Point(centre_latlon[1], centre_latlon[0])], crs=4326).to_crs(crs).iloc[0]
    area = centre.buffer(radius)
    U = ox.convert.to_undirected(Gp)
    keep = [n for n, d in U.nodes(data=True) if area.contains(Point(d['x'], d['y']))]
    S = U.subgraph(keep).copy()
    S = nx.Graph(S)  # collapse parallel edges
    S = S.subgraph(max(nx.connected_components(S), key=len)).copy()

    L = sum(d['length'] for *_, d in S.edges(data=True)) / 1000.0
    odd = [n for n, deg in S.degree() if deg % 2 == 1]
    sp = {n: nx.single_source_dijkstra_path_length(S, n, weight='length') for n in odd}
    pairs = sorted((sp[a][b], a, b) for a, b in itertools.combinations(odd, 2) if b in sp[a])
    used, dead = set(), 0.0
    for w, a, b in pairs:
        if a in used or b in used:
            continue
        used |= {a, b}
        dead += w
    dead /= 1000.0

    # Balanced network-Voronoi beats (Dijkstra from K seeds + iterative length balancing)
    elist = list(S.edges(data=True))
    wts = np.array([d['length'] for *_, d in elist])
    nl = list(S.nodes)
    xy = np.array([(S.nodes[n]['x'], S.nodes[n]['y']) for n in nl])
    ctr = np.array([centre.x, centre.y])
    ang = np.linspace(0, 2 * np.pi, K, endpoint=False)
    seeds = [nl[int(((xy - (ctr + radius * 0.58 * np.array([np.cos(t), np.sin(t)]))) ** 2).sum(1).argmin())] for t in ang]
    D = {}

    def dist_from(s):
        if s not in D:
            D[s] = nx.single_source_dijkstra_path_length(S, s, weight='length')
        return D[s]

    lab = np.zeros(len(elist), dtype=int)
    for _ in range(10):
        off = np.zeros(K)
        for _ in range(300):
            dm = np.array([
                [min(dist_from(s).get(u, 1e9), dist_from(s).get(v, 1e9)) + off[k] for k, s in enumerate(seeds)]
                for u, v, _ in elist
            ])
            lab = dm.argmin(1)
            load = np.array([wts[lab == k].sum() for k in range(K)])
            if load.min() > 0 and load.max() / load.mean() < 1.06:
                break
            off += 40 * (load / max(load.mean(), 1) - 1)
        new = []
        for k in range(K):
            nk = list({n for (u, v, _), lb in zip(elist, lab) if lb == k for n in (u, v)})
            if not nk:
                new.append(seeds[k])
                continue
            comp = max(nx.connected_components(S.subgraph(nk)), key=len)
            sample = list(comp)[:: max(1, len(comp) // 60)]
            new.append(min(sample, key=lambda c: sum(dist_from(c).get(m, 1e9) for m in comp)))
        if new == seeds:
            break
        seeds = new

    beat_len = [float(wts[lab == k].sum() / 1000.0) for k in range(K)]
    stats = dict(
        L_streets=L,
        n_nodes=S.number_of_nodes(),
        n_odd=len(odd),
        deadhead=dead,
        route_len=L + dead,
        efficiency=L / (L + dead),
        beat_len=beat_len,
        area_km2=area.area / 1e6,
    )
    return S, elist, lab, seeds, area, stats


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--lat', type=float, default=26.9525358)
    ap.add_argument('--lon', type=float, default=75.7104088)
    ap.add_argument('--radius', type=int, default=650)
    ap.add_argument('--beats', type=int, default=5)
    ap.add_argument('--graphml', type=str, default=None)
    args = ap.parse_args()

    if args.graphml and os.path.exists(args.graphml):
        G = ox.load_graphml(args.graphml)
    else:
        G = ox.graph_from_point((args.lat, args.lon), dist=args.radius + 350, network_type='all')
    _, _, _, _, _, st = analyse(G, (args.lat, args.lon), radius=args.radius, K=args.beats)
    print(json.dumps(st, indent=2))
