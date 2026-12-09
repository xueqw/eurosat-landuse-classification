// Builds the CPS 4841 final presentation from the project's saved results (deck_data.json) and figures.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const P = process.env.PROJ;                       // project root
const D = JSON.parse(fs.readFileSync("deck_data.json"));
const T = JSON.parse(fs.readFileSync("deck_text.json")); // analysis text + speaker notes
const img = (f) => path.join(P, f);
const pct = (v) => (v * 100).toFixed(2) + "%";

const THEME = {
  name: "EuroSAT Field",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2A22", lt1: "FFFFFF", dk2: "21432F", lt2: "EEF3EF",
    accent1: "2C6E49", accent2: "C8902E", accent3: "2A7F9E", accent4: "8C7B6B",
    accent5: "7FA88A", accent6: "B5523B", hlink: "2A7F9E", folHlink: "6D5B8A",
  },
};
const HEX = THEME.colors;
const MCOL = [HEX.accent4, HEX.accent2, HEX.accent1];   // M1 taupe, M2 ochre, M3 green

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                      // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Land-Use Classification of Satellite Images (EuroSAT)";
pres.author = "Qiwen Xue";
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, MX = 0.6;

// ---------------- layouts ----------------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [],
  placeholders: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { text: { text: "CPS 4841 · EuroSAT land-use classification · Qiwen Xue",
              options: { x: MX, y: H - 0.42, w: 8, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: W - MX - 0.6, y: H - 0.42, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4, align: "right" },
});

let section = null;
function content(title, sec, notes) {
  if (sec !== section) { pres.addSection({ title: sec }); section = sec; }
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
  s.addText(title, { isTextBox: true, objectName: "Title", x: MX, y: 0.4, w: W - 2 * MX, h: 0.75, fontFace: THEME.headFontFace,
    fontSize: 30, bold: true, color: C.text2, margin: 0, valign: "middle" });
  if (notes) s.addNotes(notes);
  return s;
}
function tx(s, text, o) { s.addText(text, Object.assign({ isTextBox: true, fontSize: 15, color: C.text1, valign: "top", margin: 0 }, o)); }
function card(s, x, y, w, h, fill) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { color: fill || C.background2 } });
}
function pill(s, x, y, label, color) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color }, line: { color } });
  s.addText(label, { isTextBox: true, x, y, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
}
function bullets(items, o) {
  return items.map((t, i) => {
    const runs = Array.isArray(t) ? t : [{ text: t }];
    return runs.map((r, j) => ({ text: r.text, options: Object.assign({}, r.options || {},
      j === 0 ? { bullet: { indent: 16 }, paraSpaceAfter: 7 } : {},
      j === runs.length - 1 && i < items.length - 1 ? { breakLine: true } : {}) }));
  }).flat();
}
const b = (t) => ({ text: t, options: { bold: true } });
const n = (t) => ({ text: t });
function imgFit(s, file, x, y, w, h) {
  const [iw, ih] = D.sizes[file];
  const r = Math.min(w / iw, h / ih);
  s.addImage({ path: img(file), x: x + (w - iw * r) / 2, y: y + (h - ih * r) / 2, w: iw * r, h: ih * r, altText: file });
}

const M = D.M;
const NAMES = ["M1  HOG + LBP + colour, SVM", "M2  Small CNN (from scratch)", "M3  ResNet-18 (fine-tuned)"];
const keys = ["method1", "method2", "method3"];

// ================= 1. Title =================
pres.addSection({ title: "Introduction" }); section = "Introduction";
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("CPS 4841 Computer Vision · Final Project", { isTextBox: true, x: MX + 0.1, y: 1.3, w: 8, h: 0.4, fontSize: 16, color: HEX.accent5, margin: 0 });
  s.addText("Land-Use Classification of Satellite Images", { isTextBox: true, x: MX + 0.1, y: 1.8, w: 7.3, h: 1.7, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: C.background1, margin: 0, valign: "top" });
  s.addText("Hand-crafted features vs. a CNN from scratch vs. transfer learning on EuroSAT", { isTextBox: true, x: MX + 0.1, y: 3.6, w: 7, h: 0.9, fontSize: 18, color: C.background2, margin: 0, valign: "top" });
  s.addText([{ text: "Qiwen Xue", options: { bold: true, breakLine: true } }, { text: "github.com/xueqw/eurosat-landuse-classification" }],
    { isTextBox: true, x: MX + 0.1, y: 5.4, w: 7, h: 0.8, fontSize: 15, color: C.background2, margin: 0 });
  imgFit(s, "figures/title_mosaic.png", 8.3, 0.9, 4.4, 5.7);
  s.addNotes(T.notes.title);
}

