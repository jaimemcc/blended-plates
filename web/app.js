const HEIGHT = 50 * Math.sqrt(3);
const TRIANGLE = [[0, 0], [100, 0], [50, HEIGHT]];
const COLORS = ["#1f77b4", "#d06a18", "#27814b", "#c43232", "#7956aa",
  "#895f4e", "#c04a89", "#6e767d", "#8c941a"];
const MACROS = ["carbs_per_gram", "fat_per_gram", "protein_per_gram"];
const LEGACY_GROUPS = {
  fries: "A", fusilli: "A", potatoes: "A",
  chicken: "B", meatballs: "B", fishfingers: "B",
};
const NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
let pairs = [];
let selected = 0;
let dragging = null;
let loadSequence = 0;
let currentPreset = "macronutrients.csv";

const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
const subtract = (a, b) => [a[0] - b[0], a[1] - b[1]];
const addScaled = (a, b, t) => [a[0] + t * b[0], a[1] + t * b[1]];
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));

export function railFraction(point, start, end) {
  const d = subtract(end, start);
  return clamp(dot(subtract(point, start), d) / dot(d, d), 0, 1);
}

export function findTarget(rails) {
  if (rails.length < 2) return null;
  let xx = 0, xy = 0, yy = 0, bx = 0, by = 0;
  const lines = rails.map(({ start, end, fraction }) => {
    const d = subtract(end, start);
    const length = Math.hypot(...d);
    const normal = [d[0] / length, d[1] / length];
    const offset = dot(normal, addScaled(start, d, fraction));
    xx += normal[0] ** 2;
    xy += normal[0] * normal[1];
    yy += normal[1] ** 2;
    bx += normal[0] * offset;
    by += normal[1] * offset;
    return { normal, offset };
  });
  const det = xx * yy - xy * xy;
  if (det <= 1e-14 * (xx + yy) ** 2) return null;
  const target = [(bx * yy - by * xy) / det, (by * xx - bx * xy) / det];
  const [x, y] = target;
  if (y >= 0 && x >= y / Math.sqrt(3) && x <= 100 - y / Math.sqrt(3)) {
    return target;
  }
  const candidates = TRIANGLE.map((start, index) => {
    const d = subtract(TRIANGLE[(index + 1) % 3], start);
    let numerator = 0, denominator = 0;
    for (const { normal, offset } of lines) {
      const projection = dot(normal, d);
      numerator += projection * (offset - dot(normal, start));
      denominator += projection ** 2;
    }
    return addScaled(start, d, denominator ? clamp(numerator / denominator, 0, 1) : 0);
  });
  const loss = point => lines.reduce(
    (sum, { normal, offset }) => sum + (dot(normal, point) - offset) ** 2, 0
  );
  return candidates.reduce((best, point) => loss(point) < loss(best) ? point : best);
}

export function parseCSV(text) {
  const rows = [];
  let row = [], field = "", state = "plain", i = 0;
  text = text.replace(/^\uFEFF/, "");
  const endField = () => { row.push(field); field = ""; state = "plain"; };
  const endRow = () => { endField(); rows.push(row); row = []; };
  while (i < text.length) {
    const ch = text[i++];
    if (state === "quoted") {
      if (ch === '"') {
        if (text[i] === '"') { field += '"'; i++; }
        else state = "afterQuote";
      } else field += ch;
    } else if (ch === ",") {
      endField();
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i] === "\n") i++;
      endRow();
    } else if (ch === '"' && state === "plain" && field === "") {
      state = "quoted";
    } else if (state === "afterQuote" || ch === '"') {
      throw new Error("Invalid CSV quoting.");
    } else {
      field += ch;
    }
  }
  if (state === "quoted") throw new Error("Unclosed quoted CSV field.");
  if (field !== "" || row.length || state === "afterQuote") endRow();
  return rows.filter(values => values.some(value => value.trim() !== ""));
}

