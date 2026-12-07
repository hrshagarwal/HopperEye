"""Run the bin-sorter ONNX model (same weights as /collector) on public/samples/mixed_bin_collage.jpg.
Verifies offline Python inference matches the browser score (67/100).
"""
import json, pathlib
import numpy as np
import onnxruntime as ort
from PIL import Image

PUBLIC = pathlib.Path(__file__).resolve().parent.parent / 'public'

with open(PUBLIC / 'models' / 'bin_labels.json', encoding='utf-8') as f:
    lab = json.load(f)

session = ort.InferenceSession(str(PUBLIC / 'models' / 'waste_mobilenetv2.onnx'))
im = Image.open(PUBLIC / 'samples' / 'mixed_bin_collage.jpg').convert('RGB')
W, H = im.size
tiles = []
for r in range(3):
    for c in range(3):
        crop = im.crop((c * W / 3, r * H / 3, (c + 1) * W / 3, (r + 1) * H / 3)).resize((224, 224), Image.BILINEAR)
        x = (np.asarray(crop, np.float32) / 255.0).transpose(2, 0, 1)[None]
        logits = session.run(None, {session.get_inputs()[0].name: x})[0][0]
        probs = np.exp(logits - logits.max())
        probs /= probs.sum()
        k = int(probs.argmax())
        cls = lab['classes'][k]
        tiles.append({'row': r, 'col': c, 'cls': cls, 'bin': lab['bins'][cls], 'conf': float(probs[k])})

kept = [t for t in tiles if t['conf'] >= 0.35]
wrong = [t for t in kept if t['bin'] != 'green']
score = round(100 * (1 - sum(t['conf'] for t in wrong) / sum(t['conf'] for t in kept)))
for t in tiles:
    print(t)
print(f'Declared: green | Kept: {len(kept)}/9 | Score: {score}/100')
