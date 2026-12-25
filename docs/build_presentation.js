// Builds docs/22606647_Face_Anti-Spoofing_Presentation.pptx: the project told through its software development life cycle.
// Run (pptxgenjs installed in the scratchpad "deck" folder):
//   set NODE_PATH=<scratchpad>\deck\node_modules  &&  node docs/build_presentation.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.APPLY_THEME);

const ROOT = path.resolve(__dirname, "..");
const FIG = (f) => path.join(ROOT, "docs", "figures", f);
const OUTF = (f) => path.join(ROOT, "outputs", f);

const THEME = {
  name: "Anti-Spoof",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A2230", lt1: "FFFFFF", dk2: "3A4A5E", lt2: "EEF2F5",
    accent1: "0F8B8D", accent2: "E4572E", accent3: "8A96A8", accent4: "E9A23B",
    accent5: "2E5A88", accent6: "4F9D69", hlink: "0F8B8D", folHlink: "2E5A88",
  },
};
const HEX = THEME.colors;
const MODEL_COLORS = [HEX.accent3, HEX.accent1, HEX.accent4, HEX.accent5]; // Gray, Colour LBP+LPQ, CNN, Hybrid

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Face Anti-Spoofing: the project life cycle";
pres.author = "Daniel Mofopefoluwa Adegoke";
const C = pres.SchemeColor;
const W = 13.333;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 44, bold: true,
      color: C.background1, valign: "bottom", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.0, fontSize: 20,
      color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.55, w: 12.1, h: 0.75, fontSize: 30, bold: true, align: "left",
      color: C.text1, valign: "top", fontFace: THEME.headFontFace }, text: "" } },
    { text: { text: "Face anti-spoofing  \u00b7  Computer Vision project", options: { x: 0.6, y: 7.0, w: 6, h: 0.3,
      fontSize: 10, color: C.accent3 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});

// ------------------------------------------------------------------ helpers
let sectionTitle = null;
function section(t) { sectionTitle = t; pres.addSection({ title: t }); }

function content(title, stage, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle });
  s.addText(title, { placeholder: "title" });
  if (stage) {
    s.addText(stage.toUpperCase(), { x: 0.6, y: 0.22, w: 8, h: 0.3, fontSize: 11, bold: true, color: C.accent1,
      charSpacing: 2, margin: 0, isTextBox: true, objectName: "stage label" });
  }
  if (notes) s.addNotes(notes);
  return s;
}

function shadow() { return { type: "outer", color: "1A2230", opacity: 0.12, blur: 6, offset: 2, angle: 90 }; }

// rounded card with optional number badge (the deck's motif: a stage/number circle)
function card(s, x, y, w, h, head, body, opts = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: opts.fill || C.background2 },
    line: { color: opts.fill || C.background2 }, shadow: opts.flat ? undefined : shadow(), objectName: `card ${head}` });
  let tx = x + 0.25;
  if (opts.badge !== undefined) {
    s.addShape(pres.shapes.OVAL, { x: x + 0.22, y: y + 0.22, w: 0.5, h: 0.5, fill: { color: opts.badgeColor || C.accent1 },
      line: { color: opts.badgeColor || C.accent1 }, objectName: `badge ${head}` });
    s.addText(String(opts.badge), { x: x + 0.22, y: y + 0.22, w: 0.5, h: 0.5, fontSize: opts.badgeSize || 16, bold: true,
      color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    tx = x + 0.88;
  }
  s.addText(head, { x: tx, y: y + 0.18, w: x + w - tx - 0.2, h: 0.6, fontSize: opts.headSize || 17, bold: true,
    color: opts.headColor || C.text1, valign: "middle", margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  if (body) {
    const bx = opts.bodyFull ? x + 0.25 : tx;
    s.addText(body, { x: bx, y: y + 0.85, w: x + w - bx - 0.2, h: h - 1.0, fontSize: opts.bodySize || 14, color: C.text2,
      valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 4 });
  }
}

function bullets(items, size = 16) {
  return items.map((t, i) => {
    const runs = Array.isArray(t) ? t : [{ text: t }];
    return runs.map((r, j) => ({ text: r.text, options: { ...(r.options || {}),
      ...(j === 0 ? { bullet: { indent: 18 } } : {}), breakLine: j === runs.length - 1 && i < items.length - 1,
      paraSpaceAfter: 8, fontSize: size } }));
  }).flat();
}

function stat(s, x, y, w, num, label, color, size) {
  s.addText(num, { x, y, w, h: 1.0, fontSize: size || (num.length > 7 ? 40 : 54), bold: true, color: color || C.accent1, margin: 0, isTextBox: true,
    fontFace: THEME.headFontFace, valign: "bottom" });
  s.addText(label, { x, y: y + 1.05, w, h: 0.8, fontSize: 14, color: C.text2, margin: 0, isTextBox: true, valign: "top" });
}

function image(s, file, x, y, w, ratio, alt) {
  s.addImage({ path: file, x, y, w, h: w / ratio, altText: alt, objectName: alt });
}

function tableRows(header, rows, opts = {}) {
  const head = header.map((h) => ({ text: h, options: { bold: true, color: C.background1, fill: { color: C.text1 },
    fontSize: opts.size || 13 } }));
  const body = rows.map((r, i) => r.map((v, j) => ({ text: String(v), options: { fontSize: opts.size || 13,
    color: C.text1, bold: (opts.boldRows || []).includes(i), fill: { color: i % 2 ? C.background1 : C.background2 },
    align: (j === 0 || (opts.leftCols || []).includes(j)) ? "left" : (opts.align || "center") } })));
  return [head, ...body];
}

function chartBase(extra) {
  return Object.assign({
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 12,
    valAxisLabelFontSize: 11, dataLabelFontSize: 11, dataLabelColor: HEX.dk1, legendFontSize: 12,
    valGridLine: { color: "DDE3EA", size: 0.75 }, catGridLine: { style: "none" }, catAxisLineShow: false,
    valAxisLineShow: false, titleColor: HEX.dk1, titleFontSize: 14,
  }, extra);
}

// =====================================================================================
section("Introduction");
// 1 ---------------------------------------------------------------- title
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle });
  s.addText("Face Anti-Spoofing with Colour Texture and a CNN", { placeholder: "title" });
  s.addText("From a hidden dataset shortcut to a working webcam demo: the whole software development life cycle",
    { placeholder: "body" });
  s.addText("Daniel Mofopefoluwa Adegoke  \u00b7  Student number 22606647  \u00b7  Computer Vision  \u00b7  December 2026",
    { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 14, color: C.accent3, margin: 0, isTextBox: true });
  // motif: REAL / SPOOF chips
  [["REAL", C.accent6], ["SPOOF", C.accent2]].forEach(([t, col], i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8 + i * 1.55, y: 1.2, w: 1.35, h: 0.48, rectRadius: 0.1,
      fill: { color: col }, line: { color: col }, objectName: `chip ${t}` });
    s.addText(t, { x: 0.8 + i * 1.55, y: 1.2, w: 1.35, h: 0.48, fontSize: 15, bold: true, color: C.background1,
      align: "center", valign: "middle", margin: 0, isTextBox: true });
  });
  s.addNotes("Introduce the project: a software-only check that tells a real face from a spoof using an ordinary webcam. " +
    "The talk follows the project through each stage of the software development life cycle, including the part where " +
    "real-world testing sent us back to the drawing board, and ends with what could be improved in the research.");
}

// 2 ---------------------------------------------------------------- problem
{
  const s = content("A camera can't easily tell a face from a picture of a face", "The problem",
    "Face recognition unlocks phones and checks identities, but anyone can hold up a photo or a phone video of the " +
    "person. These are presentation attacks, or spoofs. Our goal: a software-only check, no special camera, that " +
    "labels each face REAL or SPOOF. Four models are compared: grey LBP is the baseline from the proposal, colour " +
    "LBP is the main method from the proposal (later improved with LPQ), a CNN is the deep-learning comparison, and " +
    "a hybrid averages the colour texture and CNN scores.");
  const attacks = [["Print attack", "A photo, poster or A4 sheet held up to the camera"],
    ["Replay attack", "A photo or video shown on a phone, tablet or monitor"],
    ["Mask attack", "A paper mask with cut-outs, or a 3D mask"]];
  attacks.forEach(([h, b], i) => card(s, 0.6, 1.75 + i * 1.6, 5.6, 1.35, h, b, { badge: i + 1, badgeColor: C.accent2 }));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.7, y: 1.75, w: 6.0, h: 4.55, rectRadius: 0.12, fill: { color: C.text1 },
    line: { color: C.text1 }, objectName: "goal panel" });
  s.addText("Goal", { x: 7.05, y: 1.95, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.accent4, margin: 0,
    isTextBox: true, fontFace: THEME.headFontFace });
  s.addText("Label every face REAL or SPOOF using an ordinary laptop webcam, and compare four models:",
    { x: 7.05, y: 2.5, w: 5.4, h: 0.9, fontSize: 16, color: C.background1, margin: 0, isTextBox: true });
  [["Gray LBP + SVM", "baseline from the proposal", HEX.accent3], ["Colour LBP + LPQ", "main method (colour texture)", HEX.accent1],
    ["CNN (MobileNetV3)", "deep-learning comparison", HEX.accent4],
    ["Hybrid (LBP+LPQ + CNN)", "average of the two scores", HEX.accent5]].forEach(([n, d, col], i) => {
    const y = 3.45 + i * 0.7;
    s.addShape(pres.shapes.OVAL, { x: 7.05, y: y + 0.08, w: 0.3, h: 0.3, fill: { color: col }, line: { color: col } });
    s.addText([{ text: n, options: { bold: true, color: C.background1, breakLine: true } },
      { text: d, options: { color: C.background2, fontSize: 13 } }], { x: 7.55, y, w: 4.9, h: 0.68, fontSize: 15,
      margin: 0, isTextBox: true, valign: "top" });
  });
}