export function readFoods(text, legacy = false) {
  const rows = parseCSV(text);
  if (!rows.length) throw new Error("The CSV is empty.");
  const header = rows[0].map(value => value.trim());
  const required = ["food", ...MACROS, ...(legacy ? [] : ["group"])];
  if (new Set(header).size !== header.length || required.some(name => !header.includes(name))) {
    throw new Error("CSV needs unique food, group, carbs_per_gram, fat_per_gram and protein_per_gram columns.");
  }
  const groups = { A: [], B: [] };
  const names = new Set();
  rows.slice(1).forEach((values, i) => {
    if (values.length !== header.length) throw new Error(`Row ${i + 2}: incorrect number of columns.`);
    const record = Object.fromEntries(header.map((name, index) => [name, values[index].trim()]));
    const food = record.food;
    const group = legacy ? LEGACY_GROUPS[food] : record.group.toUpperCase();
    if (!food || names.has(food)) throw new Error(`Row ${i + 2}: food name is empty or duplicated.`);
    if (group !== "A" && group !== "B") throw new Error(`Row ${i + 2}: group must be A or B.`);
    if (MACROS.some(key => record[key] === "" || !Number.isFinite(Number(record[key])))) {
      throw new Error(`Row ${i + 2}: macronutrient values must be numbers.`);
    }
    const [carb, fat, protein] = MACROS.map(key => Number(record[key]));
    if ([carb, fat, protein].some(value => value < 0) || carb + fat + protein > 1) {
      throw new Error(`Row ${i + 2}: values must be nonnegative and total at most 1 gram per gram.`);
    }
    const energy = 4 * carb + 9 * fat + 4 * protein;
    if (energy <= 0) throw new Error(`Row ${i + 2}: food must have macronutrient energy.`);
    const fatPct = 900 * fat / energy;
    const proteinPct = 400 * protein / energy;
    const point = [fatPct + proteinPct / 2, proteinPct * Math.sqrt(3) / 2];
    groups[group].push({ food, point });
    names.add(food);
  });
  if (!groups.A.length || !groups.B.length) throw new Error("Include at least one food in each group A and B.");
  if (groups.A.length * groups.B.length > 100) throw new Error("A food set can have at most 100 pairings.");
  const result = [];
  for (const a of groups.A) for (const b of groups.B) {
    const direction = subtract(a.point, b.point);
    if (dot(direction, direction) < 1e-20) {
      throw new Error(`${a.food} and ${b.food} have identical macronutrient composition.`);
    }
    result.push({ a: a.food, b: b.food, start: b.point, end: a.point,
      fraction: 0.5, enabled: true, color: COLORS[result.length % COLORS.length] });
  }
  return result;
}

function svgElement(name, attrs = {}, text = null) {
  const element = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  if (text !== null) element.textContent = text;
  return element;
}

function svgLine(start, end, attrs = {}) {
  return svgElement("line", { x1: start[0], y1: -start[1], x2: end[0], y2: -end[1], ...attrs });
}

function perpendicular(pair) {
  const d = subtract(pair.end, pair.start);
  const length = Math.hypot(...d);
  const normal = [d[0] / length, d[1] / length];
  const point = addScaled(pair.start, d, pair.fraction);
  const offsets = TRIANGLE.map(vertex => dot(subtract(vertex, point), normal));
  const result = [];
  for (let i = 0; i < 3; i++) {
    const j = (i + 1) % 3;
    if (Math.abs(offsets[i]) < 1e-10) result.push(TRIANGLE[i]);
    if (offsets[i] * offsets[j] < -1e-20) {
      result.push(addScaled(TRIANGLE[i], subtract(TRIANGLE[j], TRIANGLE[i]),
        offsets[i] / (offsets[i] - offsets[j])));
    }
  }
  return result;
}