// ================= 2. Problem =================
{
  const s = content("The problem: what is on the ground in this patch?", "Introduction", T.notes.problem);
  tx(s, bullets([
    [b("Task  "), n("single-label, 10-class classification of 64 × 64 RGB Sentinel-2 patches (10 m / pixel, ≈ 640 m × 640 m of ground)")],
    [b("Why this topic  "), n("satellites image the whole Earth every few days; almost none of it is ever looked at by a person")],
    [b("Why it matters  "), n("land-cover maps drive crop monitoring, urban planning, deforestation tracking and disaster response")],
    [b("Why it is interesting  "), n("no fixed 'up', tiny objects, colour and texture carry the signal; a real test of whether ImageNet features transfer")],
  ]), { x: MX, y: 1.4, w: W - 2 * MX, h: 2.55, fontSize: 17 });
  imgFit(s, "figures/sample_grid.png", MX, 4.05, W - 2 * MX, 2.85);
}

// ================= 3. Dataset =================
{
  const s = content("Dataset: EuroSAT RGB — 27,000 labelled patches, 10 classes", "Dataset & metrics", T.notes.dataset);
  imgFit(s, "figures/class_distribution.png", MX, 1.35, 8.2, 3.1);
  const stats = [["27,000", "images, 64 × 64 RGB"], ["10", "classes, one label each"], ["1.5 : 1", "max / min class size"], ["70 / 15 / 15", "stratified split, seed 42"]];
  stats.forEach(([big, small], i) => {
    const y = 1.35 + i * 1.22;
    card(s, 9.15, y, 3.6, 1.05);
    s.addText(big, { isTextBox: true, x: 9.35, y: y + 0.08, w: 3.3, h: 0.55, fontFace: THEME.headFontFace, fontSize: 26, bold: true, color: C.accent1, margin: 0 });
    s.addText(small, { isTextBox: true, x: 9.35, y: y + 0.6, w: 3.3, h: 0.35, fontSize: 13, color: C.text1, margin: 0 });
  });
  tx(s, bullets([
    [b("Source  "), n("Helber et al., IEEE JSTARS 2019 · Zenodo 7711810 · MIT licence · downloaded by script, not stored on GitHub")],
    [b("Annotations  "), n("one image-level class label (folder name = file prefix); checked complete, consistent, no duplicates")],
    [b("Split  "), n("train 18,900 · validation 4,050 · test 4,050 — identical for all three methods (splits.csv)")],
  ]), { x: MX, y: 4.7, w: 8.2, h: 2.2, fontSize: 14 });
}

