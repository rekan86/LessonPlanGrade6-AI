const $ = id => document.getElementById(id);
const DAYS = ["Sunday","Monday","Tuesday","Wednesday","Thursday"];
const COLS = ["objectives","materials","sequence","assessment","closure"];
const FIELDS = ["teacher","subject","grade","week","from","to","topic"];
let current = [];

function el(tag, props, parent) {
  const e = Object.assign(document.createElement(tag), props);
  parent.appendChild(e);
  return e;
}
DAYS.forEach((d, i) => {
  el("label", {textContent: d}, $("lessons"));
  el("input", {id: "l" + i, placeholder: "Lesson, e.g. Exercises on integers"}, $("lessons"));
  el("textarea", {id: "x" + i, rows: 2, placeholder: "Examples, homework page and exercise"}, $("lessons"));
  el("label", {textContent: d + " question photos"}, $("lessons"));
  el("input", {id: "p" + i, type: "file", accept: "image/*", multiple: true}, $("lessons"));
});
// Shrink photos so they upload quickly
async function shrink(file) {
  const img = await createImageBitmap(file);
  const s = Math.min(1, 1600 / Math.max(img.width, img.height));
  const c = Object.assign(document.createElement("canvas"), {width: img.width * s, height: img.height * s});
  c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.85).split(",")[1];
}
async function post(url, body) {
  const r = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Server error. Is MySQL running?");
  return r;
}
function show(days) {
  current = days;
  $("days").replaceChildren();
  days.forEach((day, i) => {
    const box = el("details", {open: i === 0}, $("days"));
    el("summary", {textContent: DAYS[i]}, box);
    COLS.forEach(c => {
      el("label", {textContent: c}, box);
      el("textarea", {rows: 8, value: day[c] || "", oninput: e => day[c] = e.target.value}, box);
    });
  });
  $("review").hidden = false;
}
$("gen").onclick = async () => {
  const lessons = DAYS.map((day, i) => ({day, lesson: $("l" + i).value, examples: $("x" + i).value, images: []}));
  if (!$("topic").value || lessons.some((l, i) => !l.lesson && !$("p" + i).files.length)) return $("status").textContent = "Enter the weekly topic and all 5 lessons.";
  $("gen").disabled = true;
  $("status").textContent = "The AIs are writing. This can take a few minutes.";
  try {
    for (let i = 0; i < 5; i++) lessons[i].images = await Promise.all([...$("p" + i).files].map(shrink));
    const res = await (await post("/generate", {topic: $("topic").value, lessons})).json();
    show(res.days);
    $("status").textContent = "Written by: " + res.used.join(", ") + (res.errors.length ? ". Problems: " + res.errors.join(", ") : "");
  } catch (e) { $("status").textContent = e.message; }
  $("gen").disabled = false;
};
const dmy = v => v.split("-").reverse().join("/");
$("dl").onclick = async () => {
  if (["teacher","week","from","to","topic"].some(f => !$(f).value)) return alert("Fill in teacher, week, dates and topic.");
  const info = Object.fromEntries(FIELDS.map(f => [f, $(f).value]));
  info.dates = dmy(info.from) + " – " + dmy(info.to);
  try {
    const blob = await (await post("/download", {info, days: current})).blob();
    const a = el("a", {href: URL.createObjectURL(blob), download: "Lesson_Plan_Week_" + info.week + ".docx"}, document.body);
    a.click(); a.remove();
    load();
  } catch (e) { alert(e.message); }
};
async function load() {
  const r = await fetch("/plans");
  if (!r.ok) return;
  $("saved").replaceChildren();
  (await r.json()).forEach(p => {
    const li = el("li", {}, $("saved"));
    el("button", {textContent: `Week ${p.week}: ${p.topic}`, onclick: async () => {
      const d = await (await fetch("/plans/" + p.id)).json();
      FIELDS.forEach(f => $(f).value = d.info[f] || "");
      show(d.days);
    }}, li);
  });
}
load();
