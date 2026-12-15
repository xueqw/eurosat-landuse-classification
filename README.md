# Land-Use Classification of Satellite Images (EuroSAT)

CPS 4841 Computer Vision — course project · Qiwen Xue · Fall 2026

## Problem

Classify 64 × 64 RGB Sentinel-2 satellite patches into one of 10 land-use / land-cover classes
(AnnualCrop, Forest, HerbaceousVegetation, Highway, Industrial, Pasture, PermanentCrop, Residential,
River, SeaLake). Three genuinely different methods are compared on the same fixed test split with
accuracy and macro-averaged precision, recall and F1-score.

## Dataset

- **EuroSAT (RGB)** — Helber et al., IEEE JSTARS 2019. 27,000 images, 10 classes, MIT license.
- Download: <https://zenodo.org/records/7711810> (`EuroSAT_RGB.zip`, ~90 MB). Project page: <https://github.com/phelber/EuroSAT>
- The data is **not** stored in this repository. `python download_data.py` downloads it into `data/`.
- Split: stratified 70 / 15 / 15 (train 18,900 / val 4,050 / test 4,050), seed 42, saved in [`splits.csv`](splits.csv).

## Repository layout

| Path | What it is |
|---|---|
| `01_dataset_check.ipynb` | Downloads the data, class counts and plots, sample images, annotation checks, builds the split |
| `02_method1_hog_color_svm.ipynb` | **Method 1** — HOG + LBP + colour features with an RBF SVM (traditional baseline) |
| `03_method2_small_cnn.ipynb` | **Method 2** — small VGG-style CNN trained from scratch (+ augmentation check) |
| `04_method3_resnet18.ipynb` | **Method 3** — ImageNet-pre-trained ResNet-18, fully fine-tuned (+ frozen-backbone comparison) |
| `05_comparison_and_error_analysis.ipynb` | Comparison table and plots, per-class F1, cost, error analysis of the best method |
| `06_bonus_ablation_method1.ipynb` | Bonus: Method 1 ablation (remove HOG, LBP or colour one at a time) |
| `07_bonus_robustness_efficiency.ipynb` | Bonus: robustness to 4 image corruptions; size, CPU time and memory of all methods |
| `bonus_utils.py`, `bonus_efficiency_probe.py` | Helpers for the bonus notebooks (model definitions, per-method efficiency probe) |
| `common.py` | Shared helpers: download, fixed split, metric function |
| `train_utils.py` | PyTorch helpers for Methods 2 and 3: in-memory data, augmentation, training loop, prediction |
| `download_data.py` | One-line data download |
| `results/` | Saved outputs of every method (metrics JSON/CSV, classification reports, confusion matrices) |
| `figures/` | Dataset figures used in the reports |
| `reports/` | Scripts that build the reports and the presentation (the PDFs/PPTX themselves are submitted on Canvas) |

## How to run

Locally (Python 3.10+):

```bash
pip install numpy pandas pillow matplotlib scikit-learn scikit-image jupyter torch torchvision
python download_data.py
jupyter nbconvert --to notebook --execute --inplace 02_method1_hog_color_svm.ipynb
jupyter nbconvert --to notebook --execute --inplace 03_method2_small_cnn.ipynb
jupyter nbconvert --to notebook --execute --inplace 04_method3_resnet18.ipynb
jupyter nbconvert --to notebook --execute --inplace 05_comparison_and_error_analysis.ipynb
```

Methods 2 and 3 use a GPU when one is available (Apple MPS or CUDA, e.g. Colab). On an Apple M5 laptop they
took about 10 and 14 minutes of training. Notebook 05 only reads the saved results.

In Google Colab: open a notebook, run `!git clone https://github.com/xueqw/eurosat-landuse-classification.git` and `%cd eurosat-landuse-classification`, then *Run all*.
Every notebook downloads the data itself if `data/` is missing. All notebooks are committed **with their
executed outputs**.

## Results (test split, 4,050 images)

| Method | Accuracy | Macro Precision | Macro Recall | Macro F1 |
|---|---|---|---|---|
| Method 1: HOG + LBP + colour features, RBF SVM (C = 3) | 85.53 % | 85.10 % | 84.84 % | 84.90 % |
| Method 2: small CNN from scratch (1.2 M parameters) | 98.00 % | 97.98 % | 97.89 % | 97.93 % |
| **Method 3: ResNet-18, ImageNet pre-trained, fully fine-tuned (128 px input)** | **98.62 %** | **98.64 %** | **98.53 %** | **98.58 %** |

Ranking by macro F1: Method 3 > Method 2 > Method 1. Single run, seed 42. Per-class results, confusion matrices,
training curves and the error analysis are in [`results/`](results/); the comparison is in
[`05_comparison_and_error_analysis.ipynb`](05_comparison_and_error_analysis.ipynb).

Changes from the midterm plan: Method 3 uses 128 × 128 input instead of 224 × 224 (about 3× less computation),
and Methods 2 and 3 were trained on a laptop GPU (Apple MPS) instead of Colab.

## Source and AI Disclosure

| Source / tool | Used for | What I changed or added |
|---|---|---|
| EuroSAT dataset and paper (Helber et al. 2019) | Data, class definitions | Data used as-is; added my own stratified split |
| HOG — Dalal & Triggs, CVPR 2005; LBP — Ojala et al., TPAMI 2002 (via scikit-image) | Method 1 features | Chose the feature combination and parameters |
| scikit-learn `SVC`, `StandardScaler`, metrics | Method 1 classifier and evaluation | Chose RBF kernel; tuned `C` on the validation split |
| PyTorch, torchvision ResNet-18 (He et al., CVPR 2016) with `IMAGENET1K_V1` weights | Methods 2 and 3 | CNN architecture, 128 px input, separate learning rates for backbone and head, schedules, frozen vs. fine-tune comparison |
| PyTorch transfer-learning tutorial (<https://pytorch.org/tutorials/beginner/transfer_learning_tutorial.html>) | Starting point for Method 3 | 10-class head, input resizing, my own training setup |
| Claude (Anthropic), model Claude Opus 5.5, via Claude Code | Suggested the dataset; drafted `common.py`, `train_utils.py`, the notebooks, the report text and the presentation | Reviewed the code and results; decisions and final edits are mine |

Places that use AI-drafted code are marked with comments in the code. Details, including a case where
the AI's output was wrong and how it was fixed, are in the midterm report.