// ================= 4. Metrics =================
{
  const s = content("Four metrics, macro-averaged so every class counts equally", "Dataset & metrics", T.notes.metrics);
  const mets = [
    ["Accuracy", "(1/N) Σ 1[ŷᵢ = yᵢ]", "Share of test images classified correctly; the number EuroSAT papers report."],
    ["Macro precision", "(1/K) Σₖ TPₖ / (TPₖ + FPₖ)", "When the map says 'Industrial', how often is it right? Punishes over-using a label."],
    ["Macro recall", "(1/K) Σₖ TPₖ / (TPₖ + FNₖ)", "Of the real rivers, how many are found? Equals balanced accuracy."],
    ["Macro F1 (main)", "(1/K) Σₖ 2·Pₖ·Rₖ / (Pₖ + Rₖ)", "One number that punishes both kinds of error; used for model selection on validation."],
  ];
  mets.forEach(([name, eq, why], i) => {
    const x = MX + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 2.55;
    card(s, x, y, 5.95, 2.3);
    s.addText(name, { isTextBox: true, x: x + 0.3, y: y + 0.2, w: 5.4, h: 0.45, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: C.accent1, margin: 0 });
    s.addText(eq, { isTextBox: true, x: x + 0.3, y: y + 0.72, w: 5.4, h: 0.5, fontFace: "Cambria Math", fontSize: 18, color: C.text2, margin: 0 });
    s.addText(why, { isTextBox: true, x: x + 0.3, y: y + 1.3, w: 5.4, h: 0.85, fontSize: 14, color: C.text1, margin: 0, valign: "top" });
  });
  tx(s, "Why macro: classes range from 2,000 to 3,000 images, and the interesting errors are between similar classes (crops, vegetation, road vs. river).",
    { x: MX, y: 6.6, w: W - 2 * MX, h: 0.4, fontSize: 13, italic: true, color: C.accent4 });
}

// ================= 5. Methods overview =================
{
  const s = content("Three genuinely different approaches", "Methods", T.notes.overview);
  const cols = [
    ["M1", "Hand-crafted features + SVM", "Traditional baseline", ["HOG edges (1,764) + LBP texture (10) + HSV/RGB colour (54)", "Standardised, RBF-kernel SVM", "C chosen on validation: C = 3", "Nothing is learned from pixels"]],
    ["M2", "Small CNN from scratch", "Learns its own features", ["4 conv blocks (32→256 channels), BatchNorm, global average pooling", "1.2 M parameters, random initialisation", "Only EuroSAT data", "Flip + 90° rotation augmentation"]],
    ["M3", "ResNet-18 transfer learning", "Borrows ImageNet knowledge", ["ImageNet-pre-trained ResNet-18, new 10-class head", "11.2 M parameters, all fine-tuned", "Input upsampled 64 → 128 px", "Lower LR for backbone than head"]],
  ];
  cols.forEach(([tag, name, sub, pts], i) => {
    const x = MX + i * 4.1, y = 1.45, w = 3.85;
    card(s, x, y, w, 4.6);
    pill(s, x + 0.25, y + 0.25, tag, MCOL[i]);
    s.addText(name, { isTextBox: true, x: x + 0.9, y: y + 0.2, w: w - 1.05, h: 0.65, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: C.text2, margin: 0, valign: "middle" });
    s.addText(sub, { isTextBox: true, x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.4, fontSize: 14, italic: true, color: MCOL[i] === HEX.accent2 ? "9A6B1C" : MCOL[i], margin: 0 });
    s.addText(bullets(pts), { isTextBox: true, x: x + 0.25, y: y + 1.5, w: w - 0.5, h: 3.0, fontSize: 16, color: C.text1, margin: 0, valign: "top" });
  });
}

// ================= 6. Method 1 =================
{
  const s = content("M1 · Hand-crafted features + RBF SVM", "Methods", T.notes.m1);
  const rows = [["Features (validation)", "Dims", "Macro F1"]].concat(D.fg.map(r => [r.features, String(r.dims), (r.macro_f1 * 100).toFixed(1) + "%"]));
  s.addTable(rows.map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0 || i === rows.length - 1, fill: { color: i === 0 ? HEX.dk2 : (i % 2 ? HEX.lt2 : HEX.lt1) }, color: i === 0 ? HEX.lt1 : HEX.dk1 } }))),
    { x: MX, y: 1.45, w: 6.2, colW: [3.2, 1.2, 1.8], fontSize: 14, rowH: 0.42, border: { type: "none" }, valign: "middle" });
  tx(s, bullets([
    [b("Preprocessing  "), n("64 × 64, no resizing; grayscale copy for HOG/LBP; StandardScaler fitted on train only")],
    [b("Classifier  "), n("RBF SVM, gamma = 'scale', C ∈ {1, 3, 10, 30} → C = 3 by validation macro F1")],
    [b("Finding  "), n("54 colour numbers beat 1,764 HOG numbers; 77% of training images become support vectors → classes overlap heavily")],
  ]), { x: MX, y: 3.85, w: 6.2, h: 2.9, fontSize: 15 });
  imgFit(s, "results/method1_confusion_matrix.png", 7.2, 1.35, 5.55, 5.5);
}

