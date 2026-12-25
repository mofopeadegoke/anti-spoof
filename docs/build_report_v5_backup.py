"""Fills the IJPRAI Word template (docs/template_converted.docx, converted from docs/template.dot)
with the project report -> docs/report.docx.  Uses the template's own styles.

Run:  .venv-gpu\\Scripts\\python docs/build_report.py
"""
import copy
import re
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FIG, OUT = DOCS / "figures", ROOT / "outputs"
TEXT_W = 5.0  # inches of text width in the template

doc = docx.Document(DOCS / "template_converted.docx")
P0 = doc.paragraphs
PROTO = {"h1_nonum": copy.deepcopy(P0[71]._p), "ref": copy.deepcopy(P0[98]._p)}

# ---------------- references (numbered in order of first citation) ----------------
REFS = {
    "iso": "ISO/IEC 30107-3:2017, Information technology - Biometric presentation attack detection - Part 3: Testing and reporting (International Organization for Standardization, Geneva, 2017).",
    "ojala": "T. Ojala, M. Pietik\u00e4inen and T. M\u00e4enp\u00e4\u00e4, Multiresolution gray-scale and rotation invariant texture classification with local binary patterns, IEEE Trans. Pattern Anal. Mach. Intell. 24(7) (2002) 971\u2013987.",
    "maatta": "J. M\u00e4\u00e4tt\u00e4, A. Hadid and M. Pietik\u00e4inen, Face spoofing detection from single images using micro-texture analysis, in Proc. Int. Joint Conf. Biometrics (IJCB) (IEEE, Washington DC, 2011), pp. 1\u20137.",
    "chingovska": "I. Chingovska, A. Anjos and S. Marcel, On the effectiveness of local binary patterns in face anti-spoofing, in Proc. Int. Conf. Biometrics Special Interest Group (BIOSIG) (IEEE, Darmstadt, 2012), pp. 1\u20137.",
    "boulk15": "Z. Boulkenafet, J. Komulainen and A. Hadid, Face anti-spoofing based on color texture analysis, in Proc. IEEE Int. Conf. Image Processing (ICIP) (IEEE, Quebec City, 2015), pp. 2636\u20132640.",
    "boulk16": "Z. Boulkenafet, J. Komulainen and A. Hadid, Face spoofing detection using colour texture analysis, IEEE Trans. Inf. Forensics Secur. 11(8) (2016) 1818\u20131830.",
    "lpq": "V. Ojansivu and J. Heikkil\u00e4, Blur insensitive texture classification using local phase quantization, in Image and Signal Processing (ICISP 2008), Lecture Notes in Computer Science, Vol. 5099 (Springer, Berlin, 2008), pp. 236\u2013243.",
    "cdcn": "Z. Yu, C. Zhao, Z. Wang, Y. Qin, Z. Su, X. Li, F. Zhou and G. Zhao, Searching central difference convolutional networks for face anti-spoofing, in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR) (IEEE, 2020), pp. 5295\u20135305.",
    "pixbis": "A. George and S. Marcel, Deep pixel-wise binary supervision for face presentation attack detection, in Proc. Int. Conf. Biometrics (ICB) (IEEE, Crete, 2019), pp. 1\u20138.",
    "celeba": "Y. Zhang, Z. Yin, Y. Li, G. Yin, J. Yan, J. Shao and Z. Liu, CelebA-Spoof: Large-scale face anti-spoofing dataset with rich annotations, in Computer Vision \u2013 ECCV 2020, Lecture Notes in Computer Science, Vol. 12357 (Springer, Cham, 2020), pp. 70\u201385.",
    "mobilenet": "A. Howard, M. Sandler, G. Chu, L.-C. Chen, B. Chen, M. Tan, W. Wang, Y. Zhu, R. Pang, V. Vasudevan, Q. V. Le and H. Adam, Searching for MobileNetV3, in Proc. IEEE/CVF Int. Conf. Computer Vision (ICCV) (IEEE, Seoul, 2019), pp. 1314\u20131324.",
    "survey": "Z. Yu, Y. Qin, X. Li, C. Zhao, Z. Lei and G. Zhao, Deep learning for face anti-spoofing: A survey, IEEE Trans. Pattern Anal. Mach. Intell. 45(5) (2023) 5609\u20135631.",
    "survey_rgb": "Z. Ming, M. Visani, M. M. Luqman and J.-C. Burie, A survey on anti-spoofing methods for facial recognition with RGB cameras of generic consumer devices, J. Imaging 6(12) (2020) 139.",
    "ssan": "Y. Sun, Y. Liu, X. Liu, Y. Li and W.-S. Chu, Rethinking domain generalization for face anti-spoofing: Separability and alignment, in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR) (IEEE, Vancouver, 2023), pp. 24563\u201324574.",
    "flip": "K. Srivatsan, M. Naseer and K. Nandakumar, FLIP: Cross-domain face anti-spoofing with language guidance, in Proc. IEEE/CVF Int. Conf. Computer Vision (ICCV) (IEEE, Paris, 2023), pp. 19685\u201319696.",
    "shortcut": "R. Geirhos, J.-H. Jacobsen, C. Michaelis, R. Zemel, W. Brendel, M. Bethge and F. A. Wichmann, Shortcut learning in deep neural networks, Nat. Mach. Intell. 2(11) (2020) 665\u2013673.",
    "nuaa": "X. Tan, Y. Li, J. Liu and L. Jiang, Face liveness detection from a single image with sparse low rank bilinear discriminative model, in Computer Vision \u2013 ECCV 2010, Lecture Notes in Computer Science, Vol. 6316 (Springer, Berlin, 2010), pp. 504\u2013517.",
    "lcc": "D. Timoshenko, K. Simonchik, V. Shutov, P. Zhelezneva and V. Grishkin, Large crowdcollected facial anti-spoofing dataset, in Proc. Computer Science and Information Technologies (CSIT) (IEEE, Yerevan, 2019), pp. 123\u2013126.",
    "yunet": "W. Wu, H. Peng and S. Yu, YuNet: A tiny millisecond-level face detector, Mach. Intell. Res. 20(5) (2023) 656\u2013665.",
    "svm": "C. Cortes and V. Vapnik, Support-vector networks, Mach. Learn. 20(3) (1995) 273\u2013297.",
    "platt": "J. C. Platt, Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods, in Advances in Large Margin Classifiers, eds. A. J. Smola, P. Bartlett, B. Sch\u00f6lkopf and D. Schuurmans (MIT Press, Cambridge, Massachusetts, 2000), pp. 61\u201374.",
    "imagenet": "J. Deng, W. Dong, R. Socher, L.-J. Li, K. Li and L. Fei-Fei, ImageNet: A large-scale hierarchical image database, in Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR) (IEEE, Miami, 2009), pp. 248\u2013255.",
    "adamw": "I. Loshchilov and F. Hutter, Decoupled weight decay regularization, in Proc. Int. Conf. Learning Representations (ICLR) (New Orleans, 2019).",
    "oulu": "Z. Boulkenafet, J. Komulainen, L. Li, X. Feng and A. Hadid, OULU-NPU: A mobile face presentation attack database with real-world variations, in Proc. IEEE Int. Conf. Automatic Face and Gesture Recognition (FG) (IEEE, Washington DC, 2017), pp. 612\u2013618.",
    "sklearn": "F. Pedregosa et al., Scikit-learn: Machine learning in Python, J. Mach. Learn. Res. 12 (2011) 2825\u20132830.",
    "skimage": "S. van der Walt, J. L. Sch\u00f6nberger, J. Nunez-Iglesias, F. Boulogne, J. D. Warner, N. Yager, E. Gouillart, T. Yu and the scikit-image contributors, scikit-image: Image processing in Python, PeerJ 2 (2014) e453.",
    "pytorch": "A. Paszke et al., PyTorch: An imperative style, high-performance deep learning library, in Advances in Neural Information Processing Systems 32 (NeurIPS) (Curran Associates, Vancouver, 2019), pp. 8024\u20138035.",
    "lbptop": "G. Zhao and M. Pietik\u00e4inen, Dynamic texture recognition using local binary patterns with an application to facial expressions, IEEE Trans. Pattern Anal. Mach. Intell. 29(6) (2007) 915\u2013928.",
}
ORDER = []


def cite(keys):
    nums = []
    for k in keys.split(","):
        k = k.strip()
        assert k in REFS, k
        if k not in ORDER:
            ORDER.append(k)
        nums.append(ORDER.index(k) + 1)
    nums = sorted(nums)
    out, i = [], 0
    while i < len(nums):          # 3,4,5 -> 3-5
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"{nums[i]}\u2013{nums[j]}" if j - i >= 2 else ",".join(map(str, nums[i:j + 1])))
        i = j + 1
    return ",".join(out)


