"""Slide text and speaker notes (about 7.5 minutes spoken). Writes deck_text.json and speaker_script.md."""
import json

T = {}
T["aug_sentence"] = "without flips/rotations 97.73% vs. 97.56% with them: no gain"
T["m3_side"] = ("Frozen ImageNet features alone reach only 90.9% on validation, worse than the small CNN trained from scratch. "
                "The gain comes from letting every layer adapt to top-down imagery: after one fine-tuning epoch the model is already at 96.2%.")
T["perclass_points"] = [
    [{"text": "M1 → M2: ", "options": {"bold": True}}, {"text": "largest jumps on Highway (+23 pts), PermanentCrop (+26) and River (+17): classes defined by shape and layout, not colour"}],
    [{"text": "M2 → M3: ", "options": {"bold": True}}, {"text": "gains on the hardest classes: PermanentCrop 95.4 → 97.4, HerbaceousVeg. 96.5 → 97.9, Pasture 97.0 → 97.8"}],
    [{"text": "Hardest for every method: ", "options": {"bold": True}}, {"text": "PermanentCrop, the vegetation classes and AnnualCrop"}],
]
T["ranking"] = [
    ["M3 ResNet-18 · acc 98.62% · F1 98.58%", "ImageNet features (edges, textures) adapted to satellite views by fine-tuning. Best on 6 of 10 classes."],
    ["M2 Small CNN · acc 98.00% · F1 97.93%", "Learns texture and layout from EuroSAT alone; only 0.65 pts behind with 1/10 of the parameters."],
    ["M1 HOG+LBP+colour SVM · acc 85.53% · F1 84.90%", "Fixed statistics lose spatial arrangement (orchard rows, road vs. river shape); 77% of training images are support vectors."],
]
T["cost_note"] = ("M2 reaches 99% of M3's F1 with 1/10 of the parameters and 4× faster prediction. "
                  "M1 is cheapest to train but slowest to predict: the RBF SVM compares each image with 14,505 support vectors. "
                  "Timings are from one run each, not a controlled benchmark.")
T["patterns"] = [
    ["Crop vs. crop vs. vegetation · 8 of 15", "#1–3, 6–8, 11, 12. Orchard rows are finer than 10 m pixels; field mosaics look alike."],
    ["Featureless green patches · 6 of 15", "#4, 5, 10, 13–15. Pasture / HerbaceousVeg. / Forest: uniform green; the label is a land use, not a look."],
    ["Mixed scenes · 1 of 15", "#9 houses beside large flat roofs. Among confident errors: a wide river called a lake."],
    ["Confidence warns, but not always", "Mean confidence 0.77 on errors vs. 0.99 on correct; yet some errors are ≥ 0.99 sure."],
]
T["didnt_work"] = [
    "Flip + 90° rotation augmentation for M2: expected to help, because aerial images have no 'up'",
    "Validation result: without augmentation 97.73%, with it 97.56%: no gain (a difference of 7 images)",
    "It did keep training loss higher (0.049 vs. 0.014), i.e. less memorising, but that did not become better validation scores",
    "Also: the frozen ResNet-18 reached only 90.9%; ImageNet features do not work as-is on top-down images",
    "Lesson: test 'obviously good' choices instead of assuming them",
]
T["not_hold"] = [
    "One seed, one split: M3 beats M2 by 0.62 pts = 25 test images. Another seed could shrink or flip that gap",
    "Same-source test data: all patches come from one Sentinel-2 product over Europe. Other continents, seasons or sensors could hurt the from-scratch M2 more than M3",
    "Many labels: with only a few hundred training images I expect M3's lead to grow a lot",
    "RGB only: with all 13 spectral bands, hand-crafted spectral features (M1) could close part of the gap",
]
T["future"] = [
    ["Repeated runs and robustness", "5 seeds per method, plus noise, blur and haze tests, to check whether the 0.6-point M3 lead is real."],
    ["All 13 Sentinel-2 bands", "Near-infrared separates vegetation types far better than RGB; adapt the first conv layer to 13 channels."],
    ["Learning with fewer labels", "Train on 1%, 10% and 100% of the labels to measure when pre-training matters most."],
    ["Cross-dataset test", "Apply the models to another land-use dataset with overlapping classes to measure the domain gap."],
]
T["disclosure"] = [
    ["EuroSAT dataset and paper (Helber et al., 2019)", "Data, class definitions", "Data as-is; my own stratified 70/15/15 split"],
    ["scikit-image (HOG, LBP), scikit-learn (SVM, metrics)", "Method 1; metrics for all methods", "Feature combination and parameters; C tuned on validation"],
    ["PyTorch, torchvision ResNet-18 ImageNet weights, PyTorch transfer-learning tutorial", "Methods 2 and 3", "CNN design, 128-px input, two learning rates, frozen vs. fine-tune comparison, schedules"],
    ["Claude (Anthropic), Claude Opus 5.5, via Claude Code", "Drafted the notebooks, train_utils.py, figures and this deck", "Methods and settings chosen and reviewed by me; AI-drafted code is marked with comments"],
]
T["ai_mistake"] = ("the AI-generated notebooks used the default 'python3' Jupyter kernel, which pointed to a different Python without PyTorch, "
                   "so the first run of Method 2 stopped with ModuleNotFoundError. I saw it in the run log and re-ran with the project's own kernel. "
                   "In review I also found that the drafted training loop logged the next epoch's learning rate; fixed before training.")