// ================= 7. Method 2 =================
{
  const s = content("M2 · Small CNN trained from scratch", "Methods", T.notes.m2);
  const blocks = [["Input", "3×64×64"], ["Block 1", "32×32×32"], ["Block 2", "64×16×16"], ["Block 3", "128×8×8"], ["Block 4", "256×4×4"], ["GAP + FC", "10"]];
  blocks.forEach(([t, d], i) => {
    const x = MX + i * 2.05, y = 1.45;
    card(s, x, y, 1.8, 1.0, i === 0 || i === 5 ? HEX.lt2 : "F6EBD7");
    s.addText(t, { isTextBox: true, x, y: y + 0.12, w: 1.8, h: 0.4, fontSize: 15, bold: true, color: C.text2, align: "center", margin: 0 });
    s.addText(d, { isTextBox: true, x, y: y + 0.52, w: 1.8, h: 0.35, fontSize: 13, color: C.text1, align: "center", margin: 0 });
    if (i < 5) s.addText("›", { isTextBox: true, x: x + 1.8, y, w: 0.25, h: 1.0, fontSize: 22, color: C.accent2, align: "center", valign: "middle", margin: 0 });
  });
  tx(s, "Each block: 2 × (Conv 3×3 → BatchNorm → ReLU) → MaxPool 2×2.  Head: global average pooling → Dropout 0.3 → Linear(256, 10).",
    { x: MX, y: 2.6, w: W - 2 * MX, h: 0.4, fontSize: 13, italic: true, color: C.accent4 });
  tx(s, bullets([
    [b("Optimiser  "), n("AdamW, LR 1e-3, weight decay 1e-4, cosine decay")],
    [b("Training  "), n(`${D.h2.epochs} epochs, batch 128, cross-entropy; best epoch by validation macro F1 = ${D.h2.best_epoch}`)],
    [b("Normalisation  "), n("per-channel mean / std of the training split")],
    [b("Augmentation  "), n("random flip + 0/90/180/270° rotation: top-down images have no 'up'")],
    [b("Augmentation check (val)  "), n(T.aug_sentence)],
  ]), { x: MX, y: 3.2, w: 6.3, h: 3.7, fontSize: 15 });
  imgFit(s, "results/method2_training_curves.png", 7.1, 3.15, 5.65, 3.7);
}

// ================= 8. Method 3 =================
{
  const s = content("M3 · ResNet-18 pre-trained on ImageNet, fully fine-tuned", "Methods", T.notes.m3);
  tx(s, bullets([
    [b("Model  "), n("torchvision ResNet-18 (He et al., CVPR 2016), ImageNet weights; fc replaced by Linear(512, 10)")],
    [b("Input  "), n("64 → 128 px (bilinear), ImageNet mean/std. At 64 px the last feature map would be only 2 × 2")],
    [b("Optimiser  "), n("AdamW, LR 1e-4 for pre-trained layers, 1e-3 for the new head, cosine decay")],
    [b("Training  "), n(`${D.h3.epochs} epochs, batch 128, same augmentation; best epoch = ${D.h3.best_epoch}`)],
  ]), { x: MX, y: 1.45, w: 6.3, h: 3.2, fontSize: 15 });
  // frozen vs fine-tune callouts
  D.probe.forEach((r, i) => {
    const x = MX + i * 3.2, y = 4.75;
    card(s, x, y, 3.0, 1.95, i ? "E3EEE6" : HEX.lt2);
    s.addText((r["best val accuracy"] * 100).toFixed(1) + "%", { isTextBox: true, x: x + 0.2, y: y + 0.15, w: 2.6, h: 0.75, fontFace: THEME.headFontFace, fontSize: 34, bold: true, color: i ? C.accent1 : C.accent6, margin: 0 });
    s.addText(i ? "full fine-tuning (final)" : "frozen backbone, head only", { isTextBox: true, x: x + 0.2, y: y + 0.95, w: 2.6, h: 0.4, fontSize: 14, bold: true, color: C.text1, margin: 0 });
    s.addText("validation accuracy", { isTextBox: true, x: x + 0.2, y: y + 1.35, w: 2.6, h: 0.35, fontSize: 12, color: C.accent4, margin: 0 });
  });
  imgFit(s, "results/method3_training_curves.png", 7.1, 1.45, 5.65, 3.6);
  tx(s, T.m3_side, { x: 7.1, y: 5.25, w: 5.65, h: 1.5, fontSize: 14 });
}