# ---------------- body helpers ----------------
body = doc.element.body
for child in list(body):
    if child.tag != qn("w:sectPr"):
        body.remove(child)
last_kind = None
TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\]|\^\^.+?\^\^|__.+?__)")


def add_runs(p, text, size=None):
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("[["):
            r = p.add_run(cite(part[2:-2])); r.font.superscript = True
        elif part.startswith("^^"):
            r = p.add_run(part[2:-2]); r.font.superscript = True
        elif part.startswith("__"):
            r = p.add_run(part[2:-2]); r.font.subscript = True
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
    return p


def para(text, style=None):
    """Body paragraph: flush after a heading/figure/table, indented otherwise (template rule)."""
    global last_kind
    if style is None:
        style = "Text" if last_kind in (None, "heading", "figure", "table", "list", "eq") else "Text Indent"
    p = doc.add_paragraph(style=style)
    add_runs(p, text)
    last_kind = "text"
    return p


def h1(t):
    global last_kind
    doc.add_paragraph(t, style="Heading 1").paragraph_format.keep_with_next = True; last_kind = "heading"


def h2(t):
    global last_kind
    doc.add_paragraph(t, style="Heading 2").paragraph_format.keep_with_next = True; last_kind = "heading"


def h3(t):
    global last_kind
    doc.add_paragraph(t, style="Heading 3").paragraph_format.keep_with_next = True; last_kind = "heading"


def h1_nonum(t):
    global last_kind
    el = copy.deepcopy(PROTO["h1_nonum"])
    for r in el.findall(qn("w:r")):
        el.remove(r)
    body.insert(len(body) - 1, el)
    p = doc.paragraphs[-1]
    p.add_run(t)
    last_kind = "heading"


def appendix(t, level=1):
    global last_kind
    doc.add_paragraph(t, style=f"Appendix {level}"); last_kind = "heading"


def bullets(items, style="List"):
    global last_kind
    for it in items:
        add_runs(doc.add_paragraph(style=style), it)
    last_kind = "list"


def equation(expr, num):
    global last_kind
    p = doc.add_paragraph(style="Equation")
    add_runs(p, f"\t{expr}\t({num})")
    last_kind = "eq"


FIG_N, TAB_N = [0], [0]


def figure(path, caption, width=TEXT_W):
    global last_kind
    FIG_N[0] += 1
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    # the template's "Figure Caption" style is a fixed-position frame, so use the caption font settings directly
    c = doc.add_paragraph(style="Table Caption")
    add_runs(c, f"Fig.\u00a0{FIG_N[0]}.\u2002{caption}")
    c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if len(caption) > 110 else WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_before = Pt(4)
    c.paragraph_format.space_after = Pt(12)
    last_kind = "figure"
    return FIG_N[0]


def set_cell_border(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, sz in edges.items():
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), "000000")
        b.append(e)