T["takeaways"] = [
    ["98.6%", "M3, fine-tuned ResNet-18, is best; the small CNN (M2) is close at 98.0%"],
    ["+13 pts", "Learned features beat hand-crafted ones (M1: 85.5%), most on layout-defined classes"],
    ["90.9%", "Frozen ImageNet features are not enough; fine-tuning makes transfer work"],
    ["56 errors", "What is left: crop vs. crop and featureless green patches, limits of 10 m RGB"],
]

T["notes"] = {
"title": "Hi, I'm Qiwen Xue. My project is land-use classification of satellite images. I compare three different ways to solve it: hand-crafted features with an SVM, a small CNN trained from scratch, and a ResNet-18 pre-trained on ImageNet and fine-tuned. Everything I show is in my GitHub repository, with the executed notebooks.",
"problem": "The task: each input is a 64 by 64 pixel RGB patch from the Sentinel-2 satellite. One pixel is 10 metres, so a patch covers about 640 by 640 metres of ground. The model has to say which one of ten land-use classes the patch shows, for example forest, highway, residential or pasture. I chose this because satellites photograph the whole planet every few days, and almost none of it is looked at by a person. Land-cover maps are used for crop monitoring, city planning, deforestation tracking and disaster response. It's also an interesting vision problem: there is no up or down, objects are tiny, and colour and texture carry most of the information. That makes it a good test of whether ImageNet features transfer.",
"dataset": "The dataset is EuroSAT RGB from Helber et al., 2019. 27,000 images, 10 classes, MIT licence. It's close to balanced: the classes have between 2,000 and 3,000 images, a ratio of 1.5 to 1. Each image has one class label, which comes from the folder name. I checked that every image is labelled, that the folder and file name agree, and that there are no duplicates. EuroSAT has no official split, so I made a stratified 70/15/15 split with seed 42 and saved it. All three methods use exactly the same train, validation and test images.",
"metrics": "I use four metrics. Accuracy is the share of correct predictions, and it's what EuroSAT papers report. Then three macro-averaged metrics, where each class counts equally. Precision answers: when the model says Industrial, how often is it right? Recall answers: of all the real rivers, how many did it find? F1 is the harmonic mean of the two, and it's my main metric. I use it to pick hyper-parameters and the best epoch, always on the validation split. I use macro averages because the classes are not perfectly balanced, and because the interesting mistakes are between similar classes.",
"overview": "Here are the three methods. They are genuinely different. M1 is the traditional baseline: nothing is learned from pixels, I describe each image with fixed features and an SVM classifies them. M2 is a small CNN that learns its own features from EuroSAT only, starting from random weights. M3 borrows knowledge from ImageNet: a pre-trained ResNet-18 with a new 10-class head, fine-tuned end to end.",
"m1": "Method 1 combines three feature types. HOG for edge directions, LBP for fine texture, and colour histograms. That gives 1,828 numbers per image. They are standardised and classified by an RBF SVM, with C chosen on validation; C equals 3 was best. The table shows something interesting: the 54 colour numbers alone beat the 1,764 HOG numbers. The confusion matrix shows the weak spots: permanent crop versus herbaceous vegetation and annual crop, and river versus highway.",
"m2": "Method 2 is a small VGG-style CNN. Four blocks, each with two 3 by 3 convolutions, batch norm, ReLU and max pooling. The channels go from 32 to 256 while the image shrinks from 64 to 4 pixels. Then global average pooling, dropout and one linear layer. That's 1.2 million parameters. I trained it for 30 epochs with AdamW, learning rate 10 to the minus 3 and cosine decay, and kept the epoch with the best validation F1, epoch 25. The curves on the right show the training loss falling steadily while validation F1 levels off around 97.5 percent.",
"m3": "Method 3 is ResNet-18 with ImageNet weights. I replaced the last layer with a 10-class layer. One decision: ResNet shrinks its input 32 times, so a 64-pixel image would end as a 2 by 2 feature map. So I upsample to 128 pixels. 224 is standard, but 128 is about three times cheaper. I use a small learning rate, 10 to the minus 4, for the pre-trained layers, so I don't destroy useful features, and a ten times larger one for the new head. I first tried the cheapest option, freezing the backbone and training only the head. It reached only 90.9 percent, worse than the small CNN. Full fine-tuning reached 98.9 percent on validation.",
"results": "Here are the test results on 4,050 images. M3, the fine-tuned ResNet, is best: 98.62 percent accuracy and 98.58 macro F1. The small CNN is close behind at 98.00 accuracy. The hand-crafted SVM is far behind at 85.5. All four metrics give the same ranking, and precision and recall are balanced for every method. So no method wins by over-predicting one class.",
"perclass": "This chart shows where the difference comes from. Going from M1 to M2, the biggest jumps are on highway, permanent crop and river, plus 17 to 26 points. These classes are defined by shape and layout, which histograms throw away. Going from M2 to M3, the gains are on the hardest classes: permanent crop, herbaceous vegetation and pasture. Easy classes like forest and sea are already near 99 percent for both CNNs.",
"ranking": "So the ranking is M3, then M2, then M1. M3 wins because it starts from generic edge and texture detectors learned from 1.28 million photos, and fine-tuning adapts them. M2 is close: for a task this size, 18,900 labelled images are enough to learn good features from scratch, with one tenth of the parameters. M1 loses because its features are fixed statistics. It knows how much green there is, but not that the green is arranged in rows. On cost, M2 is the efficient choice. It's four times faster at prediction than M3 and needs one tenth of the parameters, for about 99 percent of the F1.",
"errors": "For the reflection I looked at the best model's mistakes myself. It gets 56 of 4,050 test images wrong. Here are 15 random ones. Eight are crop or vegetation confusions. Permanent crop, which means orchards and vineyards, is confused with annual crop and herbaceous vegetation. The tree rows that define an orchard are smaller than a 10-metre pixel, so a field mosaic looks the same either way. Six are featureless green patches: pasture, herbaceous vegetation and forest that are just uniform green. Pasture is a land use, grazing, not something you can really see from above. One is a mixed scene, houses next to large flat roofs. The model is less confident on errors, 0.77 on average versus 0.99, but some mistakes are 99 percent sure. For example, a very wide river called a lake.",
"reflect": "One thing that did not work: augmentation for the small CNN. I expected random flips and rotations to help, because aerial images have no up. But without augmentation the validation accuracy was 97.73, and with it 97.56. So no gain, just 7 images of difference. It did keep the training loss higher, so the network memorised less, but that didn't turn into better scores. I learned to test choices that look obviously good instead of assuming them. When might my conclusion not hold? First, I used one seed and one split. M3 beats M2 by only 25 test images, so another seed could change that. Second, all images come from the same European Sentinel-2 data. On other continents or seasons, I'd expect the from-scratch CNN to suffer more. And with far fewer labels, pre-training should matter much more.",
"future": "For future work: first, repeat each method with five seeds and add robustness tests, to check whether M3's lead is real. Second, use all 13 Sentinel-2 bands. Near-infrared separates vegetation types much better than RGB, and that's exactly where my errors are. Third, train with 1, 10 and 100 percent of the labels, to see when pre-training matters most. And fourth, test on another land-use dataset to measure the domain gap.",
"disclosure": "Disclosure. I used the EuroSAT data and paper, scikit-image and scikit-learn for Method 1, and PyTorch with torchvision's pre-trained ResNet-18 and the PyTorch transfer-learning tutorial for Methods 2 and 3. I used Claude, Anthropic's Claude Opus 5.5, through Claude Code to draft the code and this deck. I chose and reviewed the methods and settings, and AI-drafted code is marked with comments. One AI mistake: the generated notebooks used the default Jupyter kernel, which pointed to a Python without PyTorch. So the first run failed. I saw it in the log and re-ran with the project kernel.",
"closing": "To sum up. Fine-tuned ResNet-18 is best at 98.6 percent, with the small CNN close behind. Learned features beat hand-crafted ones by 12 to 13 points. Frozen ImageNet features are not enough, so fine-tuning is what makes transfer work. The remaining errors are crop-versus-crop and featureless green patches, which are limits of 10-metre RGB data. Thank you. All code and results are on GitHub.",
}
order = ["title", "problem", "dataset", "metrics", "overview", "m1", "m2", "m3", "results", "perclass", "ranking", "errors", "reflect", "future", "disclosure", "closing"]
titles = ["Title", "The problem", "Dataset", "Metrics", "Three methods", "Method 1", "Method 2", "Method 3", "Results", "Per-class F1", "Ranking and cost",
          "Reflection a: errors", "Reflection b and c", "Future work", "Source and AI Disclosure", "Takeaways"]
words = sum(len(T["notes"][k].split()) for k in order)
with open("deck_text.json", "w") as f:
    json.dump(T, f, ensure_ascii=False, indent=1)
with open("speaker_script.md", "w") as f:
    f.write(f"# Speaker script — EuroSAT land-use classification\n\nAbout {words} words, roughly {words / 140:.1f} minutes at a calm 140 words per minute "
            "(the video must be at least 7 minutes). The same text is in each slide's speaker notes.\n\n")
    for i, (k, t) in enumerate(zip(order, titles), 1):
        f.write(f"## Slide {i} · {t}\n\n{T['notes'][k]}\n\n")
print("words:", words, "minutes @140wpm:", round(words / 140, 1))