// ================= 9. Results =================
pres.addSection({ title: "Results & analysis" }); section = "Results & analysis";
{
  const s = content("Results on the 4,050-image test split", "Results & analysis", T.notes.results);
  const hdr = ["Method", "Accuracy", "Macro P", "Macro R", "Macro F1"];
  const best = keys.reduce((a, k) => (M[k].macro_f1 > M[a].macro_f1 ? k : a), "method1");
  const rows = [hdr].concat(keys.map((k, i) => [NAMES[i], pct(M[k].accuracy), pct(M[k].macro_precision), pct(M[k].macro_recall), pct(M[k].macro_f1)]));
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
      bold: i === 0 || keys[i - 1] === best, align: j ? "center" : "left",
      fill: { color: i === 0 ? HEX.dk2 : (keys[i - 1] === best ? "E3EEE6" : HEX.lt1) }, color: i === 0 ? HEX.lt1 : HEX.dk1 } }))),
    { x: MX, y: 1.45, w: W - 2 * MX, colW: [4.53, 1.85, 1.85, 1.85, 2.05], fontSize: 16, rowH: 0.5, border: { type: "solid", pt: 0.5, color: "D5DDD7" }, valign: "middle" });
  const metricNames = ["Accuracy", "Macro precision", "Macro recall", "Macro F1"];
  const mk = ["accuracy", "macro_precision", "macro_recall", "macro_f1"];
  s.addChart(pres.charts.BAR, keys.map((k, i) => ({ name: NAMES[i].replace(/\s+/, " "), labels: metricNames, values: mk.map(m => +(M[k][m] * 100).toFixed(2)) })), {
    x: MX, y: 3.75, w: W - 2 * MX, h: 3.15, barDir: "col", barGapWidthPct: 60,
    chartColors: MCOL, valAxisMinVal: 80, valAxisMaxVal: 100, valAxisMajorUnit: 5,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelFormatCode: "0.0", dataLabelColor: HEX.dk1,
    dataLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent4, catAxisLabelFontSize: 13, valAxisLabelFontSize: 11,
    valGridLine: { color: "E2E8E4", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "r", legendFontSize: 12, valAxisTitle: "%", showValAxisTitle: false,
  });
}

