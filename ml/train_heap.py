"""Fine-tune YOLOv8n as a heap-level dump-spot detector on Roboflow garbage_detection (CC BY 4.0).
Usage:
    python download_datasets.py   # requires ROBOFLOW_API_KEY env var
    python train_heap.py --epochs 60 --batch 16 --workers 0
"""
import argparse, os
from pathlib import Path
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', type=Path, default=HERE / 'data' / 'heap_a')
    ap.add_argument('--epochs', type=int, default=60)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--workers', type=int, default=0)
    ap.add_argument('--device', default='0')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()

    os.chdir(HERE)
    yaml = HERE / 'heap_a_abs.yaml'
    yaml.write_text(
        f"path: {args.data_dir.resolve().as_posix()}\n"
        "train: train/images\nval: valid/images\ntest: test/images\n"
        "nc: 1\nnames: ['garbage']\n",
        encoding='utf-8',
    )

    if args.resume:
        YOLO(str(HERE / 'runs' / 'heap_v1' / 'weights' / 'last.pt')).train(resume=True, workers=args.workers)
    else:
        model = YOLO('yolov8n.pt')
        model.train(
            data=str(yaml), imgsz=640, epochs=args.epochs, patience=15, batch=args.batch,
            workers=args.workers, device=args.device, project=str(HERE / 'runs'), name='heap_v1',
            exist_ok=True, seed=0, plots=True, cos_lr=True, close_mosaic=10,
        )

    best = YOLO(str(HERE / 'runs' / 'heap_v1' / 'weights' / 'best.pt'))
    m = best.val(
        data=str(yaml), split='test', imgsz=640, batch=args.batch,
        device=args.device, workers=args.workers, project=str(HERE / 'runs'),
        name='heap_v1_test', exist_ok=True,
    )
    print(f'TEST mAP50={m.box.map50:.3f} mAP50-95={m.box.map:.3f} P={m.box.mp:.3f} R={m.box.mr:.3f}')


if __name__ == '__main__':
    main()