def table(caption, header, rows, widths=None, bold_rows=(), align=None):
    """Booktabs-style table in the template's 8 pt 'Table' style, caption above."""
    global last_kind
    TAB_N[0] += 1
    c = doc.add_paragraph(style="Table Caption")
    add_runs(c, f"Table\u00a0{TAB_N[0]}.\u2002{caption}")
    c.paragraph_format.keep_with_next = True
    n = len(header)
    widths = widths or [TEXT_W / n] * n
    t = doc.add_table(rows=1 + len(rows), cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate([header] + rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Inches(widths[j])
            p = cell.paragraphs[0]
            p.style = doc.styles["Table"]
            a = (align or ["l"] + ["c"] * (n - 1))[j]
            p.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER,
                           "r": WD_ALIGN_PARAGRAPH.RIGHT}[a]
            add_runs(p, str(val))
            if i == 0 or i in [b + 1 for b in bold_rows]:
                for r in p.runs:
                    r.bold = True
            if i == 0:
                set_cell_border(cell, top=8, bottom=4)
            if i == len(rows):
                set_cell_border(cell, bottom=8)
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit"); trPr.append(cant)
    sp = doc.add_paragraph(style="Text")
    sp.paragraph_format.space_after = Pt(2)
    last_kind = "table"
    return TAB_N[0]


def note(text):
    """Small note under a table."""
    global last_kind
    p = doc.add_paragraph(style="Table Caption")
    add_runs(p, text)
    last_kind = "table"


# ---------------- headers ----------------
RUNNING_HEAD = "Face Anti-Spoofing with Colour Texture and CNNs"
AUTHOR_HEAD = "D. M. Adegoke"
sec = doc.sections[0]


def replace_in_runs(p, old_sub, new_text):
    for r in p.runs:
        if old_sub in r.text:
            r.text = ("\t" if r.text.startswith("\t") else "") + new_text
            return True
    return False


for p in sec.header.paragraphs:
    replace_in_runs(p, "Instructions for Typing Manuscripts", RUNNING_HEAD)
for p in sec.even_page_header.paragraphs:
    replace_in_runs(p, "Author", AUTHOR_HEAD)
fp = sec.first_page_header.paragraphs
for p, new in zip(fp, ["Computer Vision \u2013 Course Project Report", "December 2026", "Student number 22606647"]):
    for r in list(p._p):
        if r.tag in (qn("w:r"), qn("w:fldSimple"), qn("w:hyperlink")):
            p._p.remove(r)
    p.add_run(new)

# =====================================================================================
# TITLE, AUTHOR, ABSTRACT
# =====================================================================================
t = doc.add_paragraph(style="Journal Title")
t.add_run("Face Anti-Spoofing with Colour Texture Descriptors and a Lightweight CNN:")
t.add_run().add_break()
t.add_run("From a Hidden Dataset Shortcut to a Working Webcam Demo")
doc.add_paragraph("DANIEL MOFOPEFOLUWA ADEGOKE", style="Author")
doc.add_paragraph("Computer Vision course project (student number 22606647)\n[Department, University, City, Country]",
                  style="Affiliation")

abstract = ("Face recognition systems can be fooled by a printed photo or a face shown on a phone screen. This project "
            "builds a software-only check that labels a face as real (live) or spoof using an ordinary webcam. Three "
            "models are compared: a grey-scale Local Binary Pattern (LBP) baseline with a support vector machine (SVM); "
            "a colour texture model that fuses LBP and Local Phase Quantization (LPQ) features from the YCbCr and HSV "
            "colour spaces; and a fine-tuned MobileNetV3 convolutional neural network (CNN). The first models scored up "
            "to 96% accuracy on CelebA-Spoof yet called the author\u2019s real face a spoof. We traced this to dataset "
            "shortcuts (JPEG quality and lighting), removed the first with JPEG normalisation, and reduced the second by "
            "training on a webcam-weighted mix of CelebA-Spoof, NUAA and LCC-FASD. With 128\u00d7128 faces, two LBP radii "
            "and score fusion with blur-robust LPQ, the colour model reaches half total error rates of 25.3%, 5.4% and "
            "12.7% on the three test sets and gets 9 of 11 webcam clips right; the CNN reaches 12.0%, 6.7% and 8.8%. A "
            "Gradio app runs all models live on a CPU.")
doc.add_paragraph(abstract, style="keywords")
k = doc.add_paragraph(style="keywords")
k.add_run("Keywords").italic = True
k.add_run(": Face anti-spoofing; presentation attack detection; local binary patterns; local phase quantization; "
          "colour texture; MobileNetV3; shortcut learning; domain shift.")

# =====================================================================================
# 1. INTRODUCTION
# =====================================================================================
h1("Introduction")
para("Face recognition is now used to unlock phones, record attendance and check identities. Its weak point is "
     "simple: a camera cannot easily tell a real face from a **picture of a face**. Anyone who holds up a printed "
     "photo, plays a video of the person on a phone, or wears a paper or 3D mask is attempting a *presentation "
     "attack*, also called a *spoof*.[[iso]] A face anti-spoofing (FAS) system, also called presentation attack "
     "detection (PAD), sits in front of the recogniser and answers one question: *is this a live face?*")
para("Hardware solutions (depth cameras, infrared, 3D sensors) work well but cost money and are not available on every "
     "laptop. This project follows the proposal and builds a **software-only** check that works with a normal RGB "
     "webcam. The core idea comes from texture analysis: printed paper, screens and masks have a different fine "
     "texture from real skin, and Local Binary Patterns (LBP) are a cheap and well-studied way to describe that "
     "texture.[[ojala,maatta,chingovska]] Colour helps further, because prints and screens distort skin colour in "
     "ways that are easier to see in the YCbCr and HSV colour spaces than in grey-scale.[[boulk15,boulk16]]")
para("The objectives from the proposal were:")
bullets(["build a classifier that labels a face image as real or spoof (prints and screen replays);",
         "compare grey-scale LBP with colour LBP (YCbCr and HSV);",
         "find out which attack types are hardest to detect;",
         "show a live webcam demo of the final system."], style="NList")
para("During the project two things were added. First, a deep-learning comparison: a pretrained MobileNetV3 CNN "
     "fine-tuned for the same task. Second, after the first webcam tests failed, a large part of the work became an "
     "investigation into *why* models that scored well on the dataset did not work on a real webcam, and how to fix "
     "it. That investigation turned out to be the most interesting result of the project.")
para("The main contributions are:")
bullets(["a complete pipeline (face crop \u2192 preprocessing \u2192 features \u2192 classifier \u2192 decision) with **one shared "
         "code module** used by training, evaluation and the live app, so the app processes faces exactly like "
         "training did;",
         "the discovery and removal of a **JPEG-compression shortcut** in the CelebA-Spoof subset that had inflated the "
         "first results (colour LBP: 6.8% \u2192 25.1% error after the fix, which is the honest figure);",
         "an analysis of **lighting and resolution shortcuts**, a small recorded **webcam test set**, and a clear rule "
         "for accepting changes (they must help both the dataset test set and the webcam test);",
         "a **webcam-weighted multi-dataset** training mix (CelebA-Spoof, NUAA, LCC-FASD), larger 128\u00d7128 faces "
         "with two LBP radii, and **score fusion of colour LBP with blur-robust LPQ**, which raised the webcam AUC of "
         "the colour model from 0.59 to about 0.90;",
         "a CNN retrained on the same mix on a local laptop GPU, and a Gradio web app with a live webcam demo."])
para("Section 2 reviews related work. Section 3 describes the datasets and the problems we found in them. Section 4 "
     "explains the methods. Section 5 tells the development story version by version, including the experiments that "
     "did not work. Section 6 gives the results, Section 7 discusses them, Section 8 describes the app, and Sections 9 "
     "and 10 cover limitations, future work and conclusions.")

# =====================================================================================
# 2. RELATED WORK
# =====================================================================================
h1("Background and Related Work")
h2("Presentation attacks and how they are measured")
para("The standard ISO/IEC 30107-3 defines presentation attacks and reports errors as APCER (attacks wrongly "
     "accepted) and BPCER (genuine users wrongly rejected).[[iso]] Most FAS papers, and this report, use the older "
     "but equivalent names **FAR** (false acceptance rate: spoofs accepted as live) and **FRR** (false rejection "
     "rate: live faces rejected), and their average, the **half total error rate (HTER)**. The common attacks are "
     "print attacks (photo, poster, A4 paper), replay attacks (a video or photo on a phone, tablet or monitor) and "
     "mask attacks (paper or 3D masks).")
h2("Texture-based methods")
para("LBP was introduced by Ojala *et al.* as a simple, illumination-tolerant texture descriptor.[[ojala]] M\u00e4\u00e4tt\u00e4 "
     "*et al.* showed that micro-texture from LBP separates real faces from prints,[[maatta]] and Chingovska *et al.* "
     "studied LBP on the Replay-Attack database.[[chingovska]] Boulkenafet, Komulainen and Hadid moved LBP from grey "
     "to colour.[[boulk15,boulk16]] On Replay-Attack they reported an HTER of 15.6% for grey-scale LBP against 2.9% "
     "for LBP on YCbCr+HSV, and an HTER of about 20.6% when training on CASIA-FASD and testing on Replay-Attack. "
     "Their main argument is that the colour (chrominance) channels hold spoof cues that the brightness channel hides. "
     "They also used two further descriptors: CoALBP, which records which LBP codes appear next to each other, and "
     "LPQ, a descriptor that is insensitive to blur.[[boulk16,lpq]] Our main model follows this line of work.")
h2("Deep-learning methods")
para("CNNs dominate recent FAS research. Central Difference Convolution (CDCN) builds an LBP-like \u201cdifference to "
     "the neighbours\u201d operation into the convolution and reports an ACER of 0.2% on OULU-NPU Protocol 1.[[cdcn,oulu]] "
     "DeepPixBiS supervises every patch of the face instead of only the whole image and reports 0.42% on the same "
     "protocol.[[pixbis]] The CelebA-Spoof paper adds auxiliary labels (spoof type, illumination) to help a network "
     "learn the right cues.[[celeba]] For a CPU-friendly comparison we use MobileNetV3, a small network designed for "
     "mobile devices.[[mobilenet]]")
h2("The generalisation problem")
para("The surveys agree on one point: models that are almost perfect *within* one dataset often fail on another "
     "dataset or a new camera.[[survey,survey_rgb]] One survey notes that hand-crafted methods trained on "
     "Replay-Attack and tested on CASIA-FASD reach at best about 30% HTER.[[survey_rgb]] Domain-generalisation "
     "methods train on several datasets and try to ignore what differs between them;[[ssan]] newer work uses large "
     "vision-language models such as CLIP.[[flip]] A related idea from machine learning is **shortcut learning**: a "
     "model learns an easy cue that happens to separate the training classes (for example, image compression) "
     "instead of the cue we care about.[[shortcut]] Both ideas turned out to be central to this project.")

# =====================================================================================
# 3. DATA
# =====================================================================================
h1("Data")
para("Four sources of data were used. Three are public research datasets; the fourth is a small set of webcam clips "
     "recorded for testing only. Every public dataset is licensed for non-commercial research, so **no dataset image "
     "is shown in this report, committed to version control or uploaded** with the app.")
h2("CelebA-Spoof (subset)")
para("CelebA-Spoof contains over 600,000 images of 10,177 people with 10 attack types and rich labels.[[celeba]] We "
     "used a subset of its official *intra-test* split: about 16,000 training images (8,000 live and 800 of each of the "
     "10 spoof types) and 4,000 test images (2,000 live and 200 per type). Test subjects never appear in training. Each "
     "label is a list of 44 numbers; index 40 holds the spoof type (0 = live; 1 photo, 2 poster, 3 A4; 4 face mask, "
     "5 upper-body mask, 6 region mask; 7 PC, 8 tablet (pad), 9 phone; 10 3D mask). Only labels whose image exists "
     "on disk are kept. Each image comes with a face box given for a 224\u00d7224 version of the image, so the box is "
     "scaled to the real image size; this was checked visually on 22 sample crops before any features were "
     "extracted.")
h2("Hidden shortcuts in the CelebA-Spoof subset")
para("Three properties of the subset let a model separate live from spoof faces without looking at the face texture "
     "at all (Table 1). They were found while debugging the live demo (Section 5) and shaped the rest of the project.")
table("Shortcuts found in the CelebA-Spoof subset.",
      ["Property", "Live images", "Spoof images", "Effect on a model"],
      [["JPEG quality (300 + 300 checked)", "about 75 (web photos)", "about 95 (fresh photos)",
        "\u201cheavily compressed = real\u201d; webcam frames look spoof-like"],
       ["Illumination label (index 41)", "always 0 (well lit)",
        "normal 4,721; strong 1,562; back 909; dark 808 (train)", "\u201cdark or backlit = spoof\u201d"],
       ["Face crop width (median, 10\u201390%)", "121 px (71\u2013223)", "185 px (112\u2013289)",
        "face size carries label information"],
       ["Chroma subsampling", "4:2:0", "4:2:0", "none (hypothesis rejected)"]],
      widths=[1.35, 1.05, 1.3, 1.3], align=["l", "c", "c", "l"])
h2("NUAA Photograph Imposter Database")
para("NUAA was recorded with ordinary webcams in offices, over several sessions and lighting conditions.[[nuaa]] It "
     "has 5,105 real frames and 7,509 printed-photo frames (640\u00d7480, colour) of 15 people. Its weakness is that "
     "it has only 15 people and only print attacks. The split shipped with the Kaggle copy puts people 1\u20139 in both "
     "train and test, so we ignored it and **split by person**: people 1\u201310 for training and people 11\u201316 as a "
     "test set of new people. The face detector found a face in 300 of 300 random frames.")
h2("LCC-FASD")
para("LCC-FASD is a crowd-collected dataset with many people and about 130 recording devices or sources.[[lcc]] Its "
     "real faces are mostly selfie and webcam-style videos (homes, cars, outdoors) and its spoofs are mostly **videos "
     "replayed on phone and monitor screens** and filmed with another device, which is exactly the attack used in our "
     "webcam test. It is very imbalanced: 1,942 real and 16,885 spoof images (1,553 and 13,508 in the official training "
     "list). The images are pre-cropped faces of 300\u2013650 px. In the official lists, 12 of the 25 people in the test "
     "list also appear in training, so its test score is slightly optimistic; about 6,700 files have no person ID and "
     "are treated as their own group.")
h2("Webcam test set")
para("To measure what the dataset test sets cannot, a recording tool (src/record_webcam.py) was written. It uses the "
     "same webcam component and face detector as the app, waits a few seconds so the person can get ready, warns when "
     "more than one face is visible, and saves 30 frames per clip as **lossless PNG**. PNG matters: re-saving one "
     "webcam frame as a quality-95 JPEG changed the colour-LBP score from 0.65 to 0.28, so compression would have "
     "distorted the test. The final set has **11 clips (270 frames with a face: 142 real and 128 spoof)**: six clips "
     "of the author\u2019s real face (good room light, a dim backlit classroom, a dark room, a moving and blurry clip and "
     "two normal clips) and five clips of a phone showing a face (three of the author, two of another person, in "
     "normal and dark conditions). Five further clips were excluded for documented reasons: in one the detector picked "
     "the real face behind the phone, in one the phone was too far away for any face to be found, one showed no phone "
     "face, and two were 1-frame clips caused by a recorder bug that was then fixed. The webcam clips are **never used "
     "for training or for choosing thresholds**.")
h2("Final training mix and test sets")
para("The final models are trained on a mix weighted towards webcam-style data: per class, **40% LCC-FASD, 35% NUAA "
     "and 25% CelebA-Spoof**, with real and spoof faces in equal numbers and the CelebA-Spoof spoofs spread evenly over "
     "the 10 types. The size is set by the smallest pool, all 1,553 real LCC-FASD training faces = 40%, giving 3,882 "
     "faces per class. Twenty LCC-FASD images in which no face was found were dropped. Table 2 and Fig. 1 show the result.")
table("Final training mix and test sets (faces after face detection).",
      ["Dataset", "Train real", "Train spoof", "Test real", "Test spoof", "Test set used"],
      [["CelebA-Spoof", "970", "970", "2,000", "2,000", "official test split"],
       ["NUAA", "1,359", "1,359", "1,911", "1,974", "people 11\u201316"],
       ["LCC-FASD", "1,548", "1,538", "387", "3,331", "official test list"],
       ["Total", "3,877", "3,867", "4,298", "7,305", ""]],
      widths=[0.95, 0.7, 0.75, 0.7, 0.75, 1.15], bold_rows=(3,))
figure(FIG / "datasets.png", "Composition of the final training mix (left) and the three test sets (right).")

# =====================================================================================
# 4. METHODS
# =====================================================================================
h1("Methods")
h2("Overview")
para("Figure 2 shows the full pipeline. Every image or webcam frame goes through the same steps: find and crop the "
     "face, resize it, normalise its JPEG compression, compute features, and apply a classifier with a fixed decision "
     "threshold. All of these steps live in shared modules (src/features.py, src/cnn.py and src/texture_models.py) that "
     "are imported by the training scripts, the evaluation script and the app, which guarantees that the app sees "
     "faces exactly as training did.")
figure(FIG / "pipeline.png", "The anti-spoofing pipeline. Three models share the same face crop and JPEG step: Gray "
       "LBP + SVM (baseline), Colour LBP + LPQ (two SVMs whose probabilities are averaged) and a fine-tuned "
       "MobileNetV3 CNN.")
h2("Face detection and cropping")
para("Dataset images from CelebA-Spoof use their own face boxes (scaled from 224\u00d7224 and clamped to the image). "
     "NUAA, LCC-FASD, webcam frames and uploaded photos have no boxes, so the YuNet face detector[[yunet]] from OpenCV "
     "is used (the older OpenCV DNN face model suggested in the brief cannot be read by OpenCV 5; a Haar cascade is the "
     "fallback). The detector draws a slightly different box from the dataset\u2019s, so a small correction was measured "
     "on 400 CelebA-Spoof images: the box centre moves by (\u22120.8%, \u22121.9%) of the box size and its width and height "
     "are scaled by 0.947 and 1.055. Only the largest face in a frame is used.")
h2("JPEG normalisation")
para("To remove the compression shortcut of Table 1, every face is **re-saved as a JPEG after resizing**, so all faces "
     "carry the same kind of compression. Training images get a random quality between 40 and 80 (a new draw every "
     "time for the CNN), so quality carries no label information; test images and the app use a fixed quality of 60.")
h2("Local Binary Patterns")
para("For every pixel *g*__c__ with *P* neighbours *g*__p__ sampled on a circle of radius *R*, LBP compares each "
     "neighbour with the centre and reads the results as a binary number:[[ojala]]")
equation("LBP__P,R__(x__c__) = \u03a3__p=0..P\u22121__ s(g__p__ \u2212 g__c__) \u00b7 2^^p^^,   s(z) = 1 if z \u2265 0, else 0", 1)
para("With *P* = 8, each pixel gets an 8-bit code that describes the small structure around it (Fig. 3). If the ring "
     "of bits switches between 0 and 1 at most twice, the pattern is called *uniform*: flat areas, spots, edges, "
     "corners and line ends. There are 58 uniform patterns for *P* = 8; all other (noisy) patterns share one extra "
     "bin. We use scikit-image\u2019s non-rotation-invariant uniform mapping (\u201cnri_uniform\u201d),[[skimage]] so each "
     "channel gives a **59-bin histogram**, normalised to sum to 1. Neighbours on the diagonals fall between pixels and "
     "are interpolated; scikit-image starts at the right-hand neighbour and goes anticlockwise.")
figure(FIG / "lbp_lpq.png", "How an LBP code is formed from a 3\u00d73 patch, and what the codes describe. LPQ instead "
       "uses the signs of a local Fourier transform, which blur does not change.")
para("The final models use a **128\u00d7128** face (the brief specified 64\u00d764) and LBP at **two radii, R = 1 and R = 2**, because at 64\u00d764 the fine screen and print patterns (moir\u00e9, "
     "pixel grid) mostly disappear. Grey LBP therefore has 2 \u00d7 59 = **118** values. Colour LBP computes the same on "
     "each of the six channels Y, Cr, Cb (YCbCr) and H, S, V (HSV): 6 \u00d7 2 \u00d7 59 = **708** values. YCbCr and HSV "
     "separate brightness from colour, which is why colour cues from prints and screens are easier to see there than in "
     "RGB, where all three channels mix brightness and colour.[[boulk16]]")
h2("Local Phase Quantization")
para("LPQ describes texture through the *phase* of the local Fourier transform.[[lpq]] For each pixel *x*, the "
     "short-term Fourier transform of its 7\u00d77 neighbourhood *N*__x__ is computed at four low frequencies "
     "*u*__1__ = (a, 0), *u*__2__ = (0, a), *u*__3__ = (a, a), *u*__4__ = (a, \u2212a), with a = 1/7:")
equation("F(u, x) = \u03a3__y\u2208N__x____ f(x \u2212 y) \u00b7 e^^\u2212j2\u03c0 u\u00b7y^^", 2)
para("The real and imaginary parts of the four values give eight numbers; their signs give eight bits and a code from "
     "0 to 255:")
equation("LPQ(x) = \u03a3__i=1..8__ q__i__(x) \u00b7 2^^i\u22121^^,   q__i__(x) = 1 if the i-th part > 0, else 0", 3)
para("A typical blur is a symmetric low-pass filter: it lowers the strength of these slow waves but does not move "
     "them, so their phase (and therefore the code) stays the same. That is why LPQ was chosen for soft webcam images. "
     "We checked this on a real webcam face: blurring it changed the LBP histogram by 59% (half the L1 distance) but "
     "the LPQ histogram by only 17%. Colour LPQ uses a 256-bin histogram on each of the six channels: **1,536** values.")
h2("Support vector machines and thresholds")
para("Each feature set is classified by an SVM with an RBF kernel[[svm]] after standardising every feature "
     "(scikit-learn pipeline: StandardScaler, then SVC).[[sklearn]] Probabilities come from Platt scaling.[[platt]] A "
     "small grid search over C \u2208 {1, 10, 100} and \u03b3 \u2208 {\u201cscale\u201d, 0.01} is run with three folds that are "
     "**grouped by person** (StratifiedGroupKFold), so that the same person never appears in both the fitting and the "
     "checking part of a fold; the score is ROC AUC. The decision threshold is then chosen on cross-validated "
     "probabilities of the *training* data at the **equal-error point**, where FAR = FRR, and applied unchanged to "
     "every test set:")
equation("\u03c4 = argmin__t__ | FAR__cv__(t) \u2212 FRR__cv__(t) |,   predict SPOOF if P(spoof) \u2265 \u03c4", 4)
h2("Score fusion")
para("The main model, **Colour LBP + LPQ**, has two SVMs: one on colour LBP and one on colour LPQ. For each face, the "
     "two spoof probabilities are averaged and compared with one threshold, chosen on the averaged cross-validated "
     "training probabilities (same folds):")
equation("P__fusion__(spoof) = \u00bd [ P__LBP__(spoof) + P__LPQ__(spoof) ]", 5)
para("The alternative, joining the 708 and 1,536 numbers into one long vector for a single SVM (*feature fusion*), "
     "was tested and was worse on the webcam clips (7 of 11 right, 63% of real frames rejected), probably because "
     "the larger LPQ vector drowns out LBP. With score fusion each part gets an equal vote.")
h2("CNN")
para("The CNN is MobileNetV3-Large[[mobilenet]] with ImageNet weights,[[imagenet]] its last layer replaced by a "
     "two-class output (live, spoof). It uses the same face crop as the LBP models, resized to 224\u00d7224 RGB and "
     "JPEG-normalised, with ImageNet normalisation. Training augmentation is a random horizontal flip, a small random "
     "resized crop (scale 0.85\u20131.0) and slight brightness and contrast jitter (\u00b115%), followed by the random JPEG "
     "step. **No hue or saturation jitter** is used, because colour cues matter for spoof detection. Training uses "
     "cross-entropy, AdamW[[adamw]] (learning rate 10^^\u22124^^, weight decay 10^^\u22124^^), a cosine schedule, batch 64, 8 "
     "epochs and mixed precision, in PyTorch.[[pytorch]] Ten per cent of the training *people* are held out as a "
     "validation set; the epoch with the lowest validation HTER is kept, and the threshold is set at the validation "
     "equal-error point. Early versions were trained on CelebA-Spoof in Google Colab (T4 GPU); the final version was "
     "trained on the webcam-weighted mix on the author\u2019s laptop GPU (NVIDIA RTX 5060 Laptop, 8 GB), in about four "
     "minutes.")
h2("Evaluation metrics")
para("Live is the genuine class and spoof the positive class. With *N*__s__ spoof and *N*__l__ live test faces:")
equation("FAR = (spoofs accepted as live) / N__s__,   FRR = (live faces rejected) / N__l__", 6)
equation("HTER = (FAR + FRR) / 2,   Accuracy = (correct decisions) / (N__s__ + N__l__)", 7)
para("The ROC curve plots the share of live faces accepted against FAR for every possible threshold; its area (AUC) "
     "measures how well the scores *rank* real above spoof, independent of the threshold (0.5 = guessing, 1.0 = "
     "perfect). For the webcam clips we report per-frame FRR and FAR and a **clip verdict**: the clip\u2019s average "
     "P(spoof) compared with the threshold, which mimics the 10-frame smoothing of the live demo. We also report the "
     "FAR for each attack type and the average time per face on the CPU.")
h2("Implementation")
para("Everything is written in Python 3.10 with OpenCV 5.1, scikit-image 0.25, scikit-learn 1.7.2, PyTorch 2.14.1 "
     "and Gradio 6. LBP training and the app run on a laptop CPU (24 logical cores); the CNN trains on the GPU in a "
     "separate Python environment with the CUDA build of PyTorch. Table 3 lists the main scripts. Random seeds are "
     "fixed to 42 throughout.")
table("Main scripts of the project.",
      ["Script", "What it does"],
      [["src/make_subset.py", "lists the CelebA-Spoof images that exist on disk (data/subset.csv)"],
       ["src/make_mix.py", "builds the 40/35/25 training mix and the three test lists (data/mix.csv)"],
       ["src/features.py", "crop, face detector, JPEG step, LBP and LPQ (shared with the app)"],
       ["src/extract_features.py", "computes and caches all features (about 2.5 minutes on 24 cores)"],
       ["src/train.py", "grid search, cross-validated thresholds, final SVMs, fusion threshold"],
       ["src/cnn.py, src/train_cnn.py", "CNN model code (shared) and local GPU training"],
       ["src/texture_models.py", "loads and scores the texture models (shared with the app)"],
       ["src/evaluate.py", "metrics, ROC curves and per-attack tables on the three test sets"],
       ["src/record_webcam.py, src/eval_webcam.py", "record webcam test clips; score every model on them"],
       ["app.py", "Gradio web app: live webcam, image upload and results tabs"]],
      widths=[1.9, 3.1], align=["l", "l"])

# =====================================================================================
# 5. DEVELOPMENT STORY
# =====================================================================================
h1("Development History: Versions and Experiments")
para("The project followed the order of work in the brief: build the subset, check the crops, extract features, "
     "train the SVMs, train the CNN, evaluate, build the app and deploy. Testing the app with a real webcam exposed "
     "problems that sent the work back to the data and the features several times. Table 4 and Fig. 4 summarise the versions; "
     "every version\u2019s models and outputs were kept in backup folders (v1\u2013v3) so results could be compared.")
table("Model versions. HTER is on the CelebA-Spoof test set; clips are out of 11 webcam clips.",
      ["Version", "Main change", "Gray", "Colour", "CNN", "Webcam clips (G/C/CNN)"],
      [["v1", "baseline as in the brief (64\u00d764, CelebA only)", "28.7%", "6.8%", "4.1%", "real face always SPOOF"],
       ["v2", "JPEG normalisation (shortcut removed)", "35.6%", "25.1%", "8.5%", "5 / 4 / 6"],
       ["v3", "+1 lighting-augmented copy of every image", "34.9%", "27.4%", "8.5%", "6 / 7 / 6"],
       ["v4", "3-dataset mix, 128\u00d7128, R=1,2, colour LBP+LPQ fusion", "35.7%", "25.3%", "8.5%", "6 / 9 / 6"],
       ["v5", "CNN retrained on the 3-dataset mix (local GPU)", "35.7%", "25.3%", "12.0%", "6 / 9 / 7"]],
      widths=[0.45, 2.0, 0.5, 0.55, 0.5, 1.0], align=["l", "l", "c", "c", "c", "c"])
figure(FIG / "version_history.png", "Left: CelebA-Spoof test error by version (the v1 numbers were inflated by the "
       "JPEG shortcut). Right: webcam clips classified correctly. The colour model improves from 4 to 9 of 11 clips.")
h2("Version 1: good numbers, failed demo")
para("The first models looked excellent on the CelebA-Spoof test set: Gray LBP 71.4% accuracy (HTER 28.7%), Colour "
     "LBP 93.3% (HTER 6.8%, AUC 0.982) and the CNN 95.9% (HTER 4.1%, AUC 0.996). Colour clearly beat grey, as the "
     "proposal expected. But the first live webcam test called the author\u2019s real face a spoof with almost 100% "
     "confidence in every model.")
h2("Finding the JPEG shortcut (version 2)")
para("Following a systematic debugging process, webcam frames were saved from the app and checked step by step. "
     "The frame format, colours, face box and crop all matched training, so the code was not the problem. Looking at "
     "the files instead revealed that every live image in the subset was a JPEG saved at about quality 75 and every "
     "spoof at about quality 95 (300 of each checked, no overlap). The models had learned \u201cheavily compressed = "
     "real\u201d. Table 5 shows the proof: simply re-saving an image as a lower-quality JPEG flipped the decision.")
table("Evidence for the JPEG shortcut (version 1 models).",
      ["Test", "Colour LBP", "CNN"],
      [["webcam face crops as recorded: P(spoof)", "0.98", "1.00"],
       ["the same crops re-saved as quality-60 JPEG: P(spoof)", "0.00 (REAL)", "0.13 (REAL)"],
       ["spoof test images as stored: % caught", "95%", "89%"],
       ["the same spoofs re-saved at quality 75: % caught", "25%", "38%"]],
      widths=[3.0, 1.0, 1.0])
para("The fix was the JPEG normalisation of Section 4.3. After it, re-saving a spoof no longer changed the result "
     "(colour LBP caught 64% vs 66%), and test errors rose to their honest level: Gray 35.6%, Colour 25.1%, CNN 8.5% "
     "HTER. In other words, much of the original 93% accuracy had been *JPEG detection*. The author\u2019s face was now "
     "classified REAL by colour LBP in good light.")
h2("Still failing in dim light")
para("In a dim, cool-lit, backlit classroom the real face was still called SPOOF (colour LBP 0.79\u20130.91, CNN "
     "0.99\u20131.00). Investigation showed the second shortcut of Table 1: in CelebA-Spoof *all* dark and backlit images are "
     "spoofs, and the live images are well-lit celebrity photos. A breakdown of the test set by illumination label "
     "(Table 6) shows how strongly the lighting of a spoof changes the result. Brightening the classroom frame (gamma) "
     "did not change the CNN; warming its colour flipped colour LBP to REAL (0.05), showing the colour model reacted to "
     "the colour of the light. A third suspicion, different chroma subsampling between classes, was tested and rejected "
     "(all checked images were 4:2:0).")
table("Version 2 errors on the CelebA-Spoof test set by illumination label (FRR for live, FAR for spoofs).",
      ["Group", "Gray LBP", "Colour LBP", "CNN"],
      [["live (FRR)", "27%", "20%", "2%"], ["spoof, normal light (FAR)", "47%", "30%", "16%"],
       ["spoof, strong light (FAR)", "46%", "27%", "8%"], ["spoof, back light (FAR)", "22%", "20%", "5%"],
       ["spoof, dark (FAR)", "26%", "42%", "26%"]],
      widths=[2.0, 1.0, 1.0, 1.0])
h2("Attempts that did not work")
para("Several reasonable ideas were tried and **rejected because they failed a simple rule: a change is kept only if "
     "it helps both the dataset test set and the webcam test**.")
bullets(["**Lighting augmentation of both classes (version 3).** One extra copy of every training image with random "
         "colour temperature, gamma, contrast, exposure, noise and blur (white balance alone did not help and was "
         "dropped, which also respects the no-hue-jitter rule). On a 4,000-image subset it looked promising (dim-light "
         "test HTER 43.4% \u2192 36.6%, classroom frames REAL), but the full retrain made the test set worse (colour "
         "HTER 25.1% \u2192 27.4%, FAR 29.9% \u2192 39.4%) and the classroom frames were still SPOOF (0.60).",
         "**Augmenting only the live images, and resolution normalisation** (resizing every face to 112 px first so "
         "face size carries no label). On a 4,000-image subset none passed the rule; for colour LBP the test HTER was "
         "28.4% (base), 31.5% (live-only augmentation), 28.3% (resolution) and 31.2% (both), with no consistent "
         "webcam gain.",
         "**Separate webcam thresholds.** Thresholds were tuned on some webcam clips and tested on held-out clips. "
         "It failed badly: a phone showing *another person\u2019s* photo scored lower than the author\u2019s real face "
         "(colour 0.36\u20130.38), so about half the spoofs were accepted (held-out HTER: Gray 60%, Colour 40%, CNN 36%). "
         "The thresholds were deleted. A threshold cannot fix a score that does not separate the classes."])
para("The lesson was that **the problem was the data and what the features could see, not the threshold**. "
     "CelebA-Spoof simply contains no ordinary webcam faces.")
h2("More data: NUAA and LCC-FASD")
para("Adding webcam-style data was tested with quick experiments (4,000 CelebA-Spoof images plus 1,000 real and "
     "1,000 spoof images per extra dataset, C = 1, \u03b3 = scale), evaluated on all three test sets and the webcam clips "
     "(Table 7).")
table("Quick experiment: adding datasets (64\u00d764 faces, colour LBP).",
      ["Training data", "CelebA HTER", "NUAA HTER", "LCC HTER", "Cam. real rej.", "Cam. phone acc.", "Cam. AUC"],
      [["CelebA only", "28.4%", "8.9%", "37.1%", "63%", "28%", "0.59"],
       ["+ NUAA", "28.0%", "4.8%", "38.3%", "56%", "30%", "0.68"],
       ["+ LCC-FASD", "29.0%", "38.3%", "21.2%", "55%", "38%", "0.59"],
       ["+ NUAA + LCC-FASD", "29.2%", "14.6%", "21.6%", "48%", "35%", "0.66"]],
      widths=[1.25, 0.65, 0.6, 0.6, 0.65, 0.65, 0.6])
para("Each dataset taught the model its own kind of image (NUAA error fell with NUAA data, LCC error with LCC data), "
     "but the webcam AUC stayed around 0.6, close to guessing. Gray LBP was not helped at all. The likely reason was "
     "the 64\u00d764 resize: the clues that give away a phone screen are smaller than a pixel at that size.")
h2("Seeing more detail: 128\u00d7128 faces and two radii")
para("The next experiment combined a **webcam-weighted ratio** (40% LCC-FASD, 35% NUAA, 25% CelebA-Spoof; 3,000 "
     "faces per class) with **larger faces and a second LBP radius** (Table 8). This gave the biggest single jump: "
     "the colour model\u2019s webcam AUC rose from 0.69 to 0.83, and 9 of 11 clips were right, including the classroom "
     "and the dark room that had always failed.")
table("Quick experiment: weighted mix, 64\u00d764 vs 128\u00d7128 faces.",
      ["Features", "Model", "CelebA", "NUAA", "LCC", "Cam. real rej.", "Cam. phone acc.", "Cam. AUC"],
      [["64px, R=1", "Gray", "41.9%", "34.5%", "28.0%", "61%", "40%", "0.51"],
       ["64px, R=1", "Colour", "32.1%", "16.0%", "17.9%", "53%", "25%", "0.69"],
       ["128px, R=1,2", "Gray", "36.3%", "20.0%", "24.4%", "65%", "25%", "0.65"],
       ["128px, R=1,2", "Colour", "30.4%", "5.2%", "15.1%", "32%", "22%", "0.83"]],
      widths=[0.8, 0.5, 0.55, 0.55, 0.55, 0.7, 0.75, 0.6], bold_rows=(3,))
h2("LPQ and score fusion")
para("LPQ was added because the remaining failures were soft, blurry webcam frames. On the same mix (Table 9), colour "
     "LPQ alone ranked real and spoof frames best (webcam AUC 0.92) and let no phone frame through, but at its "
     "training threshold it rejected 54% of real frames. Joining the features into one SVM was worse. **Averaging the "
     "two models\u2019 scores** gave the best balance: the lowest error on CelebA-Spoof and LCC-FASD, close to the best on NUAA, and 10 of 11 webcam clips. "
     "Figure 5 summarises the quick experiments.")
table("Quick experiment: LPQ and fusion (128\u00d7128 faces, weighted mix).",
      ["Model", "CelebA", "NUAA", "LCC", "Cam. real rej.", "Cam. phone acc.", "Cam. AUC", "Clips"],
      [["Colour LBP", "30.4%", "5.2%", "15.1%", "32%", "22%", "0.83", "9/11"],
       ["Colour LPQ", "29.1%", "7.8%", "15.5%", "54%", "0%", "0.92", "8/11"],
       ["Colour LBP+LPQ (one SVM)", "29.2%", "3.8%", "15.2%", "63%", "0%", "0.90", "7/11"],
       ["Gray LBP+LPQ (one SVM)", "34.4%", "19.8%", "20.2%", "55%", "33%", "0.68", "\u2013"],
       ["Colour LBP + LPQ, score fusion", "29.0%", "4.5%", "14.2%", "43%", "1.6%", "0.90", "10/11"]],
      widths=[1.45, 0.48, 0.45, 0.45, 0.62, 0.65, 0.5, 0.4], bold_rows=(4,))
figure(FIG / "experiments.png", "Webcam AUC of the colour model across the quick experiments. Larger faces with two "
       "LBP radii and the blur-robust LPQ descriptor gave the largest gains; adding data alone did not.")
h2("Final models (versions 4 and 5)")
para("The winning recipe was then built into the project: src/features.py was changed to 128\u00d7128 faces, radii 1 "
     "and 2 and LPQ (so the app changed automatically), the full webcam-weighted mix was extracted (7,744 training "
     "faces), and the three SVMs were trained with the full grid search in about 15 minutes. Finally, the CNN was "
     "retrained on the same mix. A separate Python environment with the CUDA build of PyTorch was set up on the "
     "laptop, which removed the need for Colab; after one crash caused by too many data-loading processes on Windows "
     "(each one loads its own copy of PyTorch and CUDA), training took 8 epochs and about four minutes.")

# =====================================================================================
# 6. RESULTS
# =====================================================================================
h1("Results")
h2("Test sets")
para("Table 10 gives the final results on the three test sets, which were never used for training or for choosing "
     "any threshold. Figure 6 compares the HTER of the three main models and Fig. 7 shows the ROC curves.")
rows = []
import pandas as pd  # noqa: E402
m = pd.read_csv(OUT / "metrics.csv")
short = {"CelebA-Spoof": "CelebA-Spoof", "NUAA (new people)": "NUAA", "LCC-FASD": "LCC-FASD"}
names = {"Gray LBP + SVM": "Gray LBP", "Color LBP + LPQ": "Colour LBP + LPQ", "CNN (MobileNetV3)": "CNN",
         "Color LBP only": "\u2003colour LBP only", "Color LPQ only": "\u2003colour LPQ only"}
for s in short:
    for mn in names:
        r = m[(m.test_set == s) & (m.model == mn)].iloc[0]
        rows.append([short[s] if mn == "Gray LBP + SVM" else "", names[mn], f"{r.Accuracy*100:.1f}%", f"{r.FAR*100:.1f}%",
                     f"{r.FRR*100:.1f}%", f"{r.HTER*100:.1f}%", f"{r.AUC:.3f}"])
table("Final results on the three test sets (lower FAR, FRR, HTER is better; higher accuracy and AUC is better).",
      ["Test set", "Model", "Accuracy", "FAR", "FRR", "HTER", "AUC"], rows,
      widths=[0.85, 1.35, 0.6, 0.55, 0.55, 0.55, 0.55], align=["l", "l", "c", "c", "c", "c", "c"])
figure(FIG / "final_hter.png", "HTER of the three main models on the three test sets.", width=4.6)
figure(OUT / "roc.png", "ROC curves of the three main models on each test set. Dots mark the operating point at each "
       "model\u2019s fixed threshold.")
para("**The colour texture model beats grey LBP everywhere**: 25.3% vs 35.7% HTER on CelebA-Spoof, 5.4% vs 18.7% on "
     "NUAA and 12.7% vs 24.0% on LCC-FASD. This confirms the proposal\u2019s main hypothesis and agrees with Boulkenafet "
     "*et al.*[[boulk16]] **The CNN is the most accurate model on CelebA-Spoof (12.0%) and LCC-FASD (8.8%)**, while "
     "the colour model is slightly better on NUAA (5.4% vs 6.7%), where the faces are real webcam frames. Compared "
     "with the CNN trained only on CelebA-Spoof, the new CNN is much better on NUAA (27.6% \u2192 6.7%; it no longer "
     "rejects 54% of real webcam faces) and LCC-FASD (19.5% \u2192 8.8%) but worse on CelebA-Spoof (8.5% \u2192 12.0%), "
     "because it saw about 1,700 instead of 16,000 CelebA-Spoof images.")
h2("Does fusion help?")
para("The two halves of the fusion model are also listed in Table 10. Fusion is better than both halves on "
     "CelebA-Spoof (25.3% vs 26.0% and 27.9%) and NUAA (5.4% vs 6.0% and 9.3%), and between them on LCC-FASD (12.7% vs "
     "13.6% and 17.0%). The same pattern appears in cross-validation on the training data (fusion 10.5% HTER, colour "
     "LBP 11.3%, colour LPQ 14.3%; Appendix C). The gain is modest on the test sets but consistent.")
h2("Attack types")
para("Table 11 and Fig. 8 give the FAR (spoofs accepted as live) per attack type at each model\u2019s fixed threshold.")
pa = pd.read_csv(OUT / "per_attack.csv")
rows = [[r.attack.replace("Color", "Colour"), str(int(r.n)), f"{r['Gray LBP + SVM']*100:.1f}%",
         f"{r['Color LBP + LPQ']*100:.1f}%", f"{r['CNN (MobileNetV3)']*100:.1f}%"] for _, r in pa.iterrows()]
table("FAR per attack type and group (lower is better). Types 1\u201310 are from the CelebA-Spoof test set.",
      ["Attack", "n", "Gray LBP", "Colour LBP + LPQ", "CNN"], rows, widths=[1.7, 0.5, 0.9, 1.0, 0.9],
      bold_rows=(10, 11, 12, 13))
figure(OUT / "per_attack.png", "FAR per CelebA-Spoof spoof type (left) and per attack group (right) for the three models.")
para("For the texture models, **prints (photo, poster, A4) are the hardest group** (colour 47% FAR) and posters are the "
     "single hardest type (53%). Large flat prints carry a real person\u2019s face at a similar scale and have little "
     "visible micro-texture once resized. Screens are easier for the colour model (25.5%), helped by moir\u00e9 and "
     "colour shifts, with phone screens the easiest (13.5%). For the CNN, the hardest types are **PC screens** "
     "(41.5%), posters (34%) and A4 prints (33%), while 3D masks (4.5%) and phones (4.5%) are easy. Grey LBP accepts "
     "84% of 3D masks, which colour reduces to 33.5%. On the other datasets the colour model accepts 9.3% of NUAA prints "
     "and 16.4% of LCC-FASD screen replays, the CNN 4.1% and 7.8%.")
h2("Webcam test")
para("Table 12 and Fig. 9 show the results on the 11 webcam clips, using exactly the thresholds chosen on training or "
     "validation data.")
table("Results on the webcam test set (270 frames, 11 clips).",
      ["Model", "Real face rejected (frames)", "Phone accepted (frames)", "Clips right"],
      [["Gray LBP", "65%", "29%", "6 / 11"], ["Colour LBP + LPQ", "30%", "32%", "9 / 11"],
       ["\u2003colour LBP only", "29%", "46%", "8 / 11"], ["\u2003colour LPQ only", "39%", "4%", "10 / 11"],
       ["CNN (3-dataset mix)", "48%", "4%", "7 / 11"], ["CNN (CelebA only, v2)", "78%", "2%", "6 / 11"],
       ["Colour LBP, v3 (before this work)", "37%", "32%", "7 / 11"]],
      widths=[1.9, 1.2, 1.1, 0.8], bold_rows=(1,))
figure(FIG / "webcam_clips.png", "Clip verdicts of the three main models on the webcam clips (average P(spoof) and "
       "label). Green = correct, red = wrong.", width=4.8)
para("The colour model handles the author\u2019s real face in the dim classroom (0.31) and both normal house clips, "
     "and catches all three phone clips of the author\u2019s own face. It fails on the real face in the dark house "
     "(0.66 against a threshold of 0.598) and lets one phone clip of another person through (0.57). The new CNN "
     "catches every phone clip, including both clips of the other person, but rejects four of the six real clips, "
     "worst of all the classroom (0.93); two house clips fail only narrowly (0.14 against a threshold of 0.119). "
     "Colour LPQ alone scores 10 of 11 here, but it is worse than the fusion on both large test sets, and 11 clips are "
     "too few to choose a model: switching models whenever these clips disagree would amount to tuning on the test set.")
h2("CNN training and speed")
figure(OUT / "cnn_training_curve.png", "Training loss and validation accuracy and HTER of the final CNN. The best "
       "epoch (5) was kept.", width=4.6)
para("The final CNN reached a validation HTER of 3.5% (accuracy 96.5%, AUC 0.994) at epoch 5; later epochs did not "
     "improve validation HTER, so the checkpoint-by-validation rule prevented overfitting (Fig. 10). Average time per "
     "face on the laptop CPU, excluding face detection, was 9.0 ms for Gray LBP, 89.1 ms for Colour LBP + LPQ (most of "
     "it LPQ) and 22.5 ms for the CNN (an earlier, less busy run measured 6.1, 63.4 and 9.8 ms). All three are fast "
     "enough for a live demo.")
h2("Comparison with published results")
para("Published numbers are not directly comparable, because protocols and datasets differ. Still, the picture is "
     "consistent with the literature. Boulkenafet *et al.* found colour LBP far better than grey LBP and reported about "
     "20% HTER across datasets;[[boulk16]] our colour model\u2019s 5\u201325% across three test sets is in the same "
     "range. State-of-the-art CNNs reach well below 1% *within* a dataset[[cdcn,pixbis]] but, like ours, lose accuracy "
     "on new conditions.[[survey]]")

# =====================================================================================
# 7. DISCUSSION
# =====================================================================================
h1("Discussion")
h2("High test accuracy is not a working system")
para("The single most important lesson is that **a model can score 93\u201396% on a test set and still be useless in "
     "practice**. Our first models had learned shortcuts (JPEG quality, then lighting) that happened to separate live "
     "from spoof in CelebA-Spoof.[[shortcut]] A test set drawn from the same source shares the same shortcuts, so it "
     "cannot reveal them. Only a test on genuinely new data, here a webcam, exposed the problem. Removing the JPEG "
     "shortcut cut the colour model\u2019s apparent accuracy from 93% to 75%, but the new figure is honest, and only "
     "after this fix could real progress be measured.")
h2("Why grey LBP is weak and colour helps")
para("Grey LBP only sees brightness patterns. Normal skin, a good print and a screen can all produce similar edges and "
     "corners in brightness, especially after resizing. The chrominance channels (Cr, Cb, H, S) carry cues that grey "
     "loses: printers and screens reproduce skin colour imperfectly, and screens add colour moir\u00e9. In our results "
     "this shows up everywhere: colour beats grey on every test set and on the webcam, and grey LBP never improved "
     "much with more data or larger faces.")
h2("Why more data alone did not fix the texture models")
para("Adding NUAA and LCC-FASD helped each model on that dataset\u2019s own test set but barely helped on the webcam until "
     "the face size went from 64\u00d764 to 128\u00d7128 with a second LBP radius. More data can teach a model to stop using "
     "a wrong cue, but it cannot teach it to see a cue that has been removed from its input. LPQ then added "
     "robustness to blur, the main remaining webcam problem. Data and features had to change together.")
h2("CNN versus texture features")
para("The CNN is the most accurate model on the large test sets and the best at catching phone spoofs, which is what "
     "the literature would predict. But it is also the most sensitive to the type of camera: trained on CelebA-Spoof "
     "only, it rejected 78% of the author\u2019s real webcam frames and 54% of NUAA\u2019s real faces. More webcam-style data "
     "fixed most of the NUAA problem but not the author\u2019s dim classroom. Its validation threshold is also very low "
     "(0.119), so a small amount of \u201cspoof-ness\u201d tips a real face over the line. Texture features are less "
     "accurate but behave more predictably, and they are cheap. In practice the two are complementary: the colour model "
     "rarely rejects a real face that the CNN accepts, and the CNN rarely accepts a spoof.")
h2("Fairness, face size and lighting")
para("CelebA-Spoof\u2019s live faces are mostly professionally lit celebrity photos, and darker skin tones appear to be "
     "under-represented; we suspect this contributed to the CNN\u2019s problems with the author\u2019s face, but our test "
     "set is far too small to measure such an effect, so it remains a hypothesis. The live demo also showed that "
     "distance matters: close to the camera, auto-exposure is set for the face and both models work; further away, a "
     "bright background darkens the face and the CNN fails first. Real face-unlock systems handle this by asking the "
     "user to come closer.")
h2("How much can the webcam numbers be trusted?")
para("The webcam set has 11 clips and essentially two faces, and frames from one clip are nearly identical, so it is "
     "really closer to 11 tests than 270. It was also used several times to compare experimental versions, which makes "
     "its numbers slightly optimistic. The three large test sets were used only for final reporting, and the "
     "conclusions in this report are drawn from all four together.")

# =====================================================================================
# 8. APP
# =====================================================================================
h1("The Web Application")
para("A Gradio web app (app.py) demonstrates the system. It loads all models once at start-up and has three tabs:")
bullets(["**Live demo.** The webcam streams frames to the server; for each frame the largest face is detected, scored "
         "by the chosen model, and drawn with a green REAL or red SPOOF box and a confidence. The spoof probability is "
         "averaged over the last 10 frames so the label does not flicker, and the average restarts whenever the face "
         "is lost. A drop-down switches between Gray LBP + SVM, Colour LBP + LPQ (default) and CNN, and a \u201cCompare "
         "all\u201d mode shows all three side by side.",
         "**Upload image.** The same prediction on an uploaded photo.",
         "**Results.** The metrics table, ROC curves, per-attack chart and CNN training curve."])
para("Because each model has a different threshold, raw probabilities are not comparable. The app therefore rescales "
     "the probability so that each model\u2019s threshold maps to 50% before showing a confidence. A debug switch saves "
     "frames for offline analysis, which was essential for finding the JPEG shortcut. The models run on the CPU; the app "
     "remains usable, although the browser stream delivered only about one processed frame per second in tests, which "
     "is a known performance issue. Deployment to Hugging Face Spaces is prepared (pinned requirements, no dataset images "
     "in the app files) but had not yet been done at the time of writing.")

# =====================================================================================
# 9. LIMITATIONS & FUTURE WORK
# =====================================================================================
h1("Limitations and Future Work")
bullets(["**A larger, separate webcam data set.** More people, skin tones, rooms, cameras and attack types (prints, "
         "laptops, masks), with a calibration part kept apart from the test part, so that a webcam threshold can be "
         "set properly and results can be trusted.",
         "**Standard cross-dataset protocols.** Access to Replay-Attack[[chingovska]] or OULU-NPU[[oulu]] (requested "
         "but not granted in time) would allow comparison with published leave-one-dataset-out results.",
         "**Richer texture descriptors.** CoALBP, as used by Boulkenafet *et al.*,[[boulk16]] and LBP on more scales.",
         "**Motion.** LBP-TOP on short videos[[lbptop]] (the optional extension in the proposal) would add blinking and "
         "movement cues that a still photo lacks.",
         "**A stronger CNN recipe.** All CelebA-Spoof images plus all of NUAA and LCC-FASD with class balancing, "
         "webcam-style augmentation for both classes, pixel-wise supervision[[pixbis]] or central difference "
         "convolution.[[cdcn]]",
         "**A hybrid model** that fuses the colour texture score with the CNN score, since their errors are largely "
         "complementary.",
         "**Domain generalisation and foundation models**[[ssan,flip]] for better cross-camera performance, if a GPU "
         "is available at inference time.",
         "**A face-size check** in the app (\u201cmove closer\u201d) and a faster streaming loop."])

# =====================================================================================
# 10. CONCLUSION
# =====================================================================================
h1("Conclusion")
para("This project built and compared three face anti-spoofing models and a live webcam demo. The most valuable "
     "result was not a number but a process: excellent dataset scores hid shortcuts that made the first system fail "
     "on a real webcam. Removing the JPEG shortcut, training on a webcam-weighted mix of three datasets, giving the "
     "texture features larger faces and two LBP radii, and fusing colour LBP with blur-robust LPQ turned a model that "
     "called every real webcam face a spoof into one that is right on 9 of 11 webcam clips, with HTERs of 25.3%, 5.4% "
     "and 12.7% on three test sets. Colour texture beat grey-scale texture in every test, confirming the proposal\u2019s "
     "hypothesis, and a small CNN trained on the same data is more accurate on the test sets but more sensitive to the "
     "camera. Reliable face anti-spoofing on everyday webcams remains hard, and the clearest next step is more diverse, "
     "properly separated real-world data.")

h1_nonum("Acknowledgments")
para("The author thanks the creators of CelebA-Spoof, NUAA and LCC-FASD for making their data available for research, "
     "and the developers of OpenCV, scikit-image, scikit-learn, PyTorch and Gradio. Claude Code (Anthropic) was used as a "
     "programming and writing assistant; all experiments were run, checked and interpreted by the author.", style="Text")

# =====================================================================================
# APPENDICES
# =====================================================================================
appendix("How to Reproduce the Results")
para("From the project folder, with the CPU Python environment for the texture models and the app, and the GPU "
     "environment (.venv-gpu) for the CNN:", style="Body Text 0")
bullets(["python src/make_subset.py  (CelebA-Spoof image list)",
         "python src/make_mix.py  (training mix and test lists)",
         "python src/extract_features.py  (all features, about 2.5 minutes)",
         "python -u src/train.py  (three SVMs and the fusion threshold, about 15 minutes)",
         ".venv-gpu\\Scripts\\python -u src/train_cnn.py  (CNN, about 4 minutes on the GPU)",
         "python src/evaluate.py  and  python src/eval_webcam.py  (results)",
         "python app.py, then open http://127.0.0.1:7860  (web app)"])
appendix("Grid Search Results")
para("Cross-validated results on the training mix (three folds grouped by person; Table 13).", style="Body Text 0")
table("Best SVM settings and cross-validated results on the training data.",
      ["Model", "Features", "Best C, \u03b3", "CV AUC", "CV HTER", "Threshold"],
      [["Gray LBP", "118", "1, scale", "0.810", "27.1%", "0.599"],
       ["Colour LBP", "708", "10, scale", "0.953", "11.3%", "0.627"],
       ["Colour LPQ", "1,536", "10, scale", "0.933", "14.3%", "0.669"],
       ["Colour LBP + LPQ (fusion)", "708 + 1,536", "\u2013", "0.958", "10.5%", "0.598"],
       ["CNN (validation set)", "224\u00d7224 RGB", "epoch 5", "0.994", "3.5%", "0.119"]],
      widths=[1.45, 0.85, 0.75, 0.6, 0.65, 0.7], bold_rows=(3,))

# =====================================================================================
# REFERENCES
# =====================================================================================
h1_nonum("References")
for kk in ORDER:
    el = copy.deepcopy(PROTO["ref"])
    for r in el.findall(qn("w:r")):
        el.remove(r)
    body.insert(len(body) - 1, el)
    doc.paragraphs[-1].add_run(REFS[kk])
unused = [kk for kk in REFS if kk not in ORDER]
assert not unused, f"unused references: {unused}"

out = DOCS / "report.docx"
doc.save(out)
print(f"saved {out}  ({FIG_N[0]} figures, {TAB_N[0]} tables, {len(ORDER)} references)")