// ================= 10. Per-class =================
{
  const s = content("Where the gain comes from: the hard classes", "Results & analysis", T.notes.perclass);
  const pc = D.per_class;
  const series = Object.keys(pc.series);
  s.addChart(pres.charts.BAR, series.map((nm, i) => ({ name: NAMES[i].replace(/\s+/, " "), labels: pc.classes, values: pc.series[nm] })), {
    x: MX, y: 1.35, w: 7.9, h: 5.55, barDir: "bar", barGapWidthPct: 45,
    chartColors: MCOL, valAxisMinVal: 60, valAxisMaxVal: 100, valAxisMajorUnit: 10,
    catAxisOrientation: "maxMin",
    showValue: false, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent4, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
    valGridLine: { color: "E2E8E4", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 12,
    showTitle: true, title: "Per-class F1 on the test split (%)", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
  });
  tx(s, bullets(T.perclass_points), { x: 8.85, y: 1.45, w: 3.9, h: 5.4, fontSize: 15 });
}

// ================= 11. Ranking & why =================
{
  const s = content("Ranking: M3 > M2 > M1 — and why", "Results & analysis", T.notes.ranking);
  T.ranking.forEach(([head, body], i) => {
    const y = 1.45 + i * 1.75;
    card(s, MX, y, 7.4, 1.55);
    pill(s, MX + 0.25, y + 0.25, String(i + 1), MCOL[2 - i]);
    s.addText(head, { isTextBox: true, x: MX + 0.95, y: y + 0.2, w: 6.25, h: 0.45, fontFace: THEME.headFontFace, fontSize: 18, bold: true, color: C.text2, margin: 0 });
    s.addText(body, { isTextBox: true, x: MX + 0.95, y: y + 0.68, w: 6.25, h: 0.8, fontSize: 14, color: C.text1, margin: 0, valign: "top" });
  });
  // cost table
  const rows = [["", "Parameters", "Train time", "Predict / image"]].concat(keys.map((k, i) => [
    "M" + (i + 1), k === "method1" ? `${M[k].n_support_vectors.toLocaleString("en-US")} SVs` : (M[k].n_parameters / 1e6).toFixed(1) + " M",
    Math.round(M[k].train_seconds / (k === "method1" ? 1 : 60)) + (k === "method1" ? " s (CPU)" : " min (GPU)"),
    M[k].predict_ms_per_image.toFixed(2) + " ms"]));
  s.addText("Cost (Apple M5 laptop)", { isTextBox: true, x: 8.4, y: 1.45, w: 4.35, h: 0.4, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: C.text2, margin: 0 });
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, align: j ? "center" : "left",
      fill: { color: i === 0 ? HEX.dk2 : (i % 2 ? HEX.lt2 : HEX.lt1) }, color: i === 0 ? HEX.lt1 : HEX.dk1 } }))),
    { x: 8.4, y: 1.95, w: 4.35, colW: [0.55, 1.3, 1.3, 1.2], fontSize: 12, rowH: 0.45, border: { type: "none" }, valign: "middle" });
  tx(s, T.cost_note, { x: 8.4, y: 4.05, w: 4.35, h: 2.7, fontSize: 14 });
}

