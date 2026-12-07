# ML Pipeline (`ml/`)

Training, evaluation, and ONNX benchmarking scripts for HopperEye's two browser-side vision models:

1. **Bin-sorter (`public/models/waste_mobilenetv2.onnx`, 8.5 MB):**
   - MobileNetV2 transfer learning (frozen ImageNet backbone + Dropout 0.2 + 1280→12 linear head) trained on 10,168 balanced images (7,117 train / 1,525 val / 1,526 test).
   - **94.0%** 12-class accuracy (macro F1 0.939) and **98.9%** wet/dry/hazardous bin accuracy on 1,526 unseen test photos.
   - `gridscan_benchmark.py` verifies the 3×3 grid scan offline (`67/100` on `public/samples/mixed_bin_collage.jpg`), matching `/collector` in the browser.

2. **Dump-spot detector (`public/models/heap_detector.onnx`, 12.2 MB):**
   - YOLOv8n (`3.0M` params, `640×640`) fine-tuned 60 epochs on Roboflow `garbage_detection v18` (CC BY 4.0: 3,669 train / 260 val / 258 test).
   - **0.824 mAP50** (`P = 0.874`, `R = 0.738`) on the 258 held-out test photos; **10 of 11** unseen Kardhani street heaps found (`mAP50 = 0.831`, `R = 0.909`, `P = 0.631` — see `kardhani_eval.json`).
   - `download_datasets.py`, `train_heap.py`, and `eval_kardhani.py` reproduce training, evaluation, and ONNX export (`opset=12`).
