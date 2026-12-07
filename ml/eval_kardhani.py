"""Evaluate trained YOLOv8n heap detector on held-out field photos and export ONNX for the browser."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent


def gt_box(label_path: Path, W: int, H: int):
    _, x, y, w, h = map(float, label_path.read_text(encoding='utf-8').split())
    return (x - w / 2) * W, (y - h / 2) * H, (x + w / 2) * W, (y + h / 2) * H


def coverage(gt, boxes):
    x0, y0, x1, y1 = map(int, gt)
    mask = np.zeros((int(y1) + 2, int(x1) + 2), bool)
    for b in boxes:
        bx0, by0, bx1, by1 = map(int, b)
        mask[max(by0, y0):min(by1, y1), max(bx0, x0):min(bx1, x1)] = True
    return mask[y0:y1, x0:x1].mean() if (x1 > x0 and y1 > y0) else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default='heap_v1')
    ap.add_argument('--test-dir', type=Path, default=HERE / 'kardhani_test')
    ap.add_argument('--device', default='0')
    args = ap.parse_args()

    run_dir = HERE / 'runs' / args.run
    yaml = HERE / 'kardhani_abs.yaml'
    yaml.write_text(
        f"path: {args.test_dir.resolve().as_posix()}\ntrain: images\nval: images\nnc: 1\nnames: ['garbage']\n",
        encoding='utf-8',
    )

    model = YOLO(str(run_dir / 'weights' / 'best.pt'))
    m = model.val(data=str(yaml), split='val', imgsz=640, batch=4, device=args.device, workers=0, plots=False)

    rows = []
    for p in sorted((args.test_dir / 'images').glob('*.jpg')):
        res = model.predict(str(p), imgsz=640, conf=0.25, device=args.device, verbose=False)[0]
        boxes = res.boxes.xyxy.cpu().numpy().tolist()
        confs = res.boxes.conf.cpu().numpy().tolist()
        im = Image.open(p).convert('RGB')
        gt = gt_box(args.test_dir / 'labels' / f'{p.stem}.txt', *im.size)
        cov = coverage(gt, boxes)
        rows.append({
            'image': p.name,
            'n_boxes': len(boxes),
            'max_conf': float(max(confs)) if confs else 0.0,
            'gt_coverage': round(float(cov), 3),
            'hit': bool(boxes) and bool(cov >= 0.3),
        })

    summary = {
        'run': args.run,
        'kardhani_images': len(rows),
        'image_hits': int(sum(r['hit'] for r in rows)),
        'mean_coverage': round(float(np.mean([r['gt_coverage'] for r in rows])), 3),
        'mAP50': round(float(m.box.map50), 3),
        'mAP50_95': round(float(m.box.map), 3),
        'precision': round(float(m.box.mp), 3),
        'recall': round(float(m.box.mr), 3),
        'per_image': rows,
    }
    (run_dir / 'kardhani_eval.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    onnx_path = model.export(format='onnx', imgsz=640, opset=12, simplify=False, dynamic=False)
    print('Exported ONNX:', onnx_path)


if __name__ == '__main__':
    main()