// ================= 12. Reflection a =================
pres.addSection({ title: "Reflection" }); section = "Reflection";
{
  const s = content(`Reflection · 15 test images the best model (M3) got wrong`, "Reflection", T.notes.errors);
  const AB = { AnnualCrop: "AnnualCrop", PermanentCrop: "PermCrop", HerbaceousVegetation: "HerbVeg", Pasture: "Pasture", Forest: "Forest",
    Residential: "Residential", Industrial: "Industrial", Highway: "Highway", River: "River", SeaLake: "SeaLake" };
  D.err_sample.forEach((e, i) => {
    const c = i % 5, r = Math.floor(i / 5), x = MX + c * 1.42, y = 1.3 + r * 1.85;
    s.addImage({ path: img(e.path), x: x + 0.07, y, w: 1.22, h: 1.22, altText: `#${i + 1} true ${e.true_name}, predicted ${e.pred_name}` });
    s.addText([{ text: `#${i + 1} ${AB[e.true_name]}`, options: { bold: true, breakLine: true } },
               { text: `→ ${AB[e.pred_name]} (${e.confidence.toFixed(2)})`, options: { color: HEX.accent6 } }],
      { isTextBox: true, x, y: y + 1.25, w: 1.38, h: 0.5, fontSize: 10, color: C.text1, margin: 0, align: "center", valign: "top" });
  });
  s.addText("Failure patterns", { isTextBox: true, x: 7.95, y: 1.35, w: 4.8, h: 0.4, fontFace: THEME.headFontFace, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T.patterns.forEach(([head, body], i) => {
    const y = 1.85 + i * 1.25;
    card(s, 7.95, y, 4.8, 1.12);
    s.addText(head, { isTextBox: true, x: 8.15, y: y + 0.1, w: 4.4, h: 0.35, fontSize: 14, bold: true, color: C.accent1, margin: 0 });
    s.addText(body, { isTextBox: true, x: 8.15, y: y + 0.45, w: 4.4, h: 0.62, fontSize: 12, color: C.text1, margin: 0, valign: "top" });
  });
}

// ================= 13. Reflection b, c =================
{
  const s = content("Reflection · what failed, and when it may not hold", "Reflection", T.notes.reflect);
  const boxes = [["b · Something I tried that did not work", T.didnt_work], ["c · When my conclusion might not hold", T.not_hold]];
  boxes.forEach(([head, body], i) => {
    const x = MX + i * 6.15;
    card(s, x, 1.45, 5.95, 5.35);
    s.addText(head, { isTextBox: true, x: x + 0.3, y: 1.65, w: 5.35, h: 0.5, fontFace: THEME.headFontFace, fontSize: 19, bold: true, color: i ? C.accent3 : C.accent6, margin: 0 });
    s.addText(bullets(body), { isTextBox: true, x: x + 0.3, y: 2.3, w: 5.35, h: 4.35, fontSize: 15, color: C.text1, margin: 0, valign: "top" });
  });
}

// ================= 14. Future work =================
{
  const s = content("Future work", "Reflection", T.notes.future);
  T.future.forEach(([head, body], i) => {
    const x = MX + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.55;
    card(s, x, y, 5.95, 2.25);
    pill(s, x + 0.3, y + 0.3, String(i + 1), C.accent3);
    s.addText(head, { isTextBox: true, x: x + 1.0, y: y + 0.3, w: 4.7, h: 0.5, fontFace: THEME.headFontFace, fontSize: 18, bold: true, color: C.text2, margin: 0, valign: "middle" });
    s.addText(body, { isTextBox: true, x: x + 0.3, y: y + 1.0, w: 5.35, h: 1.1, fontSize: 16, color: C.text1, margin: 0, valign: "top" });
  });
}

// ================= 15. Disclosure =================
{
  const s = content("Source and AI Disclosure", "Reflection", T.notes.disclosure);
  const rows = [["Source / tool", "Used for", "What I changed or added"]].concat(T.disclosure);
  s.addTable(rows.map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0, fill: { color: i === 0 ? HEX.dk2 : (i % 2 ? HEX.lt2 : HEX.lt1) }, color: i === 0 ? HEX.lt1 : HEX.dk1 } }))),
    { x: MX, y: 1.4, w: W - 2 * MX, colW: [3.9, 3.5, 4.73], fontSize: 14, border: { type: "none" }, valign: "middle", margin: [0.05, 0.1, 0.05, 0.1] });
  card(s, MX, 5.0, W - 2 * MX, 1.75);
  tx(s, [{ text: "An AI mistake I caught:  ", options: { bold: true, color: HEX.accent6 } }, { text: T.ai_mistake }],
    { x: MX + 0.3, y: 5.15, w: W - 2 * MX - 0.6, h: 1.5, fontSize: 15, valign: "middle" });
}

// ================= 16. Closing =================
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Reflection" });
  s.addText("Takeaways", { isTextBox: true, x: MX + 0.1, y: 0.9, w: 8, h: 0.8, fontFace: THEME.headFontFace, fontSize: 38, bold: true, color: C.background1, margin: 0 });
  T.takeaways.forEach((t, i) => {
    const y = 2.0 + i * 1.15;
    s.addText(t[0], { isTextBox: true, x: MX + 0.1, y, w: 2.4, h: 0.9, fontFace: THEME.headFontFace, fontSize: 30, bold: true, color: HEX.accent5, margin: 0, valign: "middle" });
    s.addText(t[1], { isTextBox: true, x: MX + 2.6, y, w: 9.5, h: 0.9, fontSize: 17, color: C.background2, margin: 0, valign: "middle" });
  });
  s.addText("Code, notebooks with saved outputs, and results: github.com/xueqw/eurosat-landuse-classification", { isTextBox: true, x: MX + 0.1, y: 6.4, w: 12, h: 0.4, fontSize: 14, color: HEX.accent5, margin: 0 });
  s.addNotes(T.notes.closing);
}

(async () => {
  const out = process.env.OUT;
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
