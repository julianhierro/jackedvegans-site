/* Jacked Vegans Diet Generator (vegan calorie + macro calculator).
   The maths is the original Jacked Vegans diet generator, unchanged:
   Harris-Benedict BMR x activity, lose 1% / gain 0.5% bodyweight a week,
   protein by body fat, fat 0.25 (men) / 0.3 (women) g per lb, carbs = the rest. */
(() => {
  const f = document.getElementById("dietForm");
  if (!f) return;
  const $ = (id) => document.getElementById(id);
  const F = Math.floor, R = Math.round;
  const KG = 2.20462, CM = 2.54;
  const STORE = "jv_dg_v2";
  const MULT = { 1: 1.375, 2: 1.55, 3: 1.725, 4: 1.9 };
  // Body-fat reference tiles (the same charts as the protein calculator)
  const BF = {
    0: [["8-10%", 9], ["11-12%", 11.5], ["13-15%", 14], ["16-19%", 17.5], ["20-24%", 22], ["25%+", 28]],
    1: [["15%", 15], ["17%", 17], ["20%", 20], ["22%", 22], ["25%+", 28]],
  };
  const BASE = document.querySelector('link[rel=stylesheet][href*="site.css"]').getAttribute("href").split("/assets/")[0];
  const val = (n) => { const c = f.querySelector(`[name="${n}"]:checked`); return c ? c.value : (f.elements[n] ? f.elements[n].value : ""); };
  const num = (n) => parseFloat(f.elements[n].value);
  const metric = () => val("units") === "metric";

  /* ---------- inputs in the old generator's units (lbs, inches) ---------- */
  function inputs() {
    const lbs = metric() ? num("kg") * KG : num("weight");
    const inches = metric() ? num("cm") / CM : 12 * (num("feet") || 0) + (num("inches") || 0);
    let goalW = num("goalWeight");
    if (goalW && metric()) goalW *= KG;
    return { lbs, inches, age: num("age"), gender: val("gender"), act: val("activityLevel"), goal: val("goal"), bf: num("bodyFat"), goalW };
  }

  function calc(e) {
    const t = e.lbs, a = e.inches, n = e.age, mult = MULT[e.act] || 1.55;
    const female = e.gender === "1";
    const bmr = female ? 655 + 4.35 * t + 4.7 * a - 4.7 * n : 66 + 6.23 * t + 12.7 * a - 6.8 * n;
    const tdee = bmr * mult;
    const adj = e.goal === "0" ? -(0.01 * t * 3500) / 7 : e.goal === "2" ? (0.005 * t * 3500) / 7 : 0;
    const cal = tdee + adj;
    const fat = (female ? 0.3 : 0.25) * t;
    const bf = e.bf;
    const pMult = female ? (bf <= 20 ? 1 : bf <= 24 ? 0.9 : bf < 30 ? 0.8 : 0.6) : (bf < 12 ? 1 : bf <= 14 ? 0.9 : bf < 30 ? 0.8 : 0.6);
    const protein = pMult * t;
    const carbs = Math.max(0, (cal - 9 * fat - 4 * protein) / 4);
    let weeks = null, goalW = 0;
    if (e.goalW && e.goal === "0" && e.goalW < t) { goalW = e.goalW; weeks = (t - e.goalW) / (0.01 * t); }
    if (e.goalW && e.goal === "2" && e.goalW > t) { goalW = e.goalW; weeks = (e.goalW - t) / (0.005 * t); }
    return { bmr, tdee, adj, calories: cal, protein, fats: fat, carbohydrates: carbs, pMult, weeks, goalW, lbs: t };
  }
  const ready = (e) => e.lbs > 50 && e.inches > 36 && e.age > 10;

  /* ---------- units ---------- */
  function showUnits() {
    const m = metric();
    f.querySelectorAll(".u-us").forEach((el) => (el.hidden = m));
    f.querySelectorAll(".u-metric").forEach((el) => (el.hidden = !m));
    f.elements.weight.required = !m; f.elements.feet.required = !m;
    f.elements.kg.required = m; f.elements.cm.required = m;
    f.querySelectorAll(".u-lbl").forEach((el) => (el.textContent = m ? "kg" : "lbs"));
  }
  function convertUnits() {
    const m = metric(), E = f.elements;
    if (m) {
      if (E.weight.value) E.kg.value = (num("weight") / KG).toFixed(1);
      if (E.feet.value) E.cm.value = R((12 * num("feet") + (num("inches") || 0)) * CM);
      if (E.goalWeight.value) E.goalWeight.value = (num("goalWeight") / KG).toFixed(1);
    } else {
      if (E.kg.value) E.weight.value = R(num("kg") * KG);
      if (E.cm.value) { const i = R(num("cm") / CM); E.feet.value = F(i / 12); E.inches.value = i % 12; }
      if (E.goalWeight.value) E.goalWeight.value = R(num("goalWeight") * KG);
    }
    showUnits();
  }

  /* ---------- goal weight ---------- */
  function syncGoal(fill) {
    const g = val("goal");
    $("dg-goalwrap").hidden = g === "1";
    f.querySelectorAll(".hint[data-goal]").forEach((h) => (h.hidden = h.dataset.goal !== g));
    const w = metric() ? num("kg") : num("weight");
    if (fill && w) {
      const gw = g === "2" ? w * 1.05 : g === "0" ? w * 0.9 : 0;
      f.elements.goalWeight.value = gw ? (metric() ? gw.toFixed(1) : R(gw)) : "";
    }
  }

  /* ---------- body-fat picker ---------- */
  function drawBF() {
    const g = val("gender"), cur = num("bodyFat");
    $("dg-bfpick").innerHTML = BF[g].map(([lbl, v], i) =>
      `<button type="button" role="radio" aria-checked="${cur === v}" data-v="${v}" class="${cur === v ? "on" : ""}">
        <img src="${BASE}/assets/bf/${g === "1" ? "female" : "male"}-${i}.webp" alt="${lbl} body fat" width="110" height="${g === "1" ? 190 : 210}" loading="lazy"><span>${lbl}</span></button>`).join("");
  }
  $("dg-bfpick").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    f.elements.bodyFat.value = b.dataset.v; $("dg-bfr").value = b.dataset.v;
    drawBF(); live();
  });
  $("dg-bfr").addEventListener("input", (e) => { f.elements.bodyFat.value = e.target.value; drawBF(); live(); });

  /* ---------- steps ---------- */
  let step = 1;
  const steps = [...f.querySelectorAll(".step")];
  function go(n) {
    step = n;
    steps.forEach((s) => s.classList.toggle("on", +s.dataset.step === n));
    f.querySelectorAll(".calc__steps li").forEach((li, i) => { li.classList.toggle("on", i + 1 === n); li.classList.toggle("done", i + 1 < n); });
    if (n === 3) drawBF();
    const first = steps[n - 1].querySelector("input:not([type=radio]):not([tabindex='-1'])");
    if (innerWidth < 900) f.scrollIntoView({ behavior: "smooth", block: "start" });
    else if (first) first.focus({ preventScroll: true });
    if (window.gtag) gtag("event", "calc_step", { step: n });
  }
  function stepValid(n) {
    for (const el of steps[n - 1].querySelectorAll("input")) {
      if (el.closest("[hidden]") || el.type === "radio") continue;
      if (!el.checkValidity()) { el.reportValidity(); return false; }
    }
    return true;
  }
  f.addEventListener("click", (e) => {
    if (e.target.closest("[data-next]") && stepValid(step)) go(step + 1);
    if (e.target.closest("[data-prev]")) go(step - 1);
  });
  f.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && step < 4 && e.target.tagName === "INPUT") { e.preventDefault(); if (stepValid(step)) go(step + 1); }
  });

  /* ---------- live estimate ---------- */
  const fmt = (x) => R(x).toLocaleString("en-US");
  function live() {
    const e = inputs();
    if (!ready(e)) return;
    const d = calc(e);
    $("lv-cal").textContent = fmt(d.calories);
    $("lv-bmr").textContent = fmt(d.bmr);
    $("lv-tdee").textContent = fmt(d.tdee);
    $("lv-adj").textContent = d.adj ? (d.adj > 0 ? "+" : "−") + fmt(Math.abs(d.adj)) : "0";
  }
  f.addEventListener("input", (e) => {
    if (e.target.name === "bodyFat") $("dg-bfr").value = e.target.value;
    if (e.target.name === "weight" || e.target.name === "kg") syncGoal(true);
    live();
  });
  f.addEventListener("change", (e) => {
    const n = e.target.name;
    if (n === "units") convertUnits();
    if (n === "goal") syncGoal(true);
    if (n === "gender" && step === 3) drawBF();
    live();
  });

  /* ---------- results ---------- */
  let diet = null, who = "";
  const CLR = { p: "#299a40", c: "#e0533d", f: "#e8a812" };
  function render() {
    const m = +document.querySelector("[name=meals]:checked").value;
    const kp = diet.protein * 4, kc = diet.carbohydrates * 4, kf = diet.fats * 9, kt = kp + kc + kf || 1;
    const pct = (k) => R((k / kt) * 100) + "%";
    const unit = metric() ? "kg" : "lbs", w = (lb) => (metric() ? (lb / KG).toFixed(1) : R(lb));
    $("r-title").textContent = who ? `${who.split(" ")[0]}'s Plan` : "Your Plan";
    const goalTxt = { 0: "lose fat", 1: "maintain your weight", 2: "build muscle" }[val("goal")];
    $("r-sum").textContent = `To ${goalTxt}, eat about ${fmt(diet.calories)} calories a day with ${F(diet.protein)} g of protein.`;
    $("r-protein").textContent = F(diet.protein) + "g"; $("r-protein-x").textContent = `${pct(kp)} · ${diet.pMult} g/lb`;
    $("r-carbs").textContent = F(diet.carbohydrates) + "g"; $("r-carbs-x").textContent = pct(kc);
    $("r-fats").textContent = F(diet.fats) + "g"; $("r-fats-x").textContent = pct(kf);
    $("r-cal").textContent = fmt(diet.calories);
    $("r-warn").hidden = diet.carbohydrates >= 100;
    // donut
    let off = 25, seg = "";
    for (const [k, v] of [["p", kp], ["c", kc], ["f", kf]]) {
      const len = (v / kt) * 100;
      seg += `<circle cx="21" cy="21" r="15.915" fill="none" stroke="${CLR[k]}" stroke-width="6" stroke-dasharray="${len} ${100 - len}" stroke-dashoffset="${off}"/>`;
      off -= len;
    }
    $("donut").innerHTML = seg; $("donut-n").textContent = fmt(diet.calories);
    $("donut-key").innerHTML = [["p", "Protein", kp], ["c", "Carbs", kc], ["f", "Fats", kf]]
      .map(([k, l, v]) => `<span><i style="background:${CLR[k]}"></i>${l} ${pct(v)}</span>`).join("");
    // meals
    let rows = "";
    for (let p = 1; p <= m; p++) {
      rows += `<tr><td>Meal ${p}: ${p === 1 ? "First meal of the day" : "3-5 hours later"}</td>
        <td><span class="chip chip--p">${F(diet.protein / m)} grams</span></td>
        <td><span class="chip chip--c">${F(diet.carbohydrates / m)} grams</span></td>
        <td><span class="chip chip--f">${F(diet.fats / m)} grams</span></td>
        <td><span class="chip chip--k">1-2 cups</span></td></tr>`;
    }
    $("dg-rows").innerHTML = rows;
    $("t-p").textContent = F(diet.protein) + " grams"; $("t-c").textContent = F(diet.carbohydrates) + " grams";
    $("t-f").textContent = F(diet.fats) + " grams"; $("t-k").textContent = fmt(diet.calories);
    // goal timeline
    const has = diet.goalW > 0 && diet.weeks > 0;
    $("dg-goalcards").hidden = !has;
    if (has) {
      const wk = Math.ceil(diet.weeks), d = new Date(Date.now() + diet.weeks * 7 * 864e5);
      $("r-goalw").textContent = `${w(diet.goalW)} ${unit}`;
      $("r-weeks").textContent = F(diet.weeks);
      $("r-date").textContent = d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
      chart(diet.lbs, diet.goalW, diet.weeks, wk, w, unit);
    }
  }
  function chart(from, to, weeks, wk, w, unit) {
    const W = 640, H = 220, P = { l: 52, r: 16, t: 16, b: 34 };
    const lo = Math.min(from, to), hi = Math.max(from, to), pad = (hi - lo) * 0.15 || 1;
    const x = (i) => P.l + (i / wk) * (W - P.l - P.r);
    const y = (v) => P.t + (1 - (v - (lo - pad)) / (hi - lo + 2 * pad)) * (H - P.t - P.b);
    const rate = (to - from) / weeks;
    const pts = [];
    for (let i = 0; i <= wk; i++) pts.push([x(i), y(i >= weeks ? to : from + rate * i)]);
    const line = pts.map((p) => p.map((n) => n.toFixed(1)).join(",")).join(" ");
    const every = Math.max(1, Math.ceil(wk / 8));
    let ticks = "";
    for (let i = 0; i <= wk; i += every) ticks += `<text x="${x(i)}" y="${H - 10}" text-anchor="middle">W${i}</text>`;
    $("r-chart").innerHTML = `
      <line x1="${P.l}" x2="${W - P.r}" y1="${y(from)}" y2="${y(from)}" class="ch-grid"/><text x="${P.l - 8}" y="${y(from) + 4}" text-anchor="end">${w(from)}</text>
      <line x1="${P.l}" x2="${W - P.r}" y1="${y(to)}" y2="${y(to)}" class="ch-grid ch-goal"/><text x="${P.l - 8}" y="${y(to) + 4}" text-anchor="end">${w(to)}</text>
      <polygon points="${P.l},${H - P.b} ${line} ${x(wk)},${H - P.b}" class="ch-area"/>
      <polyline points="${line}" class="ch-line"/>
      ${pts.map(([a, b], i) => (i % every === 0 || i === wk ? `<circle cx="${a}" cy="${b}" r="3.5" class="ch-dot"/>` : "")).join("")}
      ${ticks}<text x="${W - P.r}" y="${P.t + 4}" text-anchor="end" class="ch-u">${unit}</text>`;
  }
  document.getElementById("dg-mealsel").addEventListener("change", () => diet && render());

  /* ---------- save / share ---------- */
  const FIELDS = ["units", "gender", "age", "weight", "feet", "inches", "kg", "cm", "activityLevel", "goal", "goalWeight", "bodyFat"];
  const snapshot = () => Object.fromEntries(FIELDS.map((k) => [k, val(k)]));
  function restore(o) {
    for (const k of FIELDS) {
      if (o[k] == null || o[k] === "") continue;
      const els = f.querySelectorAll(`[name="${k}"]`);
      if (els[0] && els[0].type === "radio") els.forEach((r) => (r.checked = r.value === String(o[k])));
      else if (els[0]) els[0].value = o[k];
    }
    if (o.bodyFat) $("dg-bfr").value = o.bodyFat;
    showUnits(); syncGoal(false); live();
  }
  $("r-share").addEventListener("click", async (e) => {
    const url = location.origin + location.pathname + "#p=" + btoa(JSON.stringify(snapshot()));
    try { await navigator.clipboard.writeText(url); e.target.textContent = "Link copied ✓"; }
    catch { prompt("Copy this link:", url); }
    setTimeout(() => (e.target.textContent = "Copy link"), 2200);
  });
  $("r-edit").addEventListener("click", () => { go(1); $("dietForm").scrollIntoView({ behavior: "smooth" }); });

  function show(scroll) {
    diet = calc(inputs());
    render();
    const res = $("dg-results");
    res.hidden = false;
    if (scroll) res.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  f.addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (step < 4) { if (stepValid(step)) go(step + 1); return; }
    for (let n = 1; n <= 4; n++) if (!stepValid(n)) { go(n); stepValid(n); return; }
    const e = inputs();
    const data = Object.fromEntries(new FormData(f));
    // the lead keeps the old generator's field names (lbs + feet/inches)
    Object.assign(data, { weight: R(e.lbs), feet: F(e.inches / 12), inches: R(e.inches % 12), goalWeight: e.goalW ? R(e.goalW) : "", page: location.href });
    delete data.kg; delete data.cm;
    fetch("https://jv-site-forms.julianhierro.workers.dev/diet-generator", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    }).catch(() => {});
    if (window.gtag) gtag("event", "generate_lead", { form: "diet-generator" });
    who = data.name || "";
    try { localStorage.setItem(STORE, JSON.stringify({ in: snapshot(), who, t: Date.now() })); } catch {}
    f.querySelector(".form__msg").textContent = "";
    show(true);
  });

  /* ---------- start ---------- */
  showUnits(); syncGoal(false);
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(STORE) || "null"); } catch {}
  const shared = location.hash.startsWith("#p=") ? (() => { try { return JSON.parse(atob(location.hash.slice(3))); } catch { return null; } })() : null;
  if (shared) { restore(shared); go(4); }            // a shared link fills the form; the plan still needs a name + email
  else if (saved) { restore(saved.in); who = saved.who || ""; show(false); }  // returning visitor sees their plan
})();