function draw() {
  const svg = $("plot");
  svg.replaceChildren();
  const grid = svgElement("g", { stroke: "#dce6e6", "stroke-width": ".25" });
  for (const t of [.2, .4, .6, .8]) for (let i = 0; i < 3; i++) {
    const a = addScaled(TRIANGLE[(i + 1) % 3], subtract(TRIANGLE[i], TRIANGLE[(i + 1) % 3]), t);
    const b = addScaled(TRIANGLE[(i + 2) % 3], subtract(TRIANGLE[i], TRIANGLE[(i + 2) % 3]), t);
    grid.append(svgLine(a, b));
  }
  svg.append(grid, svgElement("polygon", {
    points: TRIANGLE.map(([x, y]) => `${x},${-y}`).join(" "),
    fill: "none", stroke: "#395465", "stroke-width": ".6",
  }));
  for (const [text, x, y, anchor] of [
    ["100% carbs", 0, 7, "start"], ["100% fat", 100, 7, "end"],
    ["100% protein", 50, -91, "middle"],
  ]) svg.append(svgElement("text", { x, y, "text-anchor": anchor, class: "vertex-label" }, text));

  const enabled = pairs.filter(pair => pair.enabled);
  for (const pair of enabled) {
    svg.append(svgLine(pair.start, pair.end, { class: "rail", stroke: pair.color }));
    if ($("perpendiculars").checked) {
      const line = perpendicular(pair);
      if (line.length >= 2) svg.append(svgLine(line[0], line[1], { class: "guide", stroke: pair.color }));
    }
  }
  if ($("labels").checked) {
    const foods = new Map();
    for (const pair of enabled) {
      foods.set(pair.a, pair.end);
      foods.set(pair.b, pair.start);
    }
    for (const [food, [x, y]] of foods) {
      const anchor = x > 77 ? "end" : "start";
      svg.append(svgElement("text", {
        x: x + (anchor === "end" ? -1.5 : 1.5), y: -y - 1.8,
        "text-anchor": anchor, class: "food-label",
      }, food));
    }
  }
  const ordered = pairs.map((pair, index) => ({ pair, index }))
    .filter(({ pair }) => pair.enabled).sort((a, b) => (a.index === selected) - (b.index === selected));
  for (const { pair, index } of ordered) {
    const [x, y] = addScaled(pair.start, subtract(pair.end, pair.start), pair.fraction);
    svg.append(svgElement("circle", {
      cx: x, cy: -y, r: index === selected ? 2 : 1.6, fill: pair.color,
      class: `blend${index === selected ? " active" : ""}`, "data-pair": index,
    }));
  }
  const target = findTarget(enabled);
  if (target) {
    const [x, y] = target;
    const points = Array.from({ length: 10 }, (_, i) => {
      const angle = -Math.PI / 2 + i * Math.PI / 5;
      const radius = i % 2 ? 1.4 : 3.1;
      return `${x + Math.cos(angle) * radius},${-y + Math.sin(angle) * radius}`;
    }).join(" ");
    svg.append(svgElement("polygon", { points, class: "target", "data-target": "true" }));
    const protein = y / (Math.sqrt(3) / 2);
    const fat = x - protein / 2;
    const carb = 100 - fat - protein;
    const display = value => Math.max(0, value).toFixed(1);
    $("target-status").textContent = `${display(carb)}% carbs · ${display(fat)}% fat · ${display(protein)}% protein`;
  } else {
    $("target-status").textContent = "Select at least two non-parallel pairings for a unique target.";
  }
}

function buildControls() {
  const list = $("pair-list");
  list.replaceChildren();
  $("pair-count").textContent = `${pairs.length} pairings`;
  pairs.forEach((pair, index) => {
    const row = document.createElement("div");
    row.className = "pair-row";
    const line = document.createElement("div");
    line.className = "pair-line";
    const enabled = document.createElement("input");
    enabled.type = "checkbox"; enabled.checked = pair.enabled;
    enabled.setAttribute("aria-label", `Show ${pair.a} and ${pair.b}`);
    enabled.addEventListener("change", () => {
      pair.enabled = enabled.checked;
      syncControls();
      draw();
    });
    const radio = document.createElement("input");
    radio.type = "radio"; radio.name = "pair"; radio.checked = index === selected;
    radio.id = `pair-${index}`;
    radio.addEventListener("change", () => { selected = index; syncControls(); draw(); });
    const swatch = document.createElement("span");
    swatch.className = "swatch"; swatch.style.backgroundColor = pair.color;
    const name = document.createElement("label");
    name.htmlFor = radio.id; name.textContent = `${pair.a} + ${pair.b}`;
    line.append(enabled, radio, swatch, name);
    const sliderBox = document.createElement("div");
    sliderBox.className = "pair-slider";
    const slider = document.createElement("input");
    slider.type = "range"; slider.min = "0"; slider.max = "1000"; slider.step = "1";
    slider.setAttribute("aria-label", `${pair.a} share of calories in ${pair.a} and ${pair.b}`);
    const output = document.createElement("output");
    const endpoints = document.createElement("div");
    endpoints.className = "slider-endpoints";
    const left = document.createElement("span");
    left.textContent = `100% ${pair.b}`;
    const right = document.createElement("span");
    right.textContent = `100% ${pair.a}`;
    endpoints.append(left, right);
    slider.addEventListener("input", () => {
      pair.fraction = Number(slider.value) / 1000;
      selected = index;
      syncControls();
      draw();
    });
    sliderBox.append(output, slider, endpoints);
    row.append(line, sliderBox);
    row._controls = { enabled, radio, slider, output };
    list.append(row);
  });
  syncControls();
}