// 3 ---------------------------------------------------------------- SDLC overview
{
  const s = content("How the project ran: plan first, then iterate", "Software development life cycle",
    "The project went through nine stages. Planning set the scope, resources, schedule and risks, and the brief fixed " +
    "an eight-step order of work, so the start was plan-driven. The real-world webcam test then failed, so the middle " +
    "became iterative: test, find the cause, change the data or the design, re-implement, test again. That loop ran six " +
    "times, from version 1 to version 7. Deployment, observability and maintenance close the cycle. The rest of the " +
    "talk walks through each stage.");
  const stages = ["Planning", "Requirements", "Design", "Implementation", "Testing", "Iteration & debugging", "Deployment",
    "Observability", "Maintenance"];
  const bw = 1.25, gap = 0.1, x0 = 0.6, y0 = 2.0, hot = 5;
  stages.forEach((t, i) => {
    const x = x0 + i * (bw + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y0, w: bw, h: 1.6, rectRadius: 0.12,
      fill: { color: i === hot ? C.accent2 : C.text1 }, line: { color: i === hot ? C.accent2 : C.text1 }, objectName: `stage ${t}` });
    s.addText(String(i + 1), { x, y: y0 + 0.12, w: bw, h: 0.55, fontSize: 24, bold: true, color: C.accent4, align: "center",
      margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
    s.addText(t, { x: x + 0.05, y: y0 + 0.72, w: bw - 0.1, h: 0.8, fontSize: 11, bold: true, color: C.background1,
      align: "center", valign: "middle", margin: 0, isTextBox: true });
  });
  // feedback loop arrow from iteration back to design
  const xa = x0 + 2 * (bw + gap) + bw / 2, xb = x0 + hot * (bw + gap) + bw / 2;
  s.addShape(pres.shapes.LINE, { x: xa, y: 3.85, w: xb - xa, h: 0,
    line: { color: HEX.accent2, width: 2.5, beginArrowType: "triangle" }, objectName: "loop arrow" });
  s.addShape(pres.shapes.LINE, { x: xb, y: 3.6, w: 0, h: 0.25, line: { color: HEX.accent2, width: 2.5 } });
  s.addShape(pres.shapes.LINE, { x: xa, y: 3.6, w: 0, h: 0.25, line: { color: HEX.accent2, width: 2.5 } });
  s.addText("The webcam test sent us back 6 times (versions 1 \u2192 7)", { x: xa - 1, y: 3.95, w: xb - xa + 2, h: 0.4, fontSize: 14,
    italic: true, color: C.accent2, align: "center", margin: 0, isTextBox: true });
  const facts = [["Plan-driven start", "Planning fixed scope, resources and risks; the brief set an 8-step order of work, one step at a time."],
    ["Iterative middle", "Every change had to pass the dataset test sets and a recorded webcam test, or it was dropped."],
    ["Deliverables", "3 trained models plus a hybrid, evaluation tables and plots, a Gradio web app, this report and deck."]];
  facts.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 4.65, 3.85, 1.95, h, b, { flat: true }));
}

