// Moves the clock of the page about the 2024 flood. The page is complete as served.
// scripts/search/mucum.mjs writes the page with the same words and dates.
const months = [
  ["abr", "Apr", "abril", "April"],
  ["mai", "May", "maio", "May"],
];
const two = (n) => String(n).padStart(2, "0");
const utc = (at) => Date.parse(at + "Z");
export const stage = 1800;
// Top of the small curve, in cm.
export const full = 2700;

// The hour of the gauge, wherever the reader is. `at` is written without a zone.
export function stamp(at, en, style) {
  const date = new Date(typeof at === "string" ? utc(at) : at),
    [pt, us, long, name] = months[date.getUTCMonth() - 3],
    day = date.getUTCDate(),
    year = style ? date.getUTCFullYear() : 0,
    time = two(date.getUTCHours()) + ":" + two(date.getUTCMinutes());
  if (en) return (style === "long" ? name : us) + " " + day + (year ? ", " + year : "") + ", " + time;
  return (style === "long" ? `${day === 1 ? "1º" : day} de ${long} de ${year}` : day + " " + pt + (year ? " " + year : "")) + ", " + time;
}
export const moment = (series, i) => utc(series.start) + i * series.minutes * 60000;
// The last reading at or before an hour, and the first at or after it.
export const before = (series, at) => Math.floor((utc(at) - utc(series.start)) / (series.minutes * 60000));
export const after = (series, at) => Math.ceil((utc(at) - utc(series.start)) / (series.minutes * 60000));

export const meters = (cm, en) =>
  cm == null ? (en ? "no reading" : "sem leitura") : (cm / 100).toFixed(2).replace(".", en ? "." : ",") + " m";
export function against(cm, en) {
  if (cm == null) return "";
  const gap = cm - stage,
    side = en ? (gap < 0 ? " below" : " above") : gap < 0 ? " abaixo" : " acima";
  return meters(Math.abs(gap), en) + side + (en ? " flood stage" : " da cota de inundação");
}

function start() {
  const $ = (id) => document.getElementById(id),
    en = document.documentElement.lang === "en",
    series = JSON.parse($("levels").textContent),
    last = series.cm.length - 1,
    [top, height] = $("scene").dataset.range.split(" ").map(Number),
    timed = [...document.querySelectorAll("[data-i]")].map((node) => [+node.dataset.i, node]),
    rows = [...document.querySelectorAll("#notices [data-from]")],
    slider = $("time"),
    play = $("play");
  let now = last,
    running = 0;

  function show(i) {
    now = Math.max(0, Math.min(last, i));
    const cm = series.cm[now],
      at = moment(series, now);
    // With no reading the water keeps its last height and the words say so.
    if (cm != null) {
      const y = top - cm;
      $("depth").setAttribute("y", y);
      $("surface").setAttribute("transform", `translate(0 ${y})`);
      $("knob").style.top = 100 - (cm / full) * 100 + "%";
    }
    for (const [from, node] of timed) node.classList.toggle("later", from > now);
    $("knob").style.left = $("ahead").style.left = (now / last) * 100 + "%";
    $("level").textContent = meters(cm, en);
    $("when").textContent = stamp(at, en, "year");
    $("stage").textContent = against(cm, en);
    const row = rows.findLast((r) => r.dataset.from <= now),
      words = row ? `<b>${row.cells[0].innerHTML}</b> ${row.cells[2].innerHTML}` : "";
    if ($("latest").innerHTML !== words) $("latest").innerHTML = words;
    slider.value = now;
    slider.setAttribute("aria-valuetext", [stamp(at, en, "long"), meters(cm, en), against(cm, en)].filter(Boolean).join(", "));
  }
  function stop() {
    cancelAnimationFrame(running);
    clearTimeout(running);
    running = 0;
    face();
  }
  function face() {
    play.classList.toggle("on", !!running);
    play.setAttribute("aria-label", running ? (en ? "Pause" : "Pausar") : en ? "Play the hours" : "Passar as horas");
  }
  const go = (i) => (stop(), show(i));

  slider.oninput = () => go(+slider.value);
  slider.onkeydown = (e) => {
    const hours = { PageUp: 6, PageDown: -6 }[e.key];
    if (!hours) return;
    e.preventDefault();
    go(now + (hours * 60) / series.minutes);
  };
  play.onclick = () => {
    if (running) return stop();
    if (now === last) show(0);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const hop = () => {
        show(now + 360 / series.minutes);
        running = now < last ? setTimeout(hop, 1200) : 0;
        face();
      };
      running = setTimeout(hop, 1200);
    } else {
      // Every hour takes a quarter of a second, so the pace on screen is the pace of the river.
      const from = now;
      let began;
      const tick = (time) => {
        began ??= time;
        show(from + Math.floor((time - began) * (240 / series.minutes / 1000)));
        if (now < last) running = requestAnimationFrame(tick);
        else stop();
      };
      running = requestAnimationFrame(tick);
    }
    face();
  };

  // A height in the picture leads to the first time the water was there, a dot to its own hour.
  const scene = $("scene");
  function reach(e) {
    const mark = e.target.closest("[data-i].mark");
    if (mark && e.type === "click") return go(+mark.dataset.i);
    const box = scene.getBoundingClientRect(),
      cm = top - ((e.clientY - box.top) / box.height) * height,
      i = series.cm.findIndex((v) => v != null && v >= cm);
    go(i < 0 ? last : i);
  }
  let held = false;
  scene.onclick = (e) => {
    if (!held) reach(e);
    held = false;
  };
  scene.onpointerdown = () => (held = false);
  scene.onpointermove = (e) => {
    // Touch scrolls the page, so only a mouse or pen drags the water.
    if (!e.buttons || e.pointerType === "touch") return;
    if (!held) scene.setPointerCapture(e.pointerId);
    held = true;
    reach(e);
  };
  for (const link of document.querySelectorAll("a[data-lang]"))
    link.onclick = () => {
      try {
        localStorage.setItem("geowatch.lang", JSON.stringify(link.dataset.lang));
      } catch {}
    };
  document.body.classList.add("live");
  face();
  show(last);
}
if (typeof document !== "undefined") start();