function syncControls() {
  [...$("pair-list").children].forEach((row, index) => {
    const { enabled, radio, slider, output } = row._controls;
    const pair = pairs[index];
    enabled.checked = pair.enabled;
    radio.checked = index === selected;
    slider.value = String(Math.round(pair.fraction * 1000));
    slider.disabled = !pair.enabled;
    const percentage = (100 * pair.fraction).toFixed(1);
    output.textContent = `${percentage}% ${pair.a}`;
    slider.setAttribute("aria-valuetext",
      `${percentage}% ${pair.a}, ${(100 * (1 - pair.fraction)).toFixed(1)}% ${pair.b} of meal calories`);
  });
}

function setFoods(text, name, legacy = false) {
  const next = readFoods(text, legacy);
  pairs = next;
  selected = 0;
  dragging = null;
  $("error").hidden = true;
  $("dataset-status").textContent = `Using ${name}`;
  buildControls();
  draw();
}

function showError(error) {
  $("error").textContent = error.message;
  $("error").hidden = false;
}

async function loadPreset(name) {
  const sequence = ++loadSequence;
  try {
    const response = await fetch(`data/${encodeURIComponent(name)}`);
    if (!response.ok) throw new Error(`Could not load the food set (HTTP ${response.status}).`);
    const text = await response.text();
    if (sequence !== loadSequence) return;
    setFoods(text, name, name === "macronutrients.csv");
    currentPreset = name;
  } catch (error) {
    if (sequence !== loadSequence) return;
    $("preset").value = currentPreset;
    showError(error);
  }
}

function eventPoint(event) {
  const svg = $("plot");
  const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
  return [p.x, -p.y];
}

$("preset").addEventListener("change", event => loadPreset(event.target.value));
$("upload").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  const sequence = ++loadSequence;
  try {
    if (file.size > 1024 * 1024) throw new Error("CSV files must be 1 MB or smaller.");
    const text = await file.text();
    if (sequence === loadSequence) {
      setFoods(text, file.name);
      $("preset").value = "";
    }
  } catch (error) {
    if (sequence === loadSequence) showError(error);
  } finally {
    event.target.value = "";
  }
});
for (const id of ["perpendiculars", "labels"]) $(id).addEventListener("change", draw);

$("plot").addEventListener("pointerdown", event => {
  if (event.button !== 0) return;
  if (event.target.dataset.target) dragging = "target";
  else if (event.target.dataset.pair !== undefined) {
    dragging = Number(event.target.dataset.pair);
    selected = dragging;
    syncControls();
  } else return;
  event.preventDefault();
  $("plot").setPointerCapture(event.pointerId);
  draw();
});
$("plot").addEventListener("pointermove", event => {
  if (dragging === null) return;
  const point = eventPoint(event);
  if (dragging === "target") {
    for (const pair of pairs) if (pair.enabled) pair.fraction = railFraction(point, pair.start, pair.end);
  } else {
    const pair = pairs[dragging];
    pair.fraction = railFraction(point, pair.start, pair.end);
  }
  syncControls();
  draw();
});
for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
  $("plot").addEventListener(event, () => { dragging = null; });
}

loadPreset(currentPreset);
