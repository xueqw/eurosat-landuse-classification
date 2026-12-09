"""Collects every number the slides show from the project's saved results into deck_data.json."""
import json, sys, os
import pandas as pd

P = sys.argv[1]
r = lambda f: os.path.join(P, "results", f)
M = {k: json.load(open(r(f"{k}_test_metrics.json"))) for k in ["method1", "method2", "method3"]}
pc = pd.read_csv(r("comparison_per_class_f1.csv"), index_col=0)
pairs = pd.read_csv(r("best_method_confusion_pairs.csv"), index_col=0)
h2 = pd.read_csv(r("method2_training_history.csv"))
h3 = pd.read_csv(r("method3_training_history.csv"))
aug = pd.read_csv(r("method2_augmentation_check_val.csv"))
probe = pd.read_csv(r("method3_frozen_vs_finetune_val.csv"))
fg = pd.read_csv(r("method1_feature_groups_val.csv"))
out = {
    "M": M,
    "per_class": {"classes": list(pc.index), "series": {c: [round(v * 100, 1) for v in pc[c]] for c in pc.columns}},
    "pairs": pairs["count"].head(8).to_dict(),
    "n_wrong_best": int(pairs["count"].sum()),
    "aug": aug.to_dict("records"),
    "probe": probe.to_dict("records"),
    "fg": fg.to_dict("records"),
    "h2": {"best_epoch": int(h2.loc[h2.val_macro_f1.idxmax(), "epoch"]), "epochs": len(h2)},
    "h3": {"best_epoch": int(h3.loc[h3.val_macro_f1.idxmax(), "epoch"]), "epochs": len(h3)},
}
json.dump(out, open("deck_data.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))

# pixel sizes of every figure the slides use (for aspect-correct placement)
from PIL import Image
figs = ["figures/title_mosaic.png", "figures/sample_grid.png", "figures/class_distribution.png", "results/method1_confusion_matrix.png",
        "results/method2_training_curves.png", "results/method3_training_curves.png", "results/best_method_error_sample.png"]
out["sizes"] = {f: list(Image.open(os.path.join(P, f)).size) for f in figs}
json.dump(out, open("deck_data.json", "w"), indent=1, default=float)

# the 15 random misclassified test images of the best method, for the native grid on the error slide
es = pd.read_csv(r("best_method_error_sample.csv"), index_col=0)
out["err_sample"] = [{"path": p, "true_name": t, "pred_name": q, "confidence": float(c)}
                     for p, t, q, c in es[["path", "true_name", "pred_name", "confidence"]].itertuples(index=False)]
json.dump(out, open("deck_data.json", "w"), indent=1, default=float)
