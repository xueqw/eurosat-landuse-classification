"""Builds reports/final/Final_Report.docx and .pdf. Run from the repository root after the notebooks."""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = "figures/"
doc = Document()

# ---------- parallel PDF output (reportlab) ----------
from xml.sax.saxutils import escape
from PIL import Image as PILImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
                                Table as RLTable, TableStyle, KeepTogether)

FD = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("Arial", FD + "Arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", FD + "Arial Bold.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Italic", FD + "Arial Italic.ttf"))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", FD + "Arial Bold Italic.ttf"))
pdfmetrics.registerFont(TTFont("CourierNew", FD + "Courier New.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")

NAVY = colors.HexColor("#1F3A5F")
S_BODY = ParagraphStyle("body", fontName="Arial", fontSize=10.5, leading=14, spaceAfter=6)
S_H1 = ParagraphStyle("h1", fontName="Arial-Bold", fontSize=13.5, leading=17, textColor=NAVY, spaceBefore=12, spaceAfter=5)
S_H2 = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=7, spaceAfter=3)
S_BUL = ParagraphStyle("bul", parent=S_BODY, leftIndent=16, bulletIndent=5, spaceAfter=3)
S_CAP = ParagraphStyle("cap", fontName="Arial-Italic", fontSize=9.5, leading=12, alignment=TA_CENTER, spaceAfter=6)
S_CELL = ParagraphStyle("cell", fontName="Arial", fontSize=9, leading=11.5)
S_CODE = ParagraphStyle("code", fontName="CourierNew", fontSize=8.2, leading=10)
story = []
TEXT_W = 6.5 * inch


def rl_markup(text, bold_lead=None, italic=False):
    s = (f"<b>{escape(bold_lead)}</b>" if bold_lead else "") + escape(text)
    return f"<i>{s}</i>" if italic else s

