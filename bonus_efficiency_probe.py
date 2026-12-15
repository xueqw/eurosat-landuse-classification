"""Measures one method's inference cost in a fresh process (used by 07_bonus_robustness_efficiency.ipynb).

Usage: python bonus_efficiency_probe.py method1|method2|method3
Prints one JSON line: model size on disk, CPU inference time per image on the 4,050 test images, and the
process's peak resident memory before and after inference. Running each method in its own process means the
peak-memory numbers do not mix the three models.

Source and AI disclosure: drafted with Claude (Anthropic, Claude Opus 5.5) and reviewed by Qiwen Xue.
"""
import json
import os
import resource
import sys
import time

import numpy as np


def peak_mb():
    # ru_maxrss is in bytes on macOS and in kilobytes on Linux
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / 2**20 if sys.platform == "darwin" else r / 2**10


method = sys.argv[1]
x = np.load("checkpoints/test_uint8.npy")          # (4050, 64, 64, 3), written by the notebook
out = {"method": method, "n_images": len(x)}

if method == "method1":
    import joblib
    from bonus_utils import extract_features_array
    path = "checkpoints/method1_svm.joblib"
    model = joblib.load(path)
    base = peak_mb()
    t0 = time.perf_counter()
    feats = np.stack([extract_features_array(im) for im in x])   # feature extraction is part of inference
    model.predict(feats)
    dt = time.perf_counter() - t0
else:
    import torch
    torch.set_num_threads(os.cpu_count())
    sys.path.insert(0, ".")
    from bonus_utils import SmallCNN, make_resnet
    path = "checkpoints/method2_small_cnn.pth" if method == "method2" else "checkpoints/method3_resnet18.pth"
    model = SmallCNN() if method == "method2" else make_resnet(pretrained=False)
    model.load_state_dict(torch.load(path, map_location="cpu"))
    model.eval()
    size = 128 if method == "method3" else None
    base = peak_mb()
    xt = torch.from_numpy(x).permute(0, 3, 1, 2).float() / 255.0
    t0 = time.perf_counter()
    with torch.no_grad():
        for i in range(0, len(xt), 256):
            xb = xt[i:i + 256]
            if size:
                xb = torch.nn.functional.interpolate(xb, size=(size, size), mode="bilinear", align_corners=False)
            model(xb)                                   # normalisation cost is negligible and omitted here
    dt = time.perf_counter() - t0

out.update({"model_file_mb": round(os.path.getsize(path) / 2**20, 2),
            "cpu_ms_per_image": round(1000 * dt / len(x), 3),
            "peak_memory_mb_after_loading": round(base, 1),
            "peak_memory_mb_during_inference": round(peak_mb(), 1)})
print(json.dumps(out))
