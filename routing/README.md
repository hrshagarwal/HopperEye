# Route Engine (`routing/`)

OpenStreetMap graph processing for HopperEye's Ward Command dashboard:
1. Pulls the drivable/walkable street network inside a 650 m radius around a centre coordinate using OSMnx.
2. Computes greedy odd-node shortest-path pairing (Chinese postman) to quantify repeat driving (deadhead) and route efficiency.
3. Splits streets into `K = 5` balanced beats via iterative weighted Dijkstra (network Voronoi) + centroid re-centring.
4. Exports `*_streets.geojson`, `*_depots.geojson`, and `*_stats.json` into `public/geo/`.

## Usage

```bash
pip install -r requirements.txt
python routemap.py --lat 26.9525358 --lon 75.7104088
python export_geo.py
```