# ---------- base styles ----------
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for lvl, size in ((1, 14), (2, 12)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"
    h.font.size = Pt(size)
    h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    h.paragraph_format.space_before = Pt(12 if lvl == 1 else 8)
    h.paragraph_format.space_after = Pt(4)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(1)
    s.top_margin = s.bottom_margin = Inches(0.9)


def heading(text, level):
    doc.add_heading(text, level=level)
    story.append(Paragraph(escape(text), S_H1 if level == 1 else S_H2))


def para(text="", bold_lead=None, italic=False, align=None, size=None, pdf=True, bold=False):
    if pdf:
        st_ = ParagraphStyle("p", parent=S_BODY, fontSize=(size or 11) - 0.5,
                             leading=((size or 11) - 0.5) * 1.33,
                             alignment=TA_CENTER if align == WD_ALIGN_PARAGRAPH.CENTER else 0)
        m = rl_markup(text, bold_lead, italic)
        story.append(Paragraph(f"<b>{m}</b>" if bold else m, st_))
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    r = p.add_run(text)
    r.italic = italic
    if bold:
        for run in p.runs:
            run.bold = True
    if size:
        for run in p.runs:
            run.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def bullet(text, bold_lead=None):
    story.append(Paragraph(rl_markup(text, bold_lead), S_BUL, bulletText="•"))
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        p.add_run(bold_lead).bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)
    return p


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(rows, widths=None, header=True, bold_last=False, font=9.5):
    cs = ParagraphStyle("c", parent=S_CELL, fontSize=font - 0.5, leading=(font - 0.5) * 1.28)
    data = []
    for i, row in enumerate(rows):
        b = (header and i == 0) or (bold_last and i == len(rows) - 1)
        data.append([Paragraph(f"<b>{escape(str(v))}</b>" if b else escape(str(v)), cs) for v in row])
    scale = TEXT_W / (sum(widths) * inch) if widths else 1
    t_ = RLTable(data, colWidths=[w * inch * min(scale, 1) for w in widths] if widths else None,
                 hAlign="CENTER", repeatRows=1 if header else 0)
    ts = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA5B1")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if header:
        ts.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EEF5")))
    t_.setStyle(TableStyle(ts))
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name == "cap":
        story.append(KeepTogether([story.pop(), t_]))   # caption stays with its table
    else:
        story.append(t_)
    story.append(Spacer(1, 8))
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            r = c.paragraphs[0].add_run(str(val))
            r.font.size = Pt(font)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            if (header and i == 0) or (bold_last and i == len(rows) - 1):
                r.bold = True
            if header and i == 0:
                shade(c, "E8EEF5")
            if widths:
                c.width = Inches(widths[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def caption(text, pdf=True):
    if pdf:
        story.append(Paragraph(escape(text), S_CAP))
    p = para(text, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9.5, pdf=False)
    return p


def figure(path, width, cap):
    w, h = PILImage.open(path).size
    img = RLImage(path, width=width * inch, height=width * inch * h / w)
    story.append(KeepTogether([img, Spacer(1, 3), Paragraph(escape(cap), S_CAP)]))
    doc.add_picture(path, width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption(cap, pdf=False)


def code_block(text, size=8.5):
    lines = "<br/>".join(escape(l).replace(" ", "&nbsp;") for l in text.split("\n"))
    cb = RLTable([[Paragraph(lines, S_CODE)]], colWidths=[TEXT_W])
    cb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F5F7")),
                            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#C5CBD3")),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    if story and isinstance(story[-1], Paragraph):   # keep the lead-in line with its code box
        story.append(KeepTogether([story.pop(), cb]))
    else:
        story.append(cb)
    story.append(Spacer(1, 8))
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.cell(0, 0)
    shade(c, "F4F5F7")
    c.text = ""
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    r.font.name = "Menlo"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Menlo")
    r.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)




S_EQ = ParagraphStyle("eq", fontName="Arial", fontSize=10.5, leading=15, alignment=TA_CENTER,
                      spaceBefore=2, spaceAfter=8)


def equation(markup):
    """Centred equation. `markup` may contain <sub>..</sub>; rendered as subscripts in PDF and Word."""
    import re
    lines = re.split(r"\s{4,}", markup)          # wide gaps separate two equations -> one per line
    if len(lines) > 1:
        for ln in lines:
            equation(ln)
        return
    story.append(Paragraph(markup, S_EQ))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for part in re.split(r"(<sub>.*?</sub>)", markup):
        if part.startswith("<sub>"):
            r = p.add_run(part[5:-6])
            r.font.subscript = True
        elif part:
            p.add_run(part)

# ---------- numbers come straight from the saved result files ----------
import json, subprocess
import pandas as pd
RES = "results/"
m1 = json.load(open(RES + "method1_test_metrics.json"))
search = pd.read_csv(RES + "method1_val_search.csv")
groups = pd.read_csv(RES + "method1_feature_groups_val.csv")
cls_report = open(RES + "method1_classification_report.txt").read()
REPO_URL = "https://github.com/xueqw/eurosat-landuse-classification"
# timestamp of the latest commit on the repository (the report is built right after pushing)
COMMIT = subprocess.run(["git", "log", "-1", "--format=%h|%cd", "--date=format:%Y-%m-%d %H:%M:%S %z"],
                        capture_output=True, text=True).stdout.strip().split("|")


def pct(x):
    return f"{100 * float(x):.2f}"


m2 = json.load(open(RES + "method2_test_metrics.json"))
m3 = json.load(open(RES + "method3_test_metrics.json"))
probe = pd.read_csv(RES + "method3_frozen_vs_finetune_val.csv")
aug = pd.read_csv(RES + "method2_augmentation_check_val.csv")
pc = pd.read_csv(RES + "comparison_per_class_f1.csv", index_col=0)
errs = pd.read_csv(RES + "best_method_error_sample.csv", index_col=0)
pred3 = pd.read_csv(RES + "method3_test_predictions.csv")
_w = pred3["true"] != pred3["pred"]
n_wrong, conf_wrong, conf_right = int(_w.sum()), pred3.loc[_w, "confidence"].mean(), pred3.loc[~_w, "confidence"].mean()
# my notes on the 15 random errors of Method 3 (same order as results/best_method_error_sample.csv / Figure 9)
ERROR_NOTES = [
    ("Brownish scrubland with sparse dark dots and a diagonal track; no tree rows are visible.", "A"),
    ("Rectangular parcels of bare soil and green crops next to a turquoise pond; looks like arable land.", "A"),
    ("Bright rocky terrain with scattered dark vegetation; looks like dry natural scrub.", "A"),
    ("Green fields with straight parcel borders and a ploughed strip in one corner.", "B"),
    ("Almost uniform very dark green with a thin winding track; texture like a tree canopy.", "B"),
    ("Mosaic of narrow striped parcels in different greens and browns.", "A"),
    ("Large rectangular parcels, some bare and some with green strips; looks like crop fields.", "A"),
    ("Large bare reddish parcels next to a dark green block.", "A"),
    ("Dense houses plus several large bright flat roofs and parking areas.", "C"),
    ("Dark green field with a few white spots and darker clumps of trees.", "B"),
    ("Dark green parcels of irregular shape separated by thin hedgerows.", "A"),
    ("Brownish dry terrain with tracks and small patches.", "A"),
    ("Almost uniform dark green with one faint line.", "B"),
    ("Uniform dark green with a slightly blotchy texture.", "B"),
    ("Two green parcels of different shades with a straight border.", "B"),
]
assert len(ERROR_NOTES) == len(errs) == 15

AI_ERROR_CASE = (
    "In the first draft of the Method 1 notebook, the line that builds the train/validation/test masks was "
    "written as tr, va, te = (df['split'] == s).to_numpy(), ... although the variable s was never defined, "
    "followed by a second, redundant line that rebuilt the training mask. Running it would have stopped the "
    "notebook with a NameError right after the 30-second feature extraction. The mistake was caught when the "
    "draft was read through before the first run, and the two lines were replaced by one list comprehension, "
    "tr, va, te = [(df['split'] == s).to_numpy() for s in ('train', 'val', 'test')]. The notebook then ran "
    "from top to bottom without errors. (The dataset report describes an earlier case: a pandas groupby call "
    "that crashed with KeyError: 'label'.)")

def pct(x):
    return f"{100 * float(x):.2f}"


# ---------- repository line (must be at the very top of page 1) ----------
para(f"GitHub repository: {REPO_URL}", bold=True, size=10.5)
para(f"Latest commit: {COMMIT[0]} · {COMMIT[1]}", bold=True, size=10.5)

# ---------- title block ----------
p = para("CPS 4841 Computer Vision — Course Project", align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True)
p = para("Final Report: Land-Use Classification of Satellite Images (EuroSAT)",
         align=WD_ALIGN_PARAGRAPH.CENTER, size=12.5)
para("Student: Qiwen Xue    ·    Section 03    ·    December 14, 2026",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5)
heading("Summary", level=1)
para(f"I classify 64 × 64 Sentinel-2 satellite patches from EuroSAT into ten land-use classes with three "
     f"different methods: hand-crafted HOG, LBP and colour features with an RBF SVM; a small CNN trained from "
     f"scratch; and an ImageNet-pre-trained ResNet-18 fine-tuned end to end. On the same 4,050-image test "
     f"split they reach {pct(m1['accuracy'])} %, {pct(m2['accuracy'])} % and {pct(m3['accuracy'])} % accuracy "
     f"(macro F1 {pct(m1['macro_f1'])}, {pct(m2['macro_f1'])} and {pct(m3['macro_f1'])} %). The fine-tuned "
     f"ResNet-18 is best, the small CNN is close behind, and the remaining errors are mostly confusions "
     f"between crop and vegetation types that 10 m RGB pixels cannot separate.")

# ---------- 1. Introduction ----------
heading("1. Introduction to the Chosen Problem", level=1)
heading("a. Problem description", level=2)
para("The task is land-use and land-cover (LULC) classification of satellite images. Each input is a "
     "64 × 64 pixel RGB patch cut from a Sentinel-2 satellite image (10 m per pixel, so one patch covers "
     "about 640 m × 640 m of ground). The model must assign exactly one of ten land-use classes to the "
     "whole patch: AnnualCrop, Forest, HerbaceousVegetation, Highway, Industrial, Pasture, PermanentCrop, "
     "Residential, River or SeaLake. This is a single-label, 10-class image classification problem "
     "(Task 1 in the project appendix, “classifying land use from satellite images”).")
heading("b. Why I chose this topic", level=2)
para("Satellite imagery is one of the largest and fastest-growing sources of visual data, and most of it is "
     "never looked at by a person. I wanted a problem where computer vision does real work at a scale "
     "humans cannot. EuroSAT is also a good fit for a five-week project: it is a clean, well-documented, "
     "fully labeled benchmark of a manageable size (27,000 small images, about 90 MB), it trains in "
     "minutes on a laptop GPU, and it allows a fair comparison between a traditional pipeline (hand-crafted "
     "colour and texture features) and deep learning. Several classes look similar from above "
     "(AnnualCrop vs. PermanentCrop, Pasture vs. HerbaceousVegetation, Highway vs. River), so the "
     "comparison should be informative rather than trivial.")
heading("c. Why it is worthy of research", level=2)
bullet("Land-cover maps are used for agricultural monitoring, urban planning, deforestation tracking, "
       "flood and disaster response, and climate reporting. Automatic classification makes it possible to "
       "update these maps frequently and over whole countries.", "Practical impact. ")
bullet("Sentinel-2 images are released free of charge by the European Space Agency (Copernicus programme) "
       "every few days, so a working classifier can be applied to new data immediately.", "Open data. ")
bullet("Aerial images differ from everyday photos: there is no fixed “up” direction, objects are tiny, and "
       "texture and colour carry most of the information. This makes it a good test of how well models "
       "pre-trained on ImageNet transfer to a different domain, and of whether simple colour and texture "
       "features are enough for some classes.", "Open research questions. ")

# ---------- 2. Dataset overview ----------
heading("2. Dataset Overview and Visualization", level=1)
heading("a. Overview", level=2)
caption("Table 1. Dataset overview")
table([
    ["Property", "Value"],
    ["Name", "EuroSAT (RGB version)"],
    ["Source / paper", "Helber, Bischke, Dengel & Borth, IEEE JSTARS 12(7), 2019 [1]; first presented at IGARSS 2018 [2]"],
    ["Download link", "https://zenodo.org/records/7711810  (file EuroSAT_RGB.zip, 94.7 MB) [3]"],
    ["Mirrors", "https://github.com/phelber/EuroSAT ; also built into torchvision (datasets.EuroSAT)"],
    ["License", "MIT (redistribution allowed; the repository still uses a download script, not the data)"],
    ["Imagery", "Sentinel-2 satellite, 10 m ground resolution, 34 European countries"],
    ["Number of images", "27,000"],
    ["Image format", "JPEG, 64 × 64 pixels, 3 channels (RGB), 8-bit"],
    ["Number of classes", "10 (single label per image)"],
    ["Annotation format", "Class name = folder name (e.g. Forest/Forest_12.jpg)"],
    ["Official train/test split", "None — a stratified split is defined in Section 2c"],
], widths=[1.7, 4.8])

para("Table 2 lists every class with its number of images, measured directly from the downloaded files "
     "(01_dataset_check.ipynb).")
caption("Table 2. Classes and number of images per class")
table([
    ["ID", "Class", "What the patch shows", "Images", "%"],
    ["0", "AnnualCrop", "Fields of crops replanted every year (cereals, maize, …)", "3,000", "11.11"],
    ["1", "Forest", "Continuous tree cover", "3,000", "11.11"],
    ["2", "HerbaceousVegetation", "Natural grassland, shrubs, low vegetation", "3,000", "11.11"],
    ["3", "Highway", "Motorways and major roads crossing the patch", "2,500", "9.26"],
    ["4", "Industrial", "Factories, warehouses, large flat roofs", "2,500", "9.26"],
    ["5", "Pasture", "Grassland used for grazing livestock", "2,000", "7.41"],
    ["6", "PermanentCrop", "Orchards, vineyards, olive groves", "2,500", "9.26"],
    ["7", "Residential", "Housing areas with dense small buildings", "3,000", "11.11"],
    ["8", "River", "Rivers and their banks", "2,500", "9.26"],
    ["9", "SeaLake", "Open water (sea or lakes)", "3,000", "11.11"],
    ["", "Total", "", "27,000", "100.00"],
], widths=[0.35, 1.6, 3.35, 0.65, 0.55], bold_last=True)

heading("b. Class distribution", level=2)
figure(FIG + "class_distribution.png", 6.5,
       "Figure 1. Number of images per class (left) and share of the dataset (right).")
para("The dataset is close to balanced. The largest classes have 3,000 images and the smallest (Pasture) has "
     "2,000, an imbalance ratio of only 1.5 : 1. Every class has at least 2,000 examples, which is enough to "
     "train a small CNN from scratch. Because the classes are not perfectly equal, I report macro-averaged "
     "metrics in addition to overall accuracy, so that the smaller classes count as much as the larger ones.")

figure(FIG + "mean_rgb.png", 6.0,
       "Figure 2. Mean R, G and B pixel value per class (300 random images per class).")
para("Figure 2 shows that simple colour statistics already separate some classes: Forest and SeaLake are "
     "dark with a blue-green tint, while AnnualCrop, PermanentCrop and Industrial are much brighter. Other "
     "pairs, such as Highway and Residential or Pasture and River, have almost the same average colour and "
     "need texture or shape information. This guided the methods: colour features alone are strong for "
     "some classes and weak for others (Section 4).")

heading("c. Train / validation / test split", level=2)
para("EuroSAT does not ship with an official split, so I created a stratified 70 % / 15 % / 15 % split "
     "with a fixed random seed (42). Every class keeps the same proportion in each part. The split is "
     "saved to splits.csv so that all three methods are trained and tested on exactly the same images.")
caption("Table 3. Number of images per class in each split")
table([
    ["Class", "Train", "Validation", "Test", "Total"],
    ["AnnualCrop", "2,100", "450", "450", "3,000"],
    ["Forest", "2,100", "450", "450", "3,000"],
    ["HerbaceousVegetation", "2,100", "450", "450", "3,000"],
    ["Highway", "1,750", "375", "375", "2,500"],
    ["Industrial", "1,750", "375", "375", "2,500"],
    ["Pasture", "1,400", "300", "300", "2,000"],
    ["PermanentCrop", "1,750", "375", "375", "2,500"],
    ["Residential", "2,100", "450", "450", "3,000"],
    ["River", "1,750", "375", "375", "2,500"],
    ["SeaLake", "2,100", "450", "450", "3,000"],
    ["Total", "18,900", "4,050", "4,050", "27,000"],
], widths=[2.0, 1.0, 1.0, 1.0, 1.0], bold_last=True)

figure(FIG + "sample_grid.png", 6.5,
       "Figure 3. Three random images from each class with their labels (notebook 01_dataset_check.ipynb).")
para("Every one of the 27,000 images opened without errors and has the expected size (64 × 64, RGB). Each "
     "image has exactly one class label, stored as the folder name and the file-name prefix; the two agree "
     "for all images and there are no duplicate files. These checks are in 01_dataset_check.ipynb.")

# ---------- 5. Evaluation metrics ----------
heading("3. Evaluation Metrics", level=1)
para("All methods are evaluated on the same 4,050-image test split. Notation: N test images, true labels "
     "y(i), predicted labels ŷ(i), K = 10 classes. For one class k, TP(k) = images of class k predicted as k, "
     "FP(k) = images of other classes predicted as k, FN(k) = images of class k predicted as another class. "
     "All four metrics are computed with scikit-learn (common.compute_metrics) and range from 0 to 1 "
     "(reported as %; higher is better).")

heading("a. Accuracy", level=2)
equation("Accuracy = (1/N) · Σ<sub>i</sub> 1[ ŷ<sub>i</sub> = y<sub>i</sub> ]")
para("The fraction of test images whose predicted class is correct. It is the most common headline number "
     "for EuroSAT, so it lets me compare with published results. Its weakness is that larger classes "
     "count more, which is why the macro-averaged metrics below are also reported.")

heading("b. Macro-averaged precision", level=2)
equation("Precision<sub>k</sub> = TP<sub>k</sub> / (TP<sub>k</sub> + FP<sub>k</sub>)        Macro-Precision = (1/K) · Σ<sub>k</sub> Precision<sub>k</sub>")
para("Of the images the model labels as class k, how many really are class k. A low precision for a class "
     "means the model over-uses that label (for example calling many fields “PermanentCrop”). "
     "For a land-cover map this is the error a map user sees: the map says “Industrial”, but it is not.")

heading("c. Macro-averaged recall", level=2)
equation("Recall<sub>k</sub> = TP<sub>k</sub> / (TP<sub>k</sub> + FN<sub>k</sub>)        Macro-Recall = (1/K) · Σ<sub>k</sub> Recall<sub>k</sub>")
para("Of the images that truly belong to class k, how many the model finds. Low recall means a class is "
     "missed, e.g. rivers labelled as highways. Macro-averaged recall is the same as balanced accuracy, "
     "so it is not inflated by the larger classes.")

heading("d. Macro-averaged F1-score", level=2)
equation("F1<sub>k</sub> = 2 · Precision<sub>k</sub> · Recall<sub>k</sub> / (Precision<sub>k</sub> + Recall<sub>k</sub>)        Macro-F1 = (1/K) · Σ<sub>k</sub> F1<sub>k</sub>")
para("The harmonic mean of precision and recall for each class, averaged with equal weight over the ten "
     "classes. It is my main metric for model selection (e.g. choosing the SVM's C) because one number "
     "punishes both over-predicting and missing a class, and every class counts equally.")

heading("e. Why these metrics fit EuroSAT", level=2)
bullet("The classes are nearly but not perfectly balanced (2,000–3,000 images, ratio 1.5 : 1). Accuracy "
       "alone would weigh Pasture (7.4 %) less than Forest (11.1 %); macro averages treat them equally.",
       "Mild imbalance: ")
bullet("The interesting errors are between similar classes (crop types, vegetation types, roads vs. "
       "rivers). Per-class precision and recall, plus a confusion matrix, show exactly which pairs fail, "
       "which the error analysis in Section 9 needs.", "Similar classes: ")
bullet("Accuracy is what the EuroSAT paper and most later work report, so my numbers can be put in "
       "context.", "Comparability: ")

# ---------- 6. Method 1 ----------
heading("4. Method 1: Hand-Crafted Features + SVM (Traditional Baseline)", level=1)
heading("a. Introduction", level=2)
para("Method 1 is the simple baseline required by the project. It does not learn features: each image is "
     "described by fixed, hand-designed features, and a classifier learns only how to combine them. "
     "I combined three classic descriptors because the dataset figures (Figure 2) showed that colour "
     "alone separates some classes (water, forest) but not others (highway vs. residential), which need "
     "edge and texture information:")
bullet("Histogram of Oriented Gradients [4]: the image is split into 8 × 8-pixel cells; each cell gets a "
       "9-bin histogram of gradient directions, normalised over 2 × 2-cell blocks. It describes edges "
       "and shapes such as straight roads, field borders and building outlines.", "HOG ")
bullet("Local Binary Patterns [5]: each pixel is compared with its 8 neighbours to form a binary code; "
       "the histogram of the 10 “uniform” codes describes fine texture (rough tree canopy vs. smooth "
       "water).", "LBP ")
bullet("16-bin histograms of hue, saturation and value, plus the mean and standard deviation of R, G "
       "and B. They describe colour and brightness.", "Colour ")
para("The concatenated vector (1,828 numbers) is standardised and classified by a support vector machine "
     "with an RBF kernel [6], which can learn non-linear class boundaries in this feature space.")

heading("b. Implementation details", level=2)
caption("Table 4. Method 1 implementation details")
table([
    ["Item", "Setting"],
    ["Code", "02_method1_hog_color_svm.ipynb (scikit-image 0.26, scikit-learn 1.9); helpers in common.py"],
    ["Input / preprocessing", "64 × 64 RGB, no resizing or augmentation; grayscale copy for HOG and LBP"],
    ["HOG", "9 orientations, 8 × 8 pixels per cell, 2 × 2 cells per block, L2-Hys → 1,764 values"],
    ["LBP", "uniform, P = 8 neighbours, radius 1, normalised 10-bin histogram → 10 values"],
    ["Colour", "HSV 3 × 16-bin histograms (sum to 1) + RGB mean and std / 255 → 54 values"],
    ["Feature scaling", "StandardScaler fitted on the training split only"],
    ["Classifier", "SVC, RBF kernel, gamma = 'scale' (1 / (n_features · Var(X))), one-vs-one multi-class"],
    ["Hyper-parameter search", "C = 1, 3, 10 or 30, each trained on train, compared on validation by macro F1"],
    ["Final model", f"C = {m1['C']:g}, trained on the 18,900 training images, evaluated once on the test split"],
    ["Random seed", "42 (split and SVM)"],
    ["Hardware", "Laptop CPU (Apple M5); no GPU needed"],
], widths=[1.7, 4.8])

para("Choosing C on validation: C = 1, 3, 10 and 30 gave validation macro F1 of "
     + ", ".join(f"{100 * r.macro_f1:.2f}" for r in search.itertuples()) + " %; C = 3 was best. "
     "Each feature group alone reaches a validation macro F1 of "
     + ", ".join(f"{r.features} {100 * r.macro_f1:.1f} %" for r in groups.itertuples()) +
     ", so colour (54 numbers) is the most useful single group.")

# ---------- 5. Method 2 ----------
heading("5. Method 2: Small CNN Trained from Scratch", level=1)
heading("a. Introduction", level=2)
para("Method 2 is a convolutional neural network that learns its own features from the 18,900 training "
     "images, starting from random weights and using no outside data. It answers the question whether "
     "features learned from EuroSAT alone beat the hand-designed ones of Method 1. The design is a small "
     "VGG-style network [8]: stacks of 3 × 3 convolutions, batch normalisation [9] after every "
     "convolution, and global average pooling [10] instead of large fully connected layers, which keeps "
     "the model at 1.18 M parameters.")
caption("Table 5. Method 2 architecture (output shapes for one 64 × 64 image)")
table([
    ["Block", "Layers", "Output"],
    ["Input", "RGB patch, normalised", "3 × 64 × 64"],
    ["1", "2 × (Conv 3×3 → BatchNorm → ReLU), MaxPool 2×2", "32 × 32 × 32"],
    ["2", "2 × (Conv 3×3 → BatchNorm → ReLU), MaxPool 2×2", "64 × 16 × 16"],
    ["3", "2 × (Conv 3×3 → BatchNorm → ReLU), MaxPool 2×2", "128 × 8 × 8"],
    ["4", "2 × (Conv 3×3 → BatchNorm → ReLU), MaxPool 2×2", "256 × 4 × 4"],
    ["Head", "Global average pooling → Dropout 0.3 → Linear(256, 10)", "10"],
], widths=[0.8, 4.2, 1.5])
para("Why this design: two stacked 3 × 3 convolutions see a 5 × 5 neighbourhood with fewer weights than "
     "one 5 × 5 convolution; batch normalisation lets a network trained from scratch use a high learning "
     "rate; global average pooling keeps the parameter count low, which matters with only 18,900 training "
     "images.")
figure(RES + "method2_training_curves.png", 6.3,
       "Figure 4. Method 2 training loss and validation accuracy / macro F1 per epoch.")
heading("b. Implementation details", level=2)
caption("Table 6. Method 2 implementation details")
table([
    ["Item", "Setting"],
    ["Code", "03_method2_small_cnn.ipynb; shared training loop in train_utils.py (PyTorch 2.15)"],
    ["Input / preprocessing", "64 × 64, no resizing; per-channel mean and std computed on the training split only"],
    ["Augmentation", "random horizontal flip + random rotation by 0/90/180/270°, applied per batch on the GPU "
                     "(top-down images have no ‘up’, so these 8 symmetries create realistic new views)"],
    ["Loss", "cross-entropy"],
    ["Optimiser", "AdamW, learning rate 1e-3, weight decay 1e-4"],
    ["Schedule", "cosine decay from 1e-3 to 0 over 30 epochs"],
    ["Batch size / epochs", "128 / 30"],
    ["Model selection", f"epoch with the best validation macro F1 (epoch {m2['best_epoch']}); test split used once"],
    ["Parameters", f"{m2['n_parameters']:,}"],
    ["Hardware / time", f"Apple M5 laptop GPU (PyTorch MPS), {m2['train_seconds'] / 60:.0f} min of training"],
    ["Random seed", "42"],
], widths=[1.7, 4.8])

# ---------- 6. Method 3 ----------
heading("6. Method 3: Transfer Learning with a Pre-trained ResNet-18", level=1)
heading("a. Introduction", level=2)
para("Method 3 starts from a ResNet-18 [7] that has already learned general visual features (edges, "
     "textures, shapes) from the 1.28 million ImageNet photos. Its final 1000-class layer is replaced by "
     "a new Linear(512, 10) layer and all 11.2 M weights are fine-tuned on EuroSAT. The pre-trained "
     "weights are torchvision's ResNet18_Weights.IMAGENET1K_V1 [11]; the fine-tuning code started from "
     "the official PyTorch transfer-learning tutorial [12] and was changed as described below.")
para("Two design decisions are worth explaining. Input size: ResNet-18 shrinks its input 32 times, so a "
     "64 × 64 patch would leave only a 2 × 2 feature map, and ImageNet features were learned on objects at "
     "a larger scale. I therefore resize the patches to 128 × 128. My midterm plan said 224 × 224; I chose "
     "128 because it needs about 3× less computation and the model was trained on a laptop. Learning "
     "rates: the pre-trained layers get a small learning rate (1e-4) so that useful ImageNet features "
     "are not destroyed in the first steps, while the new, randomly initialised head gets 1e-3.")
heading("b. Implementation details", level=2)
caption("Table 7. Method 3 implementation details")
table([
    ["Item", "Setting"],
    ["Code", "04_method3_resnet18.ipynb; shared training loop in train_utils.py"],
    ["Model", "torchvision ResNet-18, ImageNet weights, fc replaced by Linear(512, 10)"],
    ["Input / preprocessing", "bilinear resize 64 → 128 px; ImageNet mean/std normalisation"],
    ["Augmentation", "same flips and 90° rotations as Method 2"],
    ["Loss", "cross-entropy"],
    ["Optimiser", "AdamW, weight decay 1e-4; lr 1e-4 for pre-trained layers, 1e-3 for the new head"],
    ["Schedule", "cosine decay over 12 epochs"],
    ["Batch size / epochs", "128 / 12"],
    ["Model selection", f"epoch with the best validation macro F1 (epoch {m3['best_epoch']}); test split used once"],
    ["Parameters", f"{m3['n_parameters']:,} (all trained)"],
    ["Hardware / time", f"Apple M5 laptop GPU (MPS), {m3['train_seconds'] / 60:.0f} min of training"],
    ["Comparison run", "frozen backbone, only the new head trained (8 epochs, Adam, lr 1e-3)"],
], widths=[1.7, 4.8])
figure(RES + "method3_training_curves.png", 6.3,
       "Figure 5. Method 3 training loss and validation accuracy / macro F1 per epoch.")
caption("Table 8. Frozen backbone vs. full fine-tuning (validation split)")
table([["Variant", "Trained parameters", "Best val. accuracy (%)", "Best val. macro F1 (%)"]] +
      [[r["variant"], f"{int(r['trained parameters']):,}", pct(r["best val accuracy"]), pct(r["best val macro F1"])]
       for _, r in probe.iterrows()], widths=[2.6, 1.3, 1.3, 1.3])
para(f"Training only the new head on top of frozen ImageNet features reaches just "
     f"{pct(probe.iloc[0]['best val accuracy'])} % validation accuracy, worse than the small CNN of "
     f"Method 2. Fine-tuning every layer raises this to {pct(probe.iloc[1]['best val accuracy'])} %: the "
     f"ImageNet features are a good starting point but must adapt to top-down satellite views.")

# ---------- 7. Results ----------
heading("7. Results of the Three Methods", level=1)
para("All three methods were trained on the same 18,900 training images, tuned on the same 4,050 "
     "validation images, and evaluated once on the same 4,050 test images. The numbers are read by this "
     "report script from the results/ files that the notebooks write.")
caption("Table 9. Test results of the three methods (4,050 images, %). Higher is better; best in bold.")
table([["Method", "Accuracy", "Macro Precision", "Macro Recall", "Macro F1"],
       ["Method 1: HOG + LBP + colour, RBF SVM", pct(m1["accuracy"]), pct(m1["macro_precision"]), pct(m1["macro_recall"]), pct(m1["macro_f1"])],
       ["Method 2: small CNN from scratch", pct(m2["accuracy"]), pct(m2["macro_precision"]), pct(m2["macro_recall"]), pct(m2["macro_f1"])],
       ["Method 3: ResNet-18, fine-tuned", pct(m3["accuracy"]), pct(m3["macro_precision"]), pct(m3["macro_recall"]), pct(m3["macro_f1"])]],
      widths=[2.5, 1.0, 1.0, 1.0, 1.0], bold_last=True)
figure(RES + "comparison_metrics.png", 6.3, "Figure 6. The four test metrics of the three methods.")
figure(RES + "comparison_per_class_f1.png", 5.6, "Figure 7. Per-class F1 on the test split.")
caption("Table 10. Per-class F1 on the test split (%)")
table([["Class", "Method 1", "Method 2", "Method 3"]] +
      [[c] + [f"{100 * v:.1f}" for v in pc.loc[c]] for c in pc.index], widths=[2.2, 1.2, 1.2, 1.2])
caption("Table 11. Size and cost (one run each on an Apple M5 laptop; indicative, not a controlled benchmark)")
table([["Method", "Model size", "Training time", "Prediction per image", "Device"],
       ["Method 1", f"{m1['n_support_vectors']:,} support vectors × 1,828 features", f"{m1['train_seconds']:.0f} s", f"{m1['predict_ms_per_image']:.2f} ms", "CPU"],
       ["Method 2", f"{m2['n_parameters']:,} parameters", f"{m2['train_seconds'] / 60:.1f} min", f"{m2['predict_ms_per_image']:.2f} ms", "GPU (MPS)"],
       ["Method 3", f"{m3['n_parameters']:,} parameters", f"{m3['train_seconds'] / 60:.1f} min", f"{m3['predict_ms_per_image']:.2f} ms", "GPU (MPS)"]],
      widths=[0.9, 2.4, 1.0, 1.2, 1.0])
figure(RES + "method3_confusion_matrix.png", 4.6,
       "Figure 8. Method 3 (best method) test confusion matrix. Numbers are image counts.")

# ---------- 8. Comparison ----------
heading("8. Comparison and Analysis", level=1)
para("Ranking from best to worst (by macro F1; all four metrics give the same order):", bold=True)
bullet(f"accuracy {pct(m3['accuracy'])} %, macro F1 {pct(m3['macro_f1'])} %. Pre-trained features plus "
       f"fine-tuning: it starts from generic edge and texture detectors learned on 1.28 M photos and adapts "
       f"them, so it needs few epochs (96.2 % validation accuracy after one epoch) and is best or tied on "
       f"every class except Highway, with the clearest gains on the hardest classes (PermanentCrop "
       f"95.4 → 97.4, HerbaceousVegetation 96.5 → 97.9, Pasture 97.0 → 97.8 F1 compared with Method 2).",
       "1. Method 3 (ResNet-18, fine-tuned): ")
bullet(f"accuracy {pct(m2['accuracy'])} %, macro F1 {pct(m2['macro_f1'])} %. Only "
       f"{100 * (m3['macro_f1'] - m2['macro_f1']):.2f} points of macro F1 behind Method 3 (25 more test "
       f"images wrong) with one tenth of the parameters and about 4× faster prediction. For a 10-class "
       f"problem with 1,400–2,100 training images per class, learning features from scratch is already "
       f"enough to capture texture and layout.", "2. Method 2 (small CNN): ")
bullet(f"accuracy {pct(m1['accuracy'])} %, macro F1 {pct(m1['macro_f1'])} %, about 13 points behind. Its "
       f"features are fixed statistics: they say how much green or how many vertical edges a patch has, but "
       f"not how they are arranged. The largest gaps to Method 2 are exactly on classes defined by spatial "
       f"layout: Highway (+23 F1 points), PermanentCrop (+26) and River (+17). 77 % of the training images "
       f"become support vectors, which shows how much the classes overlap in this feature space.",
       "3. Method 1 (hand-crafted features + SVM): ")
para("Two further observations. First, all methods find the same classes hard (PermanentCrop, "
     "HerbaceousVegetation, Pasture, AnnualCrop) and the same classes easy (Forest, SeaLake, Residential), "
     "so the difficulty comes from the data, not from one model. Second, precision and recall are balanced "
     "for every method (differences below 0.3 points), so no method buys its score by over-predicting one "
     "class. The gap between Methods 2 and 3 is small and comes from a single run with one seed; Section "
     "9c discusses why it should not be over-interpreted.")

# ---------- 9. Reflection ----------
heading("9. Reflection", level=1)
heading("a. Manual examination of failure cases (best method: Method 3)", level=2)
para(f"Method 3 misclassifies {n_wrong} of the 4,050 test images. Notebook 05 draws 15 of them at random "
     f"(seed 0), shown in Figure 9 with the true class, the predicted class and the model's confidence. "
     f"I looked at each image myself; Table 12 describes what went wrong. Figure 10 adds the ten most "
     f"confident mistakes.")
figure(RES + "best_method_error_sample.png", 6.5,
       "Figure 9. Fifteen random test images that Method 3 got wrong (true class, prediction, confidence).")
caption("Table 12. What went wrong in each of the 15 examined cases")
table([["#", "True → predicted (conf.)", "What I see", "Pattern"]] + [
    [str(i + 1), f"{e.true_name} → {e.pred_name} ({e.confidence:.2f})", desc, pat]
    for i, (e, (desc, pat)) in enumerate(zip(errs.itertuples(), ERROR_NOTES))],
    widths=[0.3, 2.0, 3.2, 1.0], font=8.5)
para("The 15 cases fall into three failure patterns:", bold=True)
bullet("PermanentCrop (orchards, vineyards) is confused with AnnualCrop and HerbaceousVegetation. What "
       "makes an orchard an orchard is rows of trees a few metres apart, which is finer than one 10 m "
       "pixel; at this resolution an orchard parcel, a crop field and a patch of scrub can have the same "
       "colour and the same patchwork of parcels. This is also the most frequent confusion over all "
       "56 errors (PermanentCrop → HerbaceousVegetation 7, PermanentCrop → AnnualCrop 6).",
       "Pattern A, crop vs. crop vs. vegetation (8 of 15: #1–3, 6–8, 11, 12). ")
bullet("Uniform dark-green patches without structure, labelled Pasture or HerbaceousVegetation and "
       "predicted as Forest, AnnualCrop or HerbaceousVegetation (or the other way round). Pasture is "
       "defined by its use (grazing), not by something visible from above, so these labels are hard even "
       "for a person looking at the image.",
       "Pattern B, featureless green patches (6 of 15: #4, 5, 10, 13–15). ")
bullet("A residential area with several large flat-roofed buildings predicted as Industrial. The patch "
       "contains both land uses. Among the most confident mistakes (Figure 10) there are more of these "
       "borderline cases: a very wide river predicted as SeaLake with confidence 1.00, and a light-grey "
       "patch labelled SeaLake predicted as River.",
       "Pattern C, mixed or ambiguous scenes (1 of 15: #9). ")
para(f"Confidence is a useful but imperfect warning: the mean confidence is {conf_wrong:.2f} on wrong "
     f"predictions and {conf_right:.2f} on correct ones, yet several mistakes are made with confidence "
     f"above 0.99. Some of these may be label noise rather than model errors, since each EuroSAT patch "
     f"carries a single label even when it shows more than one land use.")
figure(RES + "best_method_confident_errors.png", 6.5,
       "Figure 10. The ten test images that Method 3 got wrong with the highest confidence.")

heading("b. Something I tried that did not work", level=2)
para(f"I expected random flips and 90° rotations to help Method 2, because a satellite patch has no "
     f"‘up’ and a rotated field is still a field. To check this, I trained the same network with the "
     f"same seed and schedule without augmentation. It did not help: the best validation accuracy was "
     f"{pct(aug.iloc[1]['best val accuracy'])} % without augmentation and "
     f"{pct(aug.iloc[0]['best val accuracy'])} % with it (macro F1 {pct(aug.iloc[1]['best val macro F1'])} "
     f"vs. {pct(aug.iloc[0]['best val macro F1'])} %), a difference of about 7 validation images. "
     f"Augmentation did keep the training loss higher ({aug.iloc[0]['final train loss']:.3f} vs. "
     f"{aug.iloc[1]['final train loss']:.3f} after 30 epochs), so the network memorised less, but that did "
     f"not turn into better validation scores.")
para("What I learned: a choice that is ‘obviously good’ still has to be tested. EuroSAT already contains "
     "fields, rivers and roads in every orientation, so the network sees that variety without help, and "
     "with 18,900 images and 30 epochs overfitting was not the bottleneck. A second thing that did not "
     "work as expected was the frozen ResNet-18 (Table 8): ImageNet features used as they are reach only "
     "about 91 %, so transfer learning only pays off when the backbone is fine-tuned.")

heading("c. A condition under which my conclusion might not hold", level=2)
para("My conclusion is that fine-tuned ResNet-18 > small CNN > hand-crafted SVM. The second step of this "
     "ranking rests on a small gap, and several conditions could change it:")
bullet("Method 3 beats Method 2 by 0.65 points of macro F1, which is 25 test images. Every method was "
       "trained once, with seed 42, on one split. Another seed or split could shrink or even reverse this "
       "gap; only the large gap to Method 1 is clearly beyond such noise.", "One seed, one split. ")
bullet("Training, validation and test images all come from the same Sentinel-2 product over Europe. On "
       "images from other continents, seasons or sensors I would expect the from-scratch CNN to suffer "
       "more than the ImageNet-pre-trained model, whose features come from far more diverse data.",
       "Same-source test data. ")
bullet("With only a few hundred labelled images instead of 18,900, Method 2 would have much less to learn "
       "from, and I expect the advantage of pre-training to grow considerably.", "Plenty of labels. ")
bullet("With all 13 Sentinel-2 bands instead of RGB, simple spectral features (for example vegetation "
       "indices from near-infrared) could make Method 1 much more competitive on the vegetation classes.",
       "RGB only. ")

# ---------- 10. Future work ----------
heading("10. Future Work", level=1)
bullet("Run each method with at least five seeds and report mean and standard deviation, to test whether "
       "the 0.65-point lead of Method 3 over Method 2 is real.", "Repeated runs. ")
bullet("Most remaining errors are between vegetation types (Section 9a). Near-infrared and red-edge bands "
       "separate crops, grassland and forest far better than RGB; the next step is to adapt the first "
       "convolution of both CNNs to the 13-band EuroSAT version.", "All 13 spectral bands. ")
bullet("Train with 1 %, 10 % and 100 % of the labels to measure when pre-training matters most, which "
       "is the practical question for new regions with few labels.", "Fewer labels. ")
bullet("The robustness test (bonus item 5) showed that all models fail under noise and blur. Next steps are "
       "training with noise and blur augmentation, and testing on another land-use dataset with overlapping "
       "classes to measure how well the models generalise beyond EuroSAT.",
       "Robustness and cross-dataset tests. ")
bullet("Many confident errors are mixed patches. Multi-label annotations or soft labels would describe "
       "these patches better than a single class.", "Mixed patches. ")

# ---------- 11. Disclosure ----------
heading("11. Source and AI Disclosure", level=1)
caption("Table 13. External sources and AI tools used in this project")
table([
    ["Source / tool", "Used for", "What I changed or added myself"],
    ["EuroSAT dataset and paper [1], Zenodo record 7711810",
     "The data; class definitions; how the labels were made",
     "Dataset used as-is (no images changed); a stratified 70/15/15 split was added (Section 2c)"],
    ["HOG [4] and LBP [5] as implemented in scikit-image; SVM [6] and metrics in scikit-learn",
     "Method 1 features and classifier; metrics for all methods",
     "Chose to combine HOG, LBP and colour features, their parameters, and tuning C on the validation split"],
    ["PyTorch and torchvision; ResNet-18 [7] with ImageNet weights [11]",
     "Methods 2 and 3",
     "Method 2 architecture; 128 px input, separate learning rates and schedules for Method 3; "
     "frozen-backbone and augmentation comparisons"],
    ["PyTorch transfer-learning tutorial [12]; PyTorch optimisation tutorial (training loop pattern)",
     "Starting point for Method 3 and for the training loop in train_utils.py",
     "10-class head, input resizing, model selection on validation macro F1, GPU augmentation"],
    ["NumPy, pandas, Pillow, Matplotlib, Jupyter, python-docx, reportlab", "Data handling, plots, notebooks, this report", "—"],
    ["Claude (Anthropic), model Claude Opus 5.5, via the Claude Code desktop app",
     "Suggested the dataset; drafted common.py, train_utils.py, all notebooks, the README, the slides and a "
     "first draft of this report; ran the notebooks and created the commits at my request",
     "I approved the dataset and the three methods, reviewed the code, results and report, and decided "
     "what to keep. Code drafted by the AI is marked with comments in the notebooks, common.py and "
     "train_utils.py. The failure-case descriptions were checked against the images."],
], widths=[1.9, 2.3, 2.3], font=9)
para("Cases where the AI output was wrong:", bold=True)
bullet("The AI-generated notebooks for Methods 2 and 3 were executed with the default ‘python3’ Jupyter "
       "kernel, which pointed to a different Python installation without PyTorch. The first run of "
       "Method 2 stopped immediately with ModuleNotFoundError: No module named 'torch'. I saw it in the "
       "run log and re-ran the notebooks with the project's own kernel (the one using the project's "
       "virtual environment), after which they ran from top to bottom.", "Wrong environment. ")
bullet("In the first draft of train_utils.py the learning rate was logged after scheduler.step(), so the "
       "training history recorded the next epoch's learning rate instead of the one actually used. This "
       "was found by reading the draft before training and fixed by storing the learning rate at the "
       "start of each epoch.", "Wrong value logged. ")
bullet(AI_ERROR_CASE, "Midterm stage. ")


ABLATION_TEXT = ("Colour is the most important design choice: removing it costs about 8 points of validation macro F1, "
    "and removing LBP costs about 2.6 points. Removing HOG does the opposite: macro F1 rises by 4.7 points to "
    "90.42 % with only 64 of the 1,828 dimensions, and training takes 3 s instead of about 5 minutes. This confirms "
    "the hypothesis of my midterm report: after standardisation HOG makes up 96 % of the dimensions and dominates "
    "the RBF kernel's distance, drowning out the more useful colour and texture information. So the Method 1 in the "
    "main comparison is not the best possible hand-crafted baseline. A colour + LBP SVM would still be 7–8 points "
    "below the two CNNs on the validation split (97.5 % and 98.9 % macro F1), so the ranking does not change. "
    "I report this as a finding instead of replacing Method 1 after the main comparison was done.")
ROBUST_TEXT = ("Brightness and occlusion separate the methods clearly. Method 3 loses only 6.2 and 7.7 points of macro F1, "
    "Method 2 loses 27.5 and 30.6, and Method 1 loses 9.8 and 61.1. Occlusion hurts Method 1 most because the grey "
    "square changes the colour histograms that it relies on most (see the ablation), while the CNNs still use the "
    "86 % of the image that is visible. Brightness hurts the from-scratch CNN most: Method 2 has only "
    "seen EuroSAT's exposure range, while ResNet-18 was pre-trained on photos with very varied exposure, and "
    "the hue histogram of Method 1 barely changes when all pixels are scaled. Noise and "
    "blur break all three models (macro F1 3–11 % under noise, 15–41 % under blur): at 64 × 64 px with 10 m pixels, "
    "a 1.5 px blur removes the fine texture that all methods depend on, and noise with a standard deviation of 0.08 "
    "is large compared with the subtle differences between vegetation classes. Method 3 is the best under every "
    "corruption, while Methods 1 and 2 swap places under brightness and blur. None of the models was trained with "
    "noise or blur augmentation; adding it is the obvious next step.")
EFF_TEXT = ("Method 2 is by far the cheapest: a 4.5 MB file and 1.2 ms per image on the CPU, about 8× faster than Method 3 "
    "and 15× faster than Method 1, for 0.65 points less macro F1 than Method 3. Method 3 is about 10× larger (42.7 MB) "
    "and 8× slower than Method 2 because it has 11.2 M parameters and works on 128 × 128 inputs. Method 1 is the worst "
    "trade-off: its model is 14,505 stored training feature vectors (204 MB, larger than the ResNet), and every "
    "prediction must first compute HOG and LBP features and then compare the image with all support vectors "
    "(17.3 ms per image), while being 13 points less accurate. The CNNs' peak memory includes the PyTorch runtime and is dominated by "
    "the activations of a batch of 256 images, so it would be much lower with smaller batches. Trade-off: to label a "
    "large image archive, Method 2 gives nearly the best accuracy at the lowest cost; Method 3 is worth its extra "
    "cost when robustness matters (bonus item 5). (Table 11 timed the CNNs on the GPU, so its times differ.)")
# ---------- References ----------
heading("References", level=1)
for ref in [
    "[1] P. Helber, B. Bischke, A. Dengel, D. Borth. “EuroSAT: A Novel Dataset and Deep Learning Benchmark "
    "for Land Use and Land Cover Classification.” IEEE JSTARS, 12(7):2217–2226, 2019.",
    "[2] P. Helber et al. “Introducing EuroSAT: A Novel Dataset and Deep Learning Benchmark for Land Use "
    "and Land Cover Classification.” IGARSS 2018.",
    "[3] EuroSAT RGB download: https://zenodo.org/records/7711810 ; project page: https://github.com/phelber/EuroSAT",
    "[4] N. Dalal, B. Triggs. “Histograms of Oriented Gradients for Human Detection.” CVPR 2005.",
    "[5] T. Ojala, M. Pietikäinen, T. Mäenpää. “Multiresolution Gray-Scale and Rotation Invariant Texture "
    "Classification with Local Binary Patterns.” IEEE TPAMI, 24(7):971–987, 2002.",
    "[6] C. Cortes, V. Vapnik. “Support-Vector Networks.” Machine Learning, 20:273–297, 1995.",
    "[7] K. He, X. Zhang, S. Ren, J. Sun. “Deep Residual Learning for Image Recognition.” CVPR 2016.",

    "[8] K. Simonyan, A. Zisserman. “Very Deep Convolutional Networks for Large-Scale Image Recognition.” ICLR 2015.",
    "[9] S. Ioffe, C. Szegedy. “Batch Normalization: Accelerating Deep Network Training by Reducing Internal "
    "Covariate Shift.” ICML 2015.",
    "[10] M. Lin, Q. Chen, S. Yan. “Network In Network.” ICLR 2014.",
    "[11] torchvision ResNet-18 ImageNet weights (ResNet18_Weights.IMAGENET1K_V1): "
    "https://pytorch.org/vision/stable/models/resnet.html",
    "[12] PyTorch transfer-learning tutorial: https://pytorch.org/tutorials/beginner/transfer_learning_tutorial.html",
]:
    para(ref, size=10)

# ---------- 12. Bonus ----------
abl = pd.read_csv(RES + "bonus_ablation_method1_val.csv")
rob = pd.read_csv(RES + "bonus_robustness_test.csv")
eff = pd.read_csv(RES + "bonus_efficiency.csv")
rf1 = rob.pivot(index="corruption", columns="method", values="macro_f1") * 100
CORR_ORDER = ["clean", "Gaussian noise", "Gaussian blur", "Brightness x1.5", "Occlusion 24x24"]
rf1 = rf1.loc[CORR_ORDER]
heading("12. Bonus Claims", level=1)
para("I claim three bonus items (5 points each). All of them reuse the trained models and the fixed split; "
     "their code and saved outputs are in the repository.")
bullet("Ablation study — removing HOG from Method 1 raises validation macro F1 by 4.7 points; colour is the most useful feature group.", "Item (6) ")
bullet("Robustness test — four corruptions; Method 3 degrades least, and noise and blur break all three methods.", "Item (5) ")
bullet("Efficiency analysis — Method 2 is the cheapest (4.5 MB, 1.2 ms per image on CPU) at 0.65 points below Method 3.", "Item (7) ")

heading("Bonus item (6): Ablation study", level=2)
para("Evidence: 06_bonus_ablation_method1.ipynb, results/bonus_ablation_method1_val.csv. In Method 1 I "
     "removed each of its three feature groups (HOG, LBP, colour) one at a time and kept everything else "
     "fixed (StandardScaler, RBF SVM, C = 3, same split). Settings are compared on the validation split.")
caption("Table 14. Method 1 ablation (validation split)")
table([["Setting", "Dims", "Accuracy (%)", "Macro F1 (%)", "Change in macro F1 (points)"]] +
      [[r.setting, str(r.dims), pct(r.accuracy), pct(r.macro_f1),
        "—" if i == 0 else f"{r._8:+.2f}"] for i, r in enumerate(abl.itertuples())],
      widths=[2.3, 0.7, 1.1, 1.1, 1.3])
para(ABLATION_TEXT)

heading("Bonus item (5): Robustness test", level=2)
para("Evidence: 07_bonus_robustness_efficiency.ipynb (Sections 1–2), results/bonus_robustness_test.csv. The "
     "4,050 test images were corrupted in four ways: additive Gaussian noise (standard deviation 0.08 of the "
     "intensity range), Gaussian blur (radius 1.5 px), brightness × 1.5 (over-exposure, clipped) and a grey "
     "24 × 24 px occluding square at a random position. The same corrupted images were given to all three "
     "trained models; nothing was retrained.")
figure(RES + "bonus_corruption_examples.png", 6.0, "Figure 11. Two test images under each corruption.")
caption("Table 15. Test macro F1 (%) on clean and corrupted images; change from clean in brackets")
table([["Test images", "Method 1", "Method 2", "Method 3"]] +
      [[c] + [f"{rf1.loc[c, m]:.2f}" + ("" if c == "clean" else f" ({rf1.loc[c, m] - rf1.loc['clean', m]:+.1f})")
              for m in ["Method 1", "Method 2", "Method 3"]] for c in CORR_ORDER],
      widths=[1.8, 1.5, 1.5, 1.5])
para(ROBUST_TEXT)

heading("Bonus item (7): Efficiency analysis", level=2)
para("Evidence: 07_bonus_robustness_efficiency.ipynb (Section 3), bonus_efficiency_probe.py, "
     "results/bonus_efficiency.csv. Each method was measured in its own fresh Python process on the same CPU "
     "(Apple M5, all cores), predicting all 4,050 test images: model size on disk, CPU inference time per "
     "image (for Method 1 including feature extraction) and the peak resident memory of the process.")
caption("Table 16. Size, CPU inference time and peak memory, with test macro F1")
table([["Method", "Model size", "File size (MB)", "CPU time / image (ms)", "Peak memory (MB)", "Macro F1 (%)"]] +
      [[f"Method {i + 1}", r["parameters / size"], f"{r.model_file_mb:.1f}", f"{r.cpu_ms_per_image:.2f}",
        f"{r.peak_memory_mb_during_inference:.0f}", f"{r['test macro F1 (%)']:.2f}"] for i, r in eff.iterrows()],
      widths=[0.8, 1.7, 0.9, 1.1, 1.0, 0.9])
para(EFF_TEXT)



os.makedirs("reports/final", exist_ok=True)
doc.save("reports/final/Final_Report.docx")


def footer(canvas, d):
    canvas.saveState()
    canvas.setFont("Arial", 8.5)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(letter[0] / 2, 0.5 * inch, f"Page {d.page}")
    canvas.restoreState()


def keep_headings(items):
    """Glue each heading (and any heading right after it) to the first block that follows."""
    out, buf = [], []
    for it in items:
        is_head = isinstance(it, Paragraph) and it.style.name in ("h1", "h2")
        if is_head:
            buf.append(it)
        elif buf:
            inner = it._content if isinstance(it, KeepTogether) else [it]   # flatten: nested KeepTogether breaks pages
            out.append(KeepTogether(buf + list(inner)))
            buf = []
        else:
            out.append(it)
    return out + buf


story = keep_headings(story)
SimpleDocTemplate("reports/final/Final_Report.pdf", pagesize=letter, leftMargin=inch, rightMargin=inch,
                  topMargin=0.85 * inch, bottomMargin=0.85 * inch, title="Final Report — EuroSAT",
                  author="").build(story, onFirstPage=footer, onLaterPages=footer)
print("saved")
