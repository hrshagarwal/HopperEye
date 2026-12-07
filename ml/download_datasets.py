"""Download open Roboflow Universe garbage datasets (CC BY 4.0) into ml/data/<name>/.
Requires ROBOFLOW_API_KEY environment variable.
"""
import io, json, os, pathlib, urllib.request, zipfile

KEY = os.environ.get('ROBOFLOW_API_KEY')
if not KEY:
    raise SystemExit('Set ROBOFLOW_API_KEY before running download_datasets.py')

SETS = {
    'heap_a': 'garbage-detection-czeg5/garbage_detection-wvzwv/18',
    'heap_b': 'myspace-vwrde/garbage-dumping-detection/5',
    'items_pile': 'fyp-5bjbu/waste-detection-in-a-pile/24',
}

base = pathlib.Path(__file__).resolve().parent / 'data'
for name, ref in SETS.items():
    out = base / name
    if out.exists():
        print(name, 'exists')
        continue
    info = json.load(urllib.request.urlopen(f'https://api.roboflow.com/{ref}/yolov8?api_key={KEY}', timeout=120))
    blob = urllib.request.urlopen(info['export']['link'], timeout=900).read()
    zipfile.ZipFile(io.BytesIO(blob)).extractall(out)
    counts = {s: len(list((out / s / 'images').glob('*'))) for s in ('train', 'valid', 'test') if (out / s / 'images').exists()}
    print(name, ref, counts, f'{len(blob) / 1e6:.0f} MB')