// =====================================================================================
section("1 Planning");
// P1 ---------------------------------------------------------------- planning: scope, resources, schedule
{
  const s = content("Planning: scope, resources and schedule", "Stage 1 \u00b7 Planning",
    "Planning answered three questions before any code was written. What is in scope: everything in the proposal except " +
    "3D LBP, with the CNN added as a comparison and a hybrid as an optional extra. What we have: one student working " +
    "with an AI coding assistant, a laptop CPU, a free Colab GPU and a CelebA-Spoof subset. How we work: the brief's " +
    "eight steps, one at a time, each run and shown before the next. The build itself kept to plan; the webcam test " +
    "then added six iterations that no plan had foreseen.");
  card(s, 0.6, 1.7, 3.85, 3.0, "Scope", "In: face crop, grey and colour LBP, SVMs, a CNN, full evaluation, per-attack analysis, a Gradio webcam app, the report.\nOut: 3D LBP / LBP-TOP (future work). Optional: LBP + CNN hybrid.",
    { badge: "S", badgeColor: C.accent1, headSize: 16, bodySize: 12.5, bodyFull: true });
  card(s, 4.7, 1.7, 3.85, 3.0, "Resources", "People: one student plus an AI coding assistant (Claude Code).\nHardware: laptop CPU; Colab T4 GPU, later the laptop's RTX 5060.\nData: CelebA-Spoof subset; later NUAA and LCC-FASD.",
    { badge: "R", badgeColor: C.accent5, headSize: 16, bodySize: 12.5, bodyFull: true });
  card(s, 8.8, 1.7, 3.9, 3.0, "Way of working", "The proposal is the contract; the brief (CLAUDE.md) is the plan: 8 steps in order, one at a time, each run and its output shown before the next. Seed 42 everywhere.",
    { badge: "W", badgeColor: C.accent4, headSize: 16, bodySize: 12.5, bodyFull: true });
  // schedule: planned vs actual
  s.addText("Schedule: planned vs actual", { x: 0.6, y: 4.95, w: 6, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0,
    isTextBox: true, fontFace: THEME.headFontFace });
  const ph = [["Proposal", C.accent3], ["Plan: 8 steps in order", C.accent3], ["Build v1 (steps 1\u20137)", C.accent1],
    ["Webcam test fails", C.accent2], ["Iterations v2\u2013v7", C.accent2], ["Report, deck, demo", C.accent1]];
  const pw = 1.9, pg = 0.14;
  ph.forEach(([t, col], i) => {
    const x = 0.6 + i * (pw + pg);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 5.45, w: pw, h: 0.62, rectRadius: 0.1, fill: { color: col }, line: { color: col },
      objectName: `phase ${t}` });
    s.addText(t, { x: x + 0.05, y: 5.45, w: pw - 0.1, h: 0.62, fontSize: 12, bold: true, color: C.background1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText("Planned: one linear pass. Actual: the pass was done, then real-world testing added six versions.", { x: 0.6, y: 6.2,
    w: 12.1, h: 0.4, fontSize: 13, italic: true, color: C.text2, margin: 0, isTextBox: true });
}
// P2 ---------------------------------------------------------------- planning: risk register
{
  const s = content("Planning: risks and how we handled them", "Stage 1 \u00b7 Planning",
    "A simple risk register. The licence, compute and data-leakage risks were known from the start, and each " +
    "had a mitigation that held. The biggest risk was not on the list: that the models would learn quirks of the " +
    "dataset instead of real spoof cues. Only the webcam test revealed it. The small webcam test set is still an open risk.");
  const rows = [
    ["Dataset licence breach", "High impact", "data/ git-ignored; no dataset image in the app, report or deck", "held"],
    ["Not enough compute", "Medium", "Colab T4, then the laptop RTX 5060; cached features", "held"],
    ["Test-set leakage", "High impact", "Official splits, grouped CV, thresholds from training data only; tests found 49 shared images in the official splits (\u2264 0.5 pt HTER)", "held"],
    ["Models learn dataset quirks", "not foreseen", "Found by the webcam test: JPEG, lighting, sharpness; fixed v2\u2013v7", "handled late"],
    ["Small webcam test set", "Medium", "Treated as evidence, not proof; a larger locked set is planned", "open"]];
  s.addTable(tableRows(["Risk", "Rating", "Mitigation", "Outcome"], rows, { size: 13, leftCols: [2], boldRows: [3] }),
    { x: 0.6, y: 1.7, w: 12.1, colW: [2.9, 1.5, 5.6, 2.1], rowH: 0.55, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  s.addText("Lesson: the most damaging risk was the one nobody listed, so plan an early real-world test to find such risks.",
    { x: 0.6, y: 5.9, w: 12.1, h: 0.5, fontSize: 15, italic: true, color: C.accent1, margin: 0, isTextBox: true });
}

// =====================================================================================
section("2 Requirements");
// 4
{
  const s = content("Requirements: the proposal and the project brief", "Stage 2 \u00b7 Requirements",
    "The proposal fixed the research question: does colour LBP beat grey LBP for spoof detection? The project brief " +
    "(CLAUDE.md) turned that into concrete requirements, the order of work and hard constraints. The licence rule " +
    "mattered throughout: no dataset image is ever uploaded, committed or shown.");
  card(s, 0.6, 1.7, 5.95, 4.95, "Functional requirements", null, { badge: "F", badgeColor: C.accent1 });
  s.addText(bullets(["Label a face image REAL or SPOOF (prints, masks, screen replays)",
    "Grey LBP + SVM baseline; colour LBP (YCbCr + HSV) + SVM",
    "A CNN (fine-tuned MobileNetV3) as an extra comparison",
    "Accuracy, FAR, FRR, HTER, ROC and FAR per attack type",
    "Gradio app: live webcam, model switch, upload tab, results tab"], 15),
    { x: 0.85, y: 2.55, w: 5.5, h: 3.9, color: C.text2, valign: "top", margin: 0, isTextBox: true });
  card(s, 6.75, 1.7, 5.95, 4.95, "Constraints and non-functional", null, { badge: "N", badgeColor: C.accent2 });
  s.addText(bullets(["Dataset licence: non-commercial, never upload or commit images",
    "Official train/test split; never train or tune on test data",
    "The app must use exactly the same functions as training",
    "Fast enough on a CPU for a live demo; seed 42 everywhere"], 15),
    { x: 7.0, y: 2.55, w: 5.5, h: 3.9, color: C.text2, valign: "top", margin: 0, isTextBox: true });
}
// 5
{
  const s = content("The requirements grew once we tested in the real world", "Stage 2 \u00b7 Requirements",
    "The biggest requirement was never written down at the start: the system must work on a real webcam, not only on " +
    "the test set. Once that became explicit, the data, features, test sets and even the training hardware changed.");
  const rows = [
    ["Training data", "CelebA-Spoof subset (16k images)", "Webcam-weighted 40/35/25 mix; the CNN uses all 39,643 faces"],
    ["Face size and features", "64\u00d764, LBP at radius 1", "128\u00d7128, LBP at radii 1 and 2, plus LPQ (score fusion)"],
    ["Test sets", "CelebA-Spoof test split", "+ NUAA (new people), LCC-FASD, 11 recorded webcam clips"],
    ["CNN training", "Google Colab (T4 GPU)", "Local laptop GPU (RTX 5060), separate CUDA environment"],
    ["Success criterion", "Good test-set numbers", "Good test-set numbers AND correct on the webcam"]];
  s.addTable(tableRows(["Aspect", "Original plan", "Final requirement"], rows, { size: 14, align: "left" }),
    { x: 0.6, y: 1.8, w: 12.1, colW: [2.6, 3.8, 5.7], rowH: 0.62, border: { type: "solid", pt: 0.5, color: "DDE3EA" },
      valign: "middle" });
  s.addText("Lesson: write down how the system will really be used, and test that early.", { x: 0.6, y: 6.0, w: 12.1,
    h: 0.5, fontSize: 16, italic: true, color: C.accent1, margin: 0, isTextBox: true });
}

// =====================================================================================
section("3 Design");
// 6
{
  const s = content("Architecture: one shared pipeline feeding four models", "Stage 3 \u00b7 Design",
    "Every image or webcam frame goes through the same steps: find and crop the face, resize, re-save as JPEG to " +
    "remove the compression shortcut, compute features, and apply a classifier with a fixed threshold. These steps " +
    "live in shared modules imported by training, evaluation and the app, so the app sees faces exactly as training did. " +
    "The CNN also gets a detail cap, and the hybrid averages the colour and CNN scores after rescaling each so its " +
    "threshold sits at 0.5.");
  image(s, FIG("pipeline.png"), 1.9, 1.45, 9.5, 2.5, "Pipeline diagram");
  const pts = [["features.py", "crop, face detector, JPEG step, LBP and LPQ"], ["texture_models.py", "loads and scores the SVM models"],
    ["cnn.py", "MobileNetV3, detail cap, predicts one face"], ["hybrid.py", "rescales and averages two scores"]];
  pts.forEach(([h, b], i) => card(s, 0.6 + i * 3.07, 5.5, 2.85, 1.25, h, b, { flat: true, headSize: 15, bodySize: 13, bodyFull: true }));
}
// 7
{
  const s = content("Design decisions that protect the results", "Stage 3 \u00b7 Design",
    "Each decision protects against a specific failure. Splitting by person stops the model being tested on faces " +
    "it has already seen. Choosing thresholds on training data stops us tuning on the test set. Caching features " +
    "made each retrain take minutes rather than hours.");
  const d = [["Shared code module", "Training, evaluation and app call the same functions: no train/app mismatch."],
    ["Split by person", "Official CelebA split; NUAA people 1\u201310 train, 11\u201316 test; CNN validation by person."],
    ["Thresholds from training", "Chosen at the equal-error point (FAR = FRR) on cross-validated training scores."],
    ["Grouped cross-validation", "Grid search over C and gamma with 3 folds grouped by person."],
    ["Score fusion", "Average the colour LBP and colour LPQ probabilities, one threshold."],
    ["Cached features", "Features saved as .npy files; retraining the SVMs takes ~15 minutes."]];
  d.forEach(([h, b], i) => card(s, 0.6 + (i % 3) * 4.1, 1.75 + Math.floor(i / 3) * 2.45, 3.85, 2.2, h, b,
    { badge: i + 1, headSize: 16 }));
}
// 8
{
  const s = content("How the texture features work", "Stage 3 \u00b7 Design",
    "LBP compares each pixel with its 8 neighbours: brighter or equal gives 1, darker gives 0, read as an 8-bit code. " +
    "The histogram of codes over the face describes its fine texture: paper, screens and skin differ. We do this on " +
    "six colour channels at two radii. LPQ uses the phase of a small local Fourier transform, which blur does not change, " +
    "so it copes better with soft webcam images: blurring a face changed the LBP histogram by 59% but LPQ by only 17%.");
  image(s, FIG("lbp_lpq.png"), 1.65, 1.45, 10.0, 2.94, "LBP and LPQ explainer");
  const f = [["Gray LBP", "118 values", "2 radii \u00d7 59 bins"], ["Colour LBP", "708 values", "Y, Cr, Cb, H, S, V \u00d7 2 radii \u00d7 59"],
    ["Colour LPQ", "1,536 values", "6 channels \u00d7 256 bins, blur-robust"]];
  f.forEach(([h, n, b], i) => {
    const x = 0.6 + i * 4.1;
    s.addText(n, { x, y: 5.0, w: 3.85, h: 0.6, fontSize: 28, bold: true, color: i === 0 ? C.accent3 : C.accent1,
      margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
    s.addText([{ text: h, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2 } }],
      { x, y: 5.65, w: 3.85, h: 0.8, fontSize: 14, margin: 0, isTextBox: true, valign: "top" });
  });
}

// =====================================================================================
section("4 Implementation");
// 9
{
  const s = content("Implementation followed the brief's 8-step order of work", "Stage 4 \u00b7 Implementation",
    "Each step was built, run, and its output shown before moving on. Steps 1 to 7 are done. Step 8, the Hugging Face " +
    "deployment, is prepared but not yet done. Many steps were revisited during the iterations.");
  const steps = [["make_subset.py", "List the images that exist; count per split and type"],
    ["features.py", "Crop, resize, colour, LBP; check 22 sample crops"],
    ["extract_features.py", "Compute and cache all features"],
    ["train.py", "Grid search, thresholds, final SVMs"],
    ["train_cnn", "Fine-tune MobileNetV3 (Colab, then local GPU)"],
    ["evaluate.py", "Metrics, ROC, per-attack tables"],
    ["app.py", "Gradio app with live webcam"],
    ["Deploy", "Hugging Face Spaces"]];
  steps.forEach(([h, b], i) => {
    const col = i % 4, row = Math.floor(i / 4);
    const done = i < 7;
    card(s, 0.6 + col * 3.07, 1.75 + row * 2.45, 2.85, 2.2, h, b,
      { badge: i + 1, badgeColor: done ? C.accent1 : C.accent2, headSize: 14, bodySize: 13, bodyFull: true });
    s.addText(done ? "done" : "pending", { x: 0.6 + col * 3.07 + 1.75, y: 1.75 + row * 2.45 + 1.8, w: 0.95, h: 0.3,
      fontSize: 11, bold: true, color: done ? C.accent6 : C.accent2, align: "right", margin: 0, isTextBox: true });
  });
}
// 10
{
  const s = content("Code structure and tools", "Stage 4 \u00b7 Implementation",
    "About ten Python scripts, each with one job. Two Python environments: a CPU one for the texture models and the app, " +
    "and a CUDA one for training the CNN on the laptop GPU. Random seeds are fixed to 42.");
  const rows = [["src/make_mix.py", "builds the 40/35/25 training mix and test lists"],
    ["src/extract_features.py", "all features, about 2.5 min on 24 cores"],
    ["src/train.py", "3 SVMs + fusion threshold, about 15 min"],
    ["src/train_cnn.py", "CNN on the GPU, about 10 min"],
    ["src/hybrid.py", "LBP + CNN hybrid score (shared)"],
    ["src/evaluate.py", "metrics, confusion matrices, plots"],
    ["src/record_ / eval_webcam.py", "record webcam clips; score them"],
    ["app.py", "Gradio web app"]];
  s.addTable(tableRows(["Script", "Job"], rows, { size: 13, align: "left" }), { x: 0.6, y: 1.7, w: 7.2, colW: [2.7, 4.5],
    rowH: 0.5, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle", fontFace: "Calibri" });
  const tools = [["Python 3.10", "language for everything"], ["OpenCV 5.1 + YuNet", "image handling, face detection"],
    ["scikit-image / scikit-learn", "LBP, SVM, grid search"], ["PyTorch 2.14", "CNN (CPU build and CUDA build)"],
    ["Gradio 6", "web app with webcam streaming"]];
  tools.forEach(([h, b], i) => {
    const y = 1.7 + i * 0.95;
    s.addShape(pres.shapes.OVAL, { x: 8.2, y: y + 0.12, w: 0.45, h: 0.45, fill: { color: C.accent1 }, line: { color: C.accent1 } });
    s.addText([{ text: h, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2, fontSize: 13 } }],
      { x: 8.85, y, w: 3.9, h: 0.8, fontSize: 15, margin: 0, isTextBox: true, valign: "top" });
  });
}
// 11
{
  const s = content("Data: three datasets, weighted towards webcams", "Stage 4 \u00b7 Implementation",
    "CelebA-Spoof has many attack types but no ordinary webcam faces. NUAA was recorded with webcams in offices, " +
    "print attacks only. LCC-FASD has crowd-collected selfie-style faces and phone and monitor replays. The mix is " +
    "balanced real versus spoof. The CNN later trained on every training face, drawn with weights that keep the " +
    "same 40/35/25 balance. The 11 webcam clips are never used for training or thresholds.");
  [["7,744 / 39,643", "training faces: texture models / CNN"], ["11,603", "test faces in three test sets"],
    ["40/35/25", "% LCC-FASD / NUAA / CelebA-Spoof"]].forEach(([n, l], i) => stat(s, 0.6 + i * 4.1, 1.5, 3.85, n, l));
  image(s, FIG("datasets.png"), 0.6, 3.75, 9.8, 3.89, "Dataset composition chart");
  s.addText("No dataset or webcam face images appear in this deck (licence and privacy).", { x: 10.7, y: 4.3, w: 2.0,
    h: 1.5, fontSize: 12, italic: true, color: C.text2, margin: 0, isTextBox: true });
}

// =====================================================================================
section("5 Testing");
// 12a --------------------------------------------------------------- test strategy
{
  const s = content("Test strategy: six kinds of test", "Stage 5 \u00b7 Testing",
    "Testing ran through the whole project, not only at the end. Unit checks covered the feature code. Data validation " +
    "checked crops, boxes and missing files, and later audited the data for shortcuts. Integration tests ran the whole " +
    "app path. System tests are the three held-out test sets. Acceptance is the real webcam: recorded clips plus live " +
    "trials by me. Regression means every new version was compared with the last one on the same tests, under the keep rule.");
  const t = [["Unit", "Feature sizes 118 / 708 / 1,536; LPQ blur check; training and app paths give identical CNN images."],
    ["Data validation", "22-crop box check; detector calibration on 400 images; missing files dropped; shortcut audits (JPEG, light, size, chroma)."],
    ["Integration", "One shared code path: frame \u2192 detector \u2192 crop \u2192 features \u2192 model, run end to end in the app."],
    ["System", "Three held-out test sets (11,603 faces): accuracy, FAR, FRR, HTER, TPR, PPV, AUC, per-attack FAR."],
    ["Acceptance", "11 recorded webcam clips (lossless PNG) and live trials in the app by the end user."],
    ["Regression", "54 automated pytest tests (88% of the app's code) re-run after every change; each version kept only if it helped."]];
  t.forEach(([h, b], i) => card(s, 0.6 + (i % 3) * 4.1, 1.7 + Math.floor(i / 3) * 2.5, 3.85, 2.25, h, b,
    { badge: i + 1, badgeColor: i < 3 ? C.accent1 : C.accent5, headSize: 16, bodySize: 13, bodyFull: true }));
}
// 12
{
  const s = content("Test cases and results", "Stage 5 \u00b7 Testing",
    "Testing was not one step at the end. We checked crops before extracting features, calibrated the face detector " +
    "against the dataset boxes, checked feature shapes, kept people separate in every split, and recorded a webcam " +
    "test set with the same detector as the app, saved as lossless PNG.");
  const rows = [["Crop check (22 samples)", "Dataset boxes scaled correctly", "passed"],
    ["Detector calibration (400 images)", "YuNet box matches the dataset box", "correction applied"],
    ["Feature unit checks", "Shapes 118 / 708 / 1,536; one-pass = separate", "passed"],
    ["Train / app image identity (CNN)", "Training path and app path give the same image", "identical: passed"],
    ["Grouped cross-validation", "No person in both fit and check folds", "used for all SVMs"],
    ["Three held-out test sets", "Generalisation to new people and datasets", "final numbers"],
    ["Webcam test set (11 clips, PNG)", "Real-world behaviour", "colour, CNN, hybrid 9 / 11"],
    ["App smoke test", "Runs end to end; time per face", "5 / 48 / 13 / 49 ms"]];
  s.addTable(tableRows(["Test", "What it checks", "Result"], rows, { size: 14, align: "left" }),
    { x: 0.6, y: 1.7, w: 12.1, colW: [3.9, 5.4, 2.8], rowH: 0.52, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
}
// 13
{
  const s = content("The test that changed the project", "Stage 5 \u00b7 Testing",
    "Version 1 looked excellent on the CelebA-Spoof test set: 93% for colour LBP and 96% for the CNN. Then the first " +
    "live webcam test called my real face a spoof with almost 100% confidence, in every model. A test set drawn from " +
    "the same source shares the same hidden quirks, so it could not reveal the problem.");
  stat(s, 0.6, 1.8, 3.6, "93%", "colour LBP accuracy on the CelebA-Spoof test set (version 1)");
  stat(s, 4.6, 1.8, 3.6, "96%", "CNN accuracy on the same test set");
  stat(s, 8.6, 1.8, 4.1, "~100%", "of my real webcam frames were called SPOOF", C.accent2);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.4, w: 12.1, h: 1.9, rectRadius: 0.12, fill: { color: C.text1 },
    line: { color: C.text1 }, objectName: "lesson panel" });
  s.addText([{ text: "High test accuracy is not a working system.", options: { bold: true, color: C.accent4, fontSize: 22, breakLine: true } },
    { text: "Only a test on genuinely new data, here a webcam, can expose what a model really learned.",
      options: { color: C.background1, fontSize: 17 } }], { x: 1.0, y: 4.6, w: 11.3, h: 1.5, margin: 0, isTextBox: true,
    valign: "middle", fontFace: THEME.headFontFace });
}

// =====================================================================================
section("6 Iteration and debugging");
// 14
{
  const s = content("Debugging: the models had learned JPEG quality", "Stage 6 \u00b7 Iteration and debugging",
    "We debugged systematically: save frames from the app and check each step against training. Format, colours, box " +
    "and crop all matched. The files themselves gave it away: every live image was a JPEG saved at about quality 75, " +
    "every spoof at about 95. Re-saving an image at a lower quality flipped the decision. The fix: re-save every face " +
    "as JPEG, random quality 40-80 in training, fixed 60 at test time and in the app.");
  const checks = [["Frame format (RGB vs BGR)", true], ["Colour conversion", true], ["Face box and crop", true],
    ["Preprocessing code", true], ["The image files themselves", false]];
  s.addText("Checked step by step", { x: 0.6, y: 1.65, w: 5, h: 0.4, fontSize: 17, bold: true, color: C.text1, margin: 0,
    isTextBox: true, fontFace: THEME.headFontFace });
  checks.forEach(([t, ok], i) => {
    const y = 2.2 + i * 0.68;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.45, h: 0.45, fill: { color: ok ? C.accent6 : C.accent2 }, line: { color: ok ? C.accent6 : C.accent2 } });
    s.addText(ok ? "\u2713" : "\u2717", { x: 0.6, y, w: 0.45, h: 0.45, fontSize: 16, bold: true, color: C.background1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
    s.addText(ok ? t : t + ": live \u2248 q75, spoof \u2248 q95", { x: 1.2, y, w: 4.6, h: 0.45, fontSize: 15, color: ok ? C.text2 : C.accent2,
      bold: !ok, valign: "middle", margin: 0, isTextBox: true });
  });
  const rows = [["Webcam crops as recorded: P(spoof)", "0.98", "1.00"], ["Same crops re-saved at q60", "0.00", "0.13"],
    ["Spoof test images caught", "95%", "89%"], ["Same spoofs re-saved at q75", "25%", "38%"]];
  s.addTable(tableRows(["Evidence (version 1)", "Colour LBP", "CNN"], rows, { size: 14 }), { x: 6.3, y: 1.7, w: 6.4,
    colW: [3.6, 1.4, 1.4], rowH: 0.55, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  card(s, 6.3, 4.75, 6.4, 1.75, "Fix: JPEG normalisation", "Every face is re-saved as JPEG. Honest error rose from 6.8% to 25.1% HTER, but my face became REAL in good light.",
    { badgeColor: C.accent1, badge: "\u2713", headSize: 16 });
}
// 15
{
  const s = content("Two more shortcuts were hiding in the data", "Stage 6 \u00b7 Iteration and debugging",
    "A shortcut is an easy cue that separates the training classes but does not exist in the real world. In CelebA-" +
    "Spoof every dark or backlit image is a spoof, and spoof faces are bigger in the image. So a dim classroom made my " +
    "real face look like a spoof. A third suspicion, different colour subsampling, was tested and rejected.");
  card(s, 0.6, 1.75, 3.85, 4.2, "Lighting", "Illumination label exists only for spoofs. Training spoofs: 4,721 normal, 1,562 strong, 909 backlit, 808 dark. Live: always well lit.\n\nEffect: \u201cdark or backlit = spoof\u201d.",
    { badge: "!", badgeColor: C.accent2, bodyFull: true });
  card(s, 4.7, 1.75, 3.85, 4.2, "Face size", "Median face crop: 121 px for live, 185 px for spoof.\n\nEffect: big, sharp faces look like spoofs. Later the CNN turned out to use exactly this (version 7).",
    { badge: "!", badgeColor: C.accent2, bodyFull: true });
  card(s, 8.8, 1.75, 3.9, 4.2, "Chroma subsampling", "Hypothesis: classes saved with different colour subsampling.\n\nResult: all checked images are 4:2:0. Rejected.",
    { badge: "\u2713", badgeColor: C.accent6, bodyFull: true });
  s.addText("Version 2 colour LBP still rejected my face in a dim, backlit classroom (P(spoof) 0.79\u20130.91).", { x: 0.6, y: 6.15, w: 12.1,
    h: 0.45, fontSize: 15, italic: true, color: C.accent1, margin: 0, isTextBox: true });
}
// 16
{
  const s = content("Ideas that did not work, and why we dropped them", "Stage 6 \u00b7 Iteration and debugging",
    "Each idea was reasonable and was tested properly, then dropped because it failed the keep rule. Webcam thresholds " +
    "failed for a clear reason: a phone showing another person's photo scored lower than my real face, so no threshold " +
    "could separate them. The problem was the data and what the features could see, not the threshold.");
  const f = [["Lighting augmentation (v3)", "Extra copy of every image with random light and colour. Test HTER worse: 25.1% \u2192 27.4%. Classroom still SPOOF."],
    ["Live-only augmentation, resolution normalisation", "No consistent gain on a 4,000-image trial (colour HTER 28.4% \u2192 31.5% / 28.3%). Resolution later worked for the CNN (v7)."],
    ["Separate webcam thresholds", "Held-out HTER: Gray 60%, Colour 40%, CNN 36%. Thresholds deleted."]];
  f.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 1.75, 3.85, 3.15, h, b, { badge: "\u2717", badgeColor: C.accent2, headSize: 15, bodyFull: true }));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.2, w: 12.1, h: 1.3, rectRadius: 0.12, fill: { color: C.text1 },
    line: { color: C.text1 }, objectName: "keep rule" });
  s.addText([{ text: "Keep rule: ", options: { bold: true, color: C.accent4 } },
    { text: "a change is kept only if it helps both the dataset test sets and the webcam test.", options: { color: C.background1 } }],
    { x: 1.0, y: 5.2, w: 11.3, h: 1.3, fontSize: 19, valign: "middle", margin: 0, isTextBox: true });
}
// 17
{
  const s = content("What worked: webcam-style data, sharper features", "Stage 6 \u00b7 Iteration and debugging",
    "Adding NUAA and LCC-FASD alone barely moved the webcam AUC, which stayed near 0.6. The jump came from a " +
    "webcam-weighted mix together with 128 by 128 faces and a second LBP radius: screen and print patterns are smaller " +
    "than a pixel at 64 by 64. LPQ then added blur robustness, and averaging the two models' scores gave the best balance.");
  const labels = ["CelebA only\n64px", "+NUAA\n64px", "+LCC\n64px", "+both\n64px", "weighted mix\n64px", "mix 128px\nR=1,2", "LPQ\nonly", "LBP+LPQ\nfusion"];
  const vals = [0.59, 0.68, 0.59, 0.66, 0.69, 0.83, 0.92, 0.90];
  s.addChart(pres.charts.BAR, [{ name: "Webcam AUC", labels, values: vals }], chartBase({
    x: 0.6, y: 1.6, w: 8.0, h: 5.1, barDir: "col", showTitle: true, title: "Webcam AUC of the colour model (0.5 = guessing)",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", valAxisMinVal: 0.4, valAxisMaxVal: 1.0,
    valAxisMajorUnit: 0.1, showLegend: false, chartColors: ["B7C2CF", "B7C2CF", "B7C2CF", "B7C2CF", "B7C2CF", HEX.accent1, HEX.accent1, HEX.accent1],
    invertedColors: undefined, barGapWidthPct: 60, catAxisLabelFontSize: 10,
  }));
  const t = [["Data alone: little change", "Each dataset helped its own test set, not the webcam."],
    ["128px + 2 radii: biggest jump", "0.69 \u2192 0.83; 9 of 11 webcam clips right."],
    ["LPQ + score fusion: best balance", "Phone frames accepted: 22% \u2192 1.6% in the trial."]];
  t.forEach(([h, b], i) => card(s, 8.9, 1.65 + i * 1.7, 3.8, 1.5, h, b, { flat: true, headSize: 15, bodySize: 13, bodyFull: true }));
}
// 17b ------------------------------------------------------------- v6 / v7
{
  const s = content("A stronger CNN, then a third shortcut: sharp = spoof", "Stage 6 \u00b7 Iteration and debugging",
    "Version 6 trained the CNN on all 39,643 training faces with balanced sampling and webcam-style augmentation, and " +
    "added the hybrid. It was better on every test set, but in the live app it called my real face a spoof with high " +
    "confidence. Instead of guessing, we changed my recorded real clips one property at a time. Brightening did not " +
    "help; shrinking the face to less detail flipped it to REAL. CelebA-Spoof spoof photos are bigger and sharper, so " +
    "the CNN had learned that fine detail means spoof. The fix caps the detail: every face is shrunk to 112 pixels and " +
    "scaled back up, in training, testing and the app. The size came from the training data, not from my clips.");
  s.addText("v6 CNN on my real clips: P(spoof), threshold 0.279", { x: 0.6, y: 1.65, w: 6.6, h: 0.4, fontSize: 16, bold: true,
    color: C.text1, margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  const rows = [["Classroom, dim", "1.00", "0.33", "1.00"], ["Home, blurry", "0.57", "0.16", "0.71"], ["House #1", "0.01", "0.00", "0.11"],
    ["House #2", "0.09", "0.01", "0.42"], ["House, dark", "0.96", "0.27", "0.99"], ["Room, good light", "0.12", "0.00", "0.28"]];
  s.addTable(tableRows(["Real clip", "As recorded", "Shrunk to 80 px", "Brighter"], rows, { size: 14 }),
    { x: 0.6, y: 2.15, w: 6.6, colW: [2.1, 1.4, 1.7, 1.4], rowH: 0.5, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  s.addText("Less detail \u2192 REAL; brighter \u2192 no help. The cue was sharpness, not darkness.", { x: 0.6, y: 5.85, w: 6.6,
    h: 0.7, fontSize: 15, italic: true, color: C.accent1, margin: 0, isTextBox: true });
  const c = [["v6: all data + webcam-style aug.", "Better on every test set (CelebA 12.0 \u2192 9.1% HTER) and a hybrid added, but still confidently wrong on my face.", C.accent4, "6"],
    ["Fix: detail cap (112 px)", "Every face shrunk to 112 px and back to 224, one shared function; training and app paths give identical images.", C.accent1, "7"],
    ["Result on the webcam", "Real frames rejected 43% \u2192 38%, phone frames accepted 3% \u2192 0%, 9 of 11 clips. Test HTER rose a little (9.1 \u2192 11.6%).", C.accent6, "\u2713"]];
  c.forEach(([h, b, col, badge], i) => card(s, 7.6, 1.65 + i * 1.7, 5.1, 1.5, h, b,
    { badge, badgeColor: col, headSize: 15, bodySize: 12.5, bodyFull: true }));
}
// 18
{
  const s = content("Seven versions, each tested on data and webcam", "Stage 6 \u00b7 Iteration and debugging",
    "Version 1 numbers were inflated by the JPEG shortcut. From version 2 the numbers are honest. The colour model went " +
    "from 4 to 9 correct webcam clips while its test error stayed about the same. Version 6 gave the CNN all the data, " +
    "version 7 removed the sharpness shortcut: the CNN now gets 9 of 11 clips and accepts no phone frame, and the " +
    "hybrid does the same.");
  const rows = [["v1", "Baseline as in the brief (64px, CelebA only)", "28.7%", "6.8%", "4.1%", "real face always SPOOF"],
    ["v2", "JPEG normalisation (shortcut removed)", "35.6%", "25.1%", "8.5%", "5 / 4 / 6"],
    ["v3", "Lighting augmentation of every image", "34.9%", "27.4%", "8.5%", "6 / 7 / 6"],
    ["v4", "3-dataset mix, 128px, R=1,2, LBP+LPQ fusion", "35.7%", "25.3%", "8.5%", "6 / 9 / 6"],
    ["v5", "CNN retrained on the mix (local GPU)", "35.7%", "25.3%", "12.0%", "6 / 9 / 7"],
    ["v6", "CNN on all data, balanced, webcam-style aug.; hybrid", "35.7%", "25.3%", "9.1%", "6 / 9 / 8 (hybrid 8)"],
    ["v7", "CNN with a detail cap (112 px)", "35.7%", "25.3%", "11.6%", "6 / 9 / 9 (hybrid 9)"]];
  s.addTable(tableRows(["Version", "Main change", "Gray HTER", "Colour HTER", "CNN HTER", "Webcam clips right (G / C / CNN)"], rows,
    { size: 12, boldRows: [6], leftCols: [1] }), { x: 0.6, y: 1.5, w: 12.1, colW: [0.9, 4.7, 1.2, 1.3, 1.2, 2.8], rowH: 0.42,
    border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  stat(s, 0.6, 5.0, 3.5, "4 \u2192 9", "webcam clips right, colour model (of 11)");
  stat(s, 4.6, 5.0, 3.8, "6 \u2192 9", "webcam clips right, CNN (v2 \u2192 v7)", C.accent4);
  stat(s, 8.9, 5.0, 3.8, "0%", "phone frames accepted by the CNN and the hybrid (v7)", C.accent5);
}

// =====================================================================================
section("Results");
// 19
{
  const s = content("Final results: the CNN and hybrid lead, colour beats grey", "Results",
    "HTER is the average of the two error rates, false acceptance and false rejection, so lower is better, and unlike " +
    "accuracy it is not fooled by an unbalanced test set: a model that always says spoof gets 90% accuracy on LCC-FASD " +
    "but 50% HTER. Colour LBP plus LPQ beats grey LBP on every test set, confirming the proposal. The final CNN beats " +
    "the colour model on all three, and the hybrid is by far the best on NUAA, 0.36% HTER.");
  s.addChart(pres.charts.BAR, [
    { name: "Gray LBP", labels: ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD"], values: [35.7, 18.7, 24.0] },
    { name: "Colour LBP + LPQ", labels: ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD"], values: [25.3, 5.4, 12.7] },
    { name: "CNN", labels: ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD"], values: [11.6, 3.8, 7.3] },
    { name: "Hybrid", labels: ["CelebA-Spoof", "NUAA (new people)", "LCC-FASD"], values: [12.0, 0.4, 7.5] }],
    chartBase({ x: 0.6, y: 1.6, w: 7.9, h: 5.1, barDir: "col", barGrouping: "clustered", showTitle: true,
      title: "HTER on the three test sets (%, lower is better)", showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 40, valAxisMajorUnit: 10, showLegend: true,
      legendPos: "b", chartColors: MODEL_COLORS, barGapWidthPct: 60, dataLabelFontSize: 10 }));
  const rows = [["Gray LBP", "64.3%", "0.736"], ["Colour LBP + LPQ", "74.7%", "0.835"], ["CNN", "88.4%", "0.972"], ["Hybrid", "88.0%", "0.946"]];
  s.addText("CelebA-Spoof test set", { x: 8.9, y: 1.7, w: 3.8, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0,
    isTextBox: true, fontFace: THEME.headFontFace });
  s.addTable(tableRows(["Model", "Accuracy", "AUC"], rows, { size: 13 }), { x: 8.9, y: 2.2, w: 3.8, colW: [1.9, 1.0, 0.9],
    rowH: 0.45, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  s.addText(bullets(["Hybrid on NUAA: 0.36% HTER, 99.6% accuracy",
    "Colour fusion beats both of its halves on CelebA-Spoof and NUAA"], 14),
    { x: 8.9, y: 4.7, w: 3.8, h: 1.9, color: C.text2, valign: "top", margin: 0, isTextBox: true });
}
// 19b ------------------------------------------------------------ confusion matrices
{
  const s = content("Confusion matrices: TPR, FPR, PPV and accuracy", "Results",
    "The positive class is spoof, because the job is to catch attacks. Each face lands in one of four cells: TP, a spoof " +
    "caught; FN, a spoof let in; FP, a real person rejected; TN, a real person accepted. TPR is the share of attacks " +
    "caught, which is one minus FAR. FPR is the share of real people rejected, the same as FRR. PPV is how often a SPOOF " +
    "answer is right; it depends on how many spoofs the test set has, so it looks high on LCC-FASD almost automatically.");
  image(s, OUTF("confusion_matrices.png"), 0.6, 1.5, 7.2, 1.419, "Confusion matrices of the four models on three test sets");
  s.addText("CelebA-Spoof test set (2,000 real, 2,000 spoof)", { x: 8.2, y: 1.6, w: 4.5, h: 0.4, fontSize: 15, bold: true,
    color: C.text1, margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  const rows = [["Gray LBP", "40.5%", "11.8%", "77.3%", "64.3%"], ["Colour", "66.6%", "17.2%", "79.5%", "74.7%"],
    ["CNN", "80.9%", "4.1%", "95.2%", "88.4%"], ["Hybrid", "81.0%", "5.1%", "94.1%", "88.0%"]];
  s.addTable(tableRows(["Model", "TPR", "FPR", "PPV", "ACC"], rows, { size: 13, boldRows: [2] }),
    { x: 8.2, y: 2.1, w: 4.5, colW: [1.3, 0.8, 0.8, 0.8, 0.8], rowH: 0.45, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  card(s, 8.2, 4.55, 4.5, 2.05, "Reading the CNN row", "It catches 81% of attacks, rejects only 4% of real people, and when it says SPOOF it is right 95% of the time.",
    { flat: true, headSize: 15, bodySize: 13, bodyFull: true });
}
// 20
{
  const s = content("ROC curves: ranking real above spoof", "Results",
    "Each curve shows every possible threshold. The closer to the top-left corner, the better. The dot is each model's " +
    "fixed threshold, chosen on training or validation data, never on the test set. AUC of 1 is perfect, 0.5 is guessing.");
  image(s, OUTF("roc.png"), 1.15, 1.45, 11.0, 3.06, "ROC curves on three test sets");
  const a = [["CelebA-Spoof", "0.736 / 0.835 / 0.972 / 0.946"], ["NUAA (new people)", "0.888 / 0.993 / 0.9995 / 0.9999"], ["LCC-FASD", "0.835 / 0.926 / 0.983 / 0.977"]];
  a.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 5.35, 3.85, 1.3, h, "AUC  Gray / Colour / CNN / Hybrid:  " + b,
    { flat: true, headSize: 15, bodySize: 13, bodyFull: true }));
}
// 21
{
  const s = content("Which attacks are hardest to catch?", "Results",
    "FAR here is the share of each attack type that the model accepted as live, so lower is better. For the texture models, " +
    "prints are hardest, posters most of all. Screens are easier thanks to moire and colour shifts. Grey LBP accepts 84% " +
    "of 3D masks; colour cuts that to 34% and the CNN to 1.5%. For the CNN, PC screens and A4 prints are hardest.");
  const labels = ["Prints (1-3)", "Paper masks (4-6)", "Screens (7-9)", "3D mask (10)", "NUAA prints", "LCC-FASD screens"];
  s.addChart(pres.charts.BAR, [
    { name: "Gray LBP", labels, values: [74.3, 49.5, 46.7, 84.0, 35.6, 21.4] },
    { name: "Colour LBP + LPQ", labels, values: [47.2, 27.5, 25.5, 33.5, 9.3, 16.4] },
    { name: "CNN", labels, values: [24.5, 15.7, 23.0, 1.5, 0.1, 5.3] },
    { name: "Hybrid", labels, values: [28.0, 13.2, 21.5, 1.5, 0.2, 6.4] }],
    chartBase({ x: 0.6, y: 1.6, w: 8.6, h: 5.1, barDir: "col", barGrouping: "clustered", showTitle: true,
      title: "Spoofs accepted as live (FAR, %) by attack group", showValue: true, dataLabelPosition: "outEnd",
      dataLabelFormatCode: "0", valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 20, showLegend: true, legendPos: "b",
      chartColors: MODEL_COLORS, barGapWidthPct: 50, dataLabelFontSize: 9, catAxisLabelFontSize: 11 }));
  const t = [["Hardest overall", "Printed posters: Colour 53%, CNN 24.5%"], ["Hardest for the CNN", "PC screens 51%, A4 prints 39.5%"],
    ["Easiest for the CNN", "3D masks 1.5%, NUAA prints 0.1%"]];
  t.forEach(([h, b], i) => card(s, 9.5, 1.65 + i * 1.7, 3.2, 1.5, h, b, { flat: true, headSize: 15, bodySize: 13, bodyFull: true }));
}
// 22
{
  const s = content("Real-world test: 11 recorded webcam clips", "Results",
    "Six clips of my real face in different light and five clips of a phone showing a face. The clip verdict is the " +
    "average spoof probability over the clip, like the 10-frame smoothing in the app. The colour model gets 9 of 11 but " +
    "lets one phone clip of another person through. The final CNN and the hybrid also get 9 of 11 and let not a single " +
    "phone frame through; they still reject my face in the dark room. In the live app they were clearly the best.");
  image(s, FIG("webcam_clips.png"), 0.6, 1.6, 6.6, 2.13, "Per-clip webcam verdicts");
  const rows = [["Gray LBP", "65%", "29%", "6 / 11"], ["Colour LBP + LPQ", "30%", "32%", "9 / 11"], ["CNN, final (v7)", "38%", "0%", "9 / 11"],
    ["Hybrid, final", "35%", "0%", "9 / 11"], ["CNN v6 (no cap)", "43%", "3.1%", "8 / 11"], ["CNN v5 (mix)", "48%", "4%", "7 / 11"]];
  s.addTable(tableRows(["Model", "Real rejected", "Phone accepted", "Clips right"], rows, { size: 14, boldRows: [2, 3] }),
    { x: 7.5, y: 1.7, w: 5.2, colW: [1.9, 1.1, 1.2, 1.0], rowH: 0.5, border: { type: "solid", pt: 0.5, color: "DDE3EA" }, valign: "middle" });
  s.addText("Frame-level rates over 270 frames. 11 clips is a small test: it is evidence, not proof.", { x: 7.5, y: 5.5,
    w: 5.2, h: 0.8, fontSize: 13, italic: true, color: C.text2, margin: 0, isTextBox: true });
}
// 23
{
  const s = content("CNN training and speed on a laptop CPU", "Results",
    "The final CNN trained for 12 epochs in about ten minutes on the laptop GPU. The best validation error was at " +
    "epoch 8, so that checkpoint was kept: choosing by validation stops overfitting. On the CPU every model is fast " +
    "enough for a live demo; LPQ is the slow part of the colour model, and the hybrid runs both models.");
  image(s, OUTF("cnn_training_curve.png"), 0.6, 1.55, 7.5, 3.0, "CNN training curve");
  s.addText(bullets(["Best epoch 8: validation HTER 2.4%, accuracy 97.6%, AUC 0.998",
    "Threshold 0.449 at the validation equal-error point", "35,683 training / 3,960 validation faces, split by person"], 14),
    { x: 0.6, y: 4.8, w: 7.5, h: 1.8, color: C.text2, valign: "top", margin: 0, isTextBox: true });
  s.addText("Time per face (CPU, no detector)", { x: 8.6, y: 1.65, w: 4.1, h: 0.4, fontSize: 16, bold: true, color: C.text1,
    margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  [["5 ms", "Gray LBP", C.accent3], ["48 ms", "Colour LBP + LPQ", C.accent1], ["13 ms", "CNN (MobileNetV3)", C.accent4],
    ["49 ms", "Hybrid (both)", C.accent5]].forEach(([n, l, col], i) => {
    s.addText(n, { x: 8.6, y: 2.2 + i * 1.1, w: 2.0, h: 0.95, fontSize: 36, bold: true, color: col, margin: 0, isTextBox: true,
      fontFace: THEME.headFontFace, valign: "middle" });
    s.addText(l, { x: 10.7, y: 2.2 + i * 1.1, w: 2.0, h: 0.95, fontSize: 15, color: C.text2, margin: 0, isTextBox: true, valign: "middle" });
  });
}

// =====================================================================================
section("7\u20139 Deployment, observability and maintenance");
// 24
{
  const s = content("Deployment: a Gradio web app with a live webcam", "Stage 7 \u00b7 Deployment",
    "The app loads every model once at start-up. In the live tab each frame's largest face is boxed green for REAL or " +
    "red for SPOOF, with a confidence; the spoof probability is averaged over 10 frames so the label doesn't flicker. " +
    "Because thresholds differ, each model's threshold is mapped to 50% before showing a confidence. Hugging Face " +
    "deployment is prepared but not done, and the browser stream is slow, about one processed frame per second.");
  const tabs = [["Live demo", "Webcam stream, REAL / SPOOF box, drop-down with all 4 models incl. the hybrid, Compare-all, 10-frame smoothing"],
    ["Upload image", "The same prediction on an uploaded photo"], ["Results", "Metrics table, ROC curves, per-attack chart, training curve"]];
  tabs.forEach(([h, b], i) => card(s, 0.6, 1.7 + i * 1.65, 6.3, 1.45, h, b, { badge: i + 1, headSize: 16, bodySize: 13 }));
  s.addText("Deployment checklist", { x: 7.4, y: 1.7, w: 5.3, h: 0.45, fontSize: 17, bold: true, color: C.text1, margin: 0,
    isTextBox: true, fontFace: THEME.headFontFace });
  const chk = [["Runs locally (python app.py)", true], ["Models load once at start-up", true], ["Pinned requirements, CPU torch", true],
    ["No dataset images in the app files", true], ["Hugging Face Space", false], ["Fast live stream (now ~1 fps)", false]];
  chk.forEach(([t, ok], i) => {
    const y = 2.3 + i * 0.7;
    s.addShape(pres.shapes.OVAL, { x: 7.4, y, w: 0.42, h: 0.42, fill: { color: ok ? C.accent6 : C.accent2 }, line: { color: ok ? C.accent6 : C.accent2 } });
    s.addText(ok ? "\u2713" : "\u2717", { x: 7.4, y, w: 0.42, h: 0.42, fontSize: 15, bold: true, color: C.background1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
    s.addText(t, { x: 8.0, y, w: 4.7, h: 0.42, fontSize: 15, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
  });
}
// 24b -------------------------------------------------------------- release process
{
  const s = content("Release process: how a new model version goes live", "Stage 7 \u00b7 Deployment",
    "Every model version followed the same release steps. Train, evaluate on the three test sets and the webcam clips, " +
    "and apply the keep rule. If it passes, back up the current version, promote the new one, rebuild the figures, " +
    "report and deck, and smoke-test the app. Rolling back means copying the backup folder back and restarting the app. " +
    "The Hugging Face Space is the planned public deployment.");
  const st = ["Train", "Evaluate: 3 test sets + webcam", "Keep rule", "Back up old version (models/vN)", "Promote to models/",
    "Rebuild figures, report, deck", "App smoke test"];
  const w = 1.6, g = 0.15;
  st.forEach((t, i) => {
    const x = 0.6 + i * (w + g);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.75, w, h: 1.25, rectRadius: 0.1, fill: { color: i === 2 ? C.accent2 : C.text1 },
      line: { color: i === 2 ? C.accent2 : C.text1 }, objectName: `release ${t}` });
    s.addText(String(i + 1), { x, y: 1.8, w, h: 0.4, fontSize: 16, bold: true, color: C.accent4, align: "center", margin: 0,
      isTextBox: true, fontFace: THEME.headFontFace });
    s.addText(t, { x: x + 0.06, y: 2.2, w: w - 0.12, h: 0.75, fontSize: 12, bold: true, color: C.background1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
  });
  const c = [["Rollback", "Copy models/vN back into models/ and restart the app (models load once at start-up). Used for v5, v6 comparisons."],
    ["Hugging Face Space (planned)", "Upload app.py, src/, models/, result figures and pinned requirements. Never data/ or webcam_data/. Free CPU: skip frames to keep it live."],
    ["Two environments", "CPU environment runs the app and texture models; GPU environment trains the CNN. Both import the same shared code."]];
  c.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 3.45, 3.85, 2.9, h, b, { badge: i + 1, badgeColor: C.accent5, headSize: 15, bodySize: 13, bodyFull: true }));
}
// 24d -------------------------------------------------------------- docker (future deployment)
{
  const s = content("Future deployment: packaging the app in Docker", "Stage 7 \u00b7 Deployment",
    "For the course demo, a Hugging Face Space with the Gradio SDK is the simplest route. For anything beyond that, the " +
    "plan is a Docker image. A container packs the operating-system libraries, the exact Python packages, the CPU build " +
    "of PyTorch, the face detector and the model files into one image that runs the same on my laptop, on a Hugging " +
    "Face Docker Space or on any cloud service. It also fixes our two-environment problem, and image tags such as v7 " +
    "make rollback a one-line change. A dockerignore file keeps the dataset and webcam folders out of the image, as " +
    "the licence requires.");
  const why = [["Same everywhere", "One image with OS libraries, pinned packages, CPU PyTorch, YuNet and the models."],
    ["Runs anywhere", "Laptop, Hugging Face Docker Space, Cloud Run, Azure or AWS: same command."],
    ["Versioned releases", "Tag images antispoof:v6, :v7; roll back by running the old tag."],
    ["Licence-safe", ".dockerignore excludes data/, features/ and webcam_data/."]];
  why.forEach(([h, b], i) => {
    const y = 1.65 + i * 1.25;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 5.6, h: 1.12, rectRadius: 0.1, fill: { color: C.background2 },
      line: { color: C.background2 }, objectName: `docker card ${h}` });
    s.addShape(pres.shapes.OVAL, { x: 0.8, y: y + 0.31, w: 0.5, h: 0.5, fill: { color: C.accent5 }, line: { color: C.accent5 } });
    s.addText(String(i + 1), { x: 0.8, y: y + 0.31, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: h, options: { bold: true, color: C.text1, fontSize: 15, breakLine: true, fontFace: THEME.headFontFace } },
      { text: b, options: { color: C.text2, fontSize: 12.5 } }], { x: 1.5, y: y + 0.08, w: 4.55, h: 0.96, valign: "middle",
      margin: 0, isTextBox: true });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.5, y: 1.65, w: 6.2, h: 3.55, rectRadius: 0.1, fill: { color: C.text1 },
    line: { color: C.text1 }, objectName: "dockerfile panel" });
  const code = ["# Dockerfile (sketch)", "FROM python:3.10-slim", "RUN apt-get update && apt-get install -y libglib2.0-0 libgl1",
    "WORKDIR /app", "COPY requirements.txt .", "RUN pip install --no-cache-dir -r requirements.txt \\",
    "    --extra-index-url https://download.pytorch.org/whl/cpu", "COPY app.py ./", "COPY src/ src/", "COPY models/ models/",
    "COPY outputs/*.png outputs/*.csv outputs/", "ENV GRADIO_SERVER_NAME=0.0.0.0", "EXPOSE 7860", "CMD [\"python\", \"app.py\"]"];
  s.addText(code.map((t, i) => ({ text: t, options: { breakLine: i < code.length - 1, color: i === 0 ? HEX.accent3 : "EEF2F5" } })),
    { x: 6.75, y: 1.8, w: 5.8, h: 3.3, fontFace: "Courier New", fontSize: 10.5, valign: "top", margin: 0, isTextBox: true });
  s.addText("Roadmap", { x: 6.5, y: 5.35, w: 6.2, h: 0.4, fontSize: 15, bold: true, color: C.text1, margin: 0, isTextBox: true,
    fontFace: THEME.headFontFace });
  [["Now", "local Gradio app", C.accent6], ["Next", "HF Space (Gradio SDK)", C.accent4], ["Later", "Docker image + CI build", C.accent5]]
    .forEach(([h, b, col], i) => {
      const x = 6.5 + i * 2.1;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 5.8, w: 1.95, h: 0.85, rectRadius: 0.1, fill: { color: col }, line: { color: col },
        objectName: `roadmap ${h}` });
      s.addText([{ text: h, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: 11 } }],
        { x: x + 0.05, y: 5.8, w: 1.85, h: 0.85, fontSize: 13, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
    });
}
// 24c -------------------------------------------------------------- observability
{
  const s = content("Observability: seeing what the system is doing", "Stage 8 \u00b7 Observability",
    "Observability is what made debugging possible. The app shows each model's raw spoof probability, the smoothed " +
    "average and the time per face. A debug switch saved frames from the live app, which is how we found the JPEG " +
    "shortcut. Training and evaluation write logs and per-frame CSVs, and the face-brightness column showed that the " +
    "remaining failures were in dim light. What is missing for a real deployment: a prediction log without images, " +
    "latency and frame-rate monitoring, drift alerts, and a way for users to report mistakes.");
  const done = [["Live: P(spoof), smoothed average, confidence and ms per face for every model"],
    ["Debug mode (ANTISPOOF_DEBUG=1) saves every 10th frame locally: found the JPEG shortcut"],
    ["Training logs per epoch (loss, val accuracy, HTER, AUC) and a training-curve plot"],
    ["Evaluation CSVs per test set, per attack and per webcam frame, incl. face brightness"]];
  const next = [["Prediction log without images: time, model, score, face size, brightness, latency"],
    ["Frame-rate and latency dashboard (the live stream is ~1 fps today)"],
    ["Drift alerts: live score, brightness and face-size distributions vs training"],
    ["A \u201cthis was wrong\u201d button to collect labelled real-world cases (with consent)"]];
  [["In place", done, C.accent6, "\u2713", 0.6], ["Next", next, C.accent2, "+", 6.75]].forEach(([head, items, col, mark, x]) => {
    s.addText(head, { x, y: 1.65, w: 5.9, h: 0.45, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true,
      fontFace: THEME.headFontFace });
    items.forEach(([t], i) => {
      const y = 2.25 + i * 1.05;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 0.9, rectRadius: 0.1, fill: { color: C.background2 },
        line: { color: C.background2 }, objectName: `obs ${head} ${i}` });
      s.addShape(pres.shapes.OVAL, { x: x + 0.18, y: y + 0.22, w: 0.46, h: 0.46, fill: { color: col }, line: { color: col } });
      s.addText(mark, { x: x + 0.18, y: y + 0.22, w: 0.46, h: 0.46, fontSize: 15, bold: true, color: C.background1, align: "center",
        valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: x + 0.8, y, w: 5.0, h: 0.9, fontSize: 13.5, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
    });
  });
}
// 25
{
  const s = content("Maintenance: keeping results traceable and data safe", "Stage 9 \u00b7 Maintenance",
    "Without version control, maintenance relied on discipline: backup folders for every model version, written logs " +
    "of training runs, scripts that regenerate every figure, the report and this deck, and a gitignore that keeps the " +
    "dataset, features and webcam clips out of any future repository.");
  const m = [["Version backups", "models/, outputs/ and features/ copied to v1\u2013v6 folders before each big change"],
    ["Run logs", "Training, CNN and webcam logs saved (e.g. cnn_train_log_v7.txt, webcam_eval_v7.txt)"],
    ["Reproducible documents", "make_figures.py, build_report.py and build_presentation.js rebuild every figure and document"],
    ["Data protection", ".gitignore covers data/, features/, webcam_data/; no face images in any figure"],
    ["Pinned environment", "requirements.txt pins every package version for the app"],
    ["Shared modules", "One fix in features.py reaches training, evaluation and the app at once"]];
  m.forEach(([h, b], i) => card(s, 0.6 + (i % 3) * 4.1, 1.75 + Math.floor(i / 3) * 2.45, 3.85, 2.2, h, b,
    { badge: i + 1, headSize: 15, bodySize: 13, bodyFull: true }));
}

// 25b -------------------------------------------------------------- security and privacy
{
  const s = content("Security and privacy across every stage", "Cross-cutting \u00b7 Security and privacy",
    "Anti-spoofing is itself a security feature, so we were explicit about the threat model: print, replay and mask " +
    "attacks are in scope; injecting a fake video stream through a virtual camera, deepfakes and adversarial patches " +
    "are not, and are future work. Data protection followed the licence: no dataset or webcam face image leaves the " +
    "laptop or appears in any document. The app processes frames in memory and stores nothing unless debug mode is on. " +
    "A public Space would send webcam frames to a server, so it would need a privacy notice.");
  const c = [["Threat model", "In scope: prints, screen replays, paper and 3D masks. Out of scope (future): virtual-camera injection, deepfakes, adversarial patches."],
    ["Data protection", "Licence: non-commercial research. data/, features/ and webcam_data/ git-ignored; no face images in the app, report or deck."],
    ["App privacy", "Frames processed in memory, not stored; debug capture off by default. A public Space needs a privacy notice."],
    ["Honest evaluation", "Thresholds never tuned on test or webcam data; webcam clips used for testing and diagnosis only."]];
  c.forEach(([h, b], i) => card(s, 0.6 + (i % 2) * 6.15, 1.7 + Math.floor(i / 2) * 2.45, 5.95, 2.2, h, b,
    { badge: i + 1, badgeColor: C.accent5, headSize: 16, bodySize: 14, bodyFull: true }));
}

// =====================================================================================
section("Areas of improvement");
// 27
{
  const s = content("Areas of improvement: the research", "Improvements \u00b7 Research",
    "The clearest research gap is data: more people, skin tones, cameras and attack types, with a separate calibration " +
    "split so thresholds can be set for webcams. Standard cross-dataset protocols would allow fair comparison with " +
    "published work. Two items from the original list are now done: the stronger CNN and the LBP plus CNN hybrid. Next " +
    "on the method side: richer texture, motion cues, better dim-light performance and a learned hybrid.");
  const items = [["Bigger, fairer webcam data", "More people, skin tones, rooms and cameras; a separate calibration split."],
    ["Standard protocols", "Replay-Attack and OULU-NPU cross-dataset tests for fair comparison."],
    ["Richer texture", "CoALBP (co-occurring LBP) and more scales, as in the colour-texture literature."],
    ["Motion cues", "LBP-TOP on short videos: blinking and movement a photo lacks."],
    ["Dim-light real faces", "The last webcam errors: low-light real faces in training, or exposure correction."],
    ["Learned hybrid", "A stacking classifier on validation scores instead of a plain average; CDCN or pixel-wise CNNs."],
    ["Domain generalisation", "Methods and foundation models (CLIP, DINOv2) built for new cameras."],
    ["Face size and fairness", "A \u201cmove closer\u201d check, and error rates measured per group."]];
  items.forEach(([h, b], i) => card(s, 0.6 + (i % 4) * 3.07, 1.7 + Math.floor(i / 4) * 2.5, 2.85, 2.3, h, b,
    { badge: i + 1, badgeColor: C.accent5, headSize: 14, bodySize: 13, bodyFull: true }));
}

// =====================================================================================
section("Conclusion");
// 28
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle });
  s.addText("What this project taught us", { x: 0.8, y: 0.6, w: 11.7, h: 0.9, fontSize: 36, bold: true, color: C.background1,
    margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  const l = [["Test on real use early", "93% on the test set hid a system that failed on the first webcam frame."],
    ["Check the data, not just the code", "JPEG quality, lighting and image sharpness were shortcuts the models used."],
    ["Data and features change together", "More data helped only once the features could see finer detail."],
    ["Colour beats grey; CNN + hybrid lead", "Colour won every test, as predicted. With shortcuts removed, the CNN and hybrid let no phone through."]];
  l.forEach(([h, b], i) => {
    const x = 0.8 + (i % 2) * 6.0, y = 1.85 + Math.floor(i / 2) * 2.0;
    s.addShape(pres.shapes.OVAL, { x, y: y + 0.05, w: 0.55, h: 0.55, fill: { color: C.accent4 }, line: { color: C.accent4 } });
    s.addText(String(i + 1), { x, y: y + 0.05, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.text1, align: "center",
      valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: h, options: { bold: true, color: C.background1, fontSize: 19, breakLine: true } },
      { text: b, options: { color: C.background2, fontSize: 15 } }], { x: x + 0.8, y, w: 4.9, h: 1.6, margin: 0,
      isTextBox: true, valign: "top" });
  });
  s.addText("Thank you \u2014 questions?", { x: 0.8, y: 6.2, w: 11.7, h: 0.7, fontSize: 26, bold: true, color: C.accent4,
    margin: 0, isTextBox: true, fontFace: THEME.headFontFace });
  s.addNotes("Close with the four lessons. Final numbers to remember: colour LBP plus LPQ, HTER 25.3, 5.4 and 12.7% on the " +
    "three test sets and 9 of 11 webcam clips; final CNN 11.6, 3.8 and 7.3%; hybrid 12.0, 0.4 and 7.5%; the CNN and " +
    "hybrid accept no phone frame on the webcam. Then invite questions; a live demo of the app " +
    "can follow (python app.py).");
}

(async () => {
  const out = path.join(ROOT, "docs", process.env.DECK_NAME || "22606647_Face_Anti-Spoofing_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("saved", out);
})();
