import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { searchAssets } from "./search/pages.mjs";
import { floodBody } from "./search/mucum.mjs";
import { facts } from "./search/mucum-facts.mjs";

const levels = JSON.parse(fs.readFileSync("scripts/search/mucum-levels.json", "utf8"));
const site = searchAssets(fs.readFileSync("src/index.html", "utf8"));
const paths = { pt: "/br/river-levels/mucum-2024", en: "/river-levels/mucum-2024" };
const html = { pt: site[paths.pt][1], en: site[paths.en][1] };
const text = (s) =>
  s
    .replace(/<[^>]+>/g, " ")
    .replaceAll("&amp;", "&")
    .replace(/\s+/g, " ")
    .trim();
const table = (page, id) =>
  [...page.split(`<table id="${id}"`)[1].split("</table>")[0].split("<tbody>")[1].matchAll(/<tr[^>]*>([^]*?)<\/tr>/g)].map(
    ([, row]) => [...row.matchAll(/<t[hd][^>]*>([^]*?)<\/t[hd]>/g)].map(([, cell]) => text(cell)),
  );
// Levels copied by hand from ANA's reply: the last reading at or before each hour.
const published = [
  ["2024-04-29T20:19", 438],
  ["2024-04-30T07:54", 815],
  ["2024-04-30T10:12", 993],
  ["2024-04-30T11:49", 1051],
  ["2024-04-30T13:53", 1142],
  ["2024-04-30T15:08", 1236],
  ["2024-04-30T16:42", 1374],
  ["2024-04-30T18:33", 1477],
  ["2024-04-30T21:52", 1496],
  ["2024-04-30T23:27", 1494],
  ["2024-05-01T03:52", 1389],
  ["2024-05-01T07:39", 1433],
  ["2024-05-01T09:27", 1487],
  ["2024-05-01T11:18", 1609],
  ["2024-05-01T16:28", 2256],
  ["2024-05-01T20:32", 2375],
  ["2024-05-02T00:28", 2343],
  ["2024-05-02T01:12", 2331],
  ["2024-05-02T03:48", 2401],
];

test("every notice stands beside the last reading before its hour, in both languages", () => {
  const day = {
    en: { "04-29": "Apr 29", "04-30": "Apr 30", "05-01": "May 1", "05-02": "May 2" },
    pt: { "04-29": "29 abr", "04-30": "30 abr", "05-01": "1 mai", "05-02": "2 mai" },
  };
  for (const lang of ["en", "pt"])
    assert.deepEqual(
      table(html[lang], "notices").map(([time, level]) => [time, level]),
      published.map(([at, cm]) => [
        day[lang][at.slice(5, 10)] + ", " + at.slice(11),
        (cm / 100).toFixed(2).replace(".", lang === "en" ? "." : ",") + " m",
      ]),
    );
});

test("notices link to the bodies that published them and both languages use the same sources", () => {
  const links = (lang) => [...html[lang].split('<table id="notices"')[1].split("</table>")[0].matchAll(/href="([^"]+)"/g)].map(([, url]) => url);
  // One link for each notice, one for the extension of the warning of 30 April, 10:12 and one for the alert that followed on 2 May.
  assert.equal(links("en").length, published.length + 2);
  assert.equal(table(html.en, "notices")[2][2], "Weather institute New red rain warning, until 18:00. Later extended to 18:00 on May 1");
  assert.deepEqual(links("en"), links("pt"));
  for (const url of links("en"))
    assert.match(url, /^https:\/\/(avisos\.inmet\.gov\.br|rigeo\.sgb\.gov\.br|www\.estado\.rs\.gov\.br|www\.defesacivil\.rs\.gov\.br)\//);
});

test("a river bulletin shows its own reading, its forecast and the hour its file was saved", () => {
  const rows = table(html.en, "notices");
  const find = (time) => rows.find(([at]) => at === time)[2];
  assert.equal(find("Apr 30, 07:54"), "Geological Survey River bulletin. 6.75 m at 06:00, 7.01 m likely by 10:00");
  assert.equal(find("May 1, 11:18"), "Geological Survey River bulletin. 15.22 m at 10:00, 19.52 m likely by 14:00");
  assert.equal(find("May 1, 16:28"), "Geological Survey River bulletin. About 22.45 m at 14:00, 30.27 m likely by 18:00");
  assert.equal(find("May 2, 03:48"), "Geological Survey River bulletin. 23.77 m at 02:00, rising again");
  assert.equal(rows.filter(([, , what]) => what.includes("River bulletin.")).length, 11);
});

test("bulletin readings and the sensor series tell the same clock", () => {
  const at = (when) => levels.cm[(Date.parse(when + "Z") - Date.parse(levels.start + "Z")) / 900000];
  const apart = facts.notices
    .filter((n) => n.read)
    .map(({ read: [when, cm] }) => [when, cm - at(when)])
    .filter(([, gap]) => gap);
  // SGB marks the first as an estimate. The second repeats its reading of 22:00.
  assert.deepEqual(apart, [["2024-05-01T14:00", 170], ["2024-05-02T02:00", 31]]);
});

test("the hourly table starts and ends at the readings around the climb", () => {
  const en = table(html.en, "hours"),
    pt = table(html.pt, "hours");
  assert.equal(en.length, 84);
  assert.deepEqual(en[0], ["Apr 28, 20:00", "2.36 m", ""]);
  assert.deepEqual(en.at(-1), ["May 2, 07:00", "25.50 m", "+0.23 m"]);
  assert.deepEqual(en.find(([t]) => t === "May 1, 13:00"), ["May 1, 13:00", "18.95 m", "+1.92 m"]);
  assert.deepEqual(en.find(([t]) => t === "May 1, 04:00"), ["May 1, 04:00", "13.81 m", "-0.25 m"]);
  assert.deepEqual(pt.find(([t]) => t === "1 mai, 13:00"), ["1 mai, 13:00", "18,95 m", "+1,92 m"]);
});

test("a missing reading is never drawn, copied or used for a change", () => {
  const cm = [...levels.cm];
  const hour = 262; // May 1, 13:00
  assert.equal(cm[hour], 1895);
  cm[hour] = null;
  const whole = floodBody(true, levels),
    holed = floodBody(true, { ...levels, cm });
  const hours = table(holed, "hours");
  assert.deepEqual(hours.find(([t]) => t === "May 1, 13:00"), ["May 1, 13:00", "no reading", ""]);
  assert.deepEqual(hours.find(([t]) => t === "May 1, 14:00"), ["May 1, 14:00", "20.75 m", ""]);
  const lines = (page) => page.match(/class="hour"/g).length;
  assert.equal(lines(whole), 84);
  assert.equal(lines(holed), 83);
  const areas = (page) => page.match(/class="area/g).length;
  assert.equal(areas(holed), areas(whole) + 1, "the curve breaks at the gap");
  // A notice published while the sensor was silent.
  cm[hour - 7] = null; // 11:15
  assert.deepEqual(table(floodBody(true, { ...levels, cm }), "notices").find(([t]) => t === "May 1, 11:18")[1], "no reading");
});

test("a dot sits where the surveyed bank has the height of the water", () => {
  // 14.77 m lies between the points at 318.4 m (14.12 m) and 323.5 m (15.19 m), so at 321.5 m.
  // The scene shows 275 to 363.3 m across and 27.40 to 1.15 m down.
  const [, x, y] = html.en.match(/data-at="2024-04-30T18:33"[^>]*style="left:([\d.]+)%;top:([\d.]+)%/);
  assert.ok(Math.abs(x - ((321.5 - 275) / 88.3) * 100) < 0.05, x);
  assert.ok(Math.abs(y - ((2740 - 1477) / 2625) * 100) < 0.05, y);
});

test("no dot in the picture covers another, from phones to wide screens", () => {
  const scene = html.en.split('id="scene"')[1].split('id="curve"')[0];
  const marks = [...scene.matchAll(/<i class="mark([^"]*)"[^>]*data-at="([^"]+)" style="left:([\d.]+)%;top:([\d.]+)%(?:;--k:(\d+))?"/g)];
  assert.equal(marks.length, published.length);
  // The picture on pages of 320, 390, 768, 1024 and 1280 px. A dot is 11 px wide and steps aside by 11 px.
  for (const [width, height] of [[288, 342], [358, 319], [718, 427], [974, 434], [1230, 366]]) {
    const at = marks.map(([, kind, when, x, y, k = 0]) => [when, (x / 100) * width - 11 * k - (kind.includes("over") ? 9 : 0), (y / 100) * height]);
    for (const [i, [a, x, y]] of at.entries())
      for (const [b, u, v] of at.slice(i + 1)) assert.ok(Math.hypot(x - u, y - v) > 6, `${a} and ${b} at ${width} px`);
  }
});

test("each page names both peaks, what is missing and what an hour means", () => {
  const say = {
    en: ["25.57 m", "26.00 m", "Phone alerts, city notices and the state's weather bulletins are not in this record", "not when people received it", "185 people", "23 were still missing in the count of August 19, 2025", "July 22, 2022"],
    pt: ["25,57 m", "26,00 m", "Alertas por celular, avisos da prefeitura e boletins do tempo do Estado não estão neste registro", "não a de quando as pessoas receberam", "185 pessoas", "23 seguiam desaparecidas na contagem de 19 de agosto de 2025", "22 de julho de 2022"],
  };
  for (const lang of ["en", "pt"]) {
    const page = text(html[lang]);
    for (const words of say[lang]) assert.ok(page.includes(words), lang + ": " + words);
    assert.ok(html[lang].match(/<h1>([^<]+)</)[1].includes("2024"), "a past flood carries its year");
    assert.doesNotMatch(html[lang], /\u2014|undefined|NaN/);
  }
});

test("both pages are listed, point at each other and carry the map's river page", () => {
  const map = site["/sitemap.xml"][1];
  for (const lang of ["en", "pt"]) {
    assert.ok(map.includes(`<loc>https://geowatch.cc${paths[lang]}</loc>`));
    for (const [code, path] of [["pt-BR", paths.pt], ["en", paths.en]])
      assert.ok(html[lang].includes(`rel="alternate" hreflang="${code}" href="https://geowatch.cc${path}"`));
    assert.ok(html[lang].includes('<a href="/br/river-levels"'));
    assert.doesNotMatch(html[lang], /leaflet|geowatch-v\d/);
  }
  assert.ok(site["/br/river-levels"][1].includes(`<a href="${paths.pt}"`));
});

test("the Muçum gauge panel links to the flood in the language of the map", () => {
  const app = fs.readFileSync("src/app.js", "utf8"),
    from = app.indexOf("function pastFlood(");
  const pastFlood = (us, en) =>
    new Function("us", "t", app.slice(from, app.indexOf("function detail(", from)) + "return pastFlood")(us, (pt, english) => (en ? english : pt));
  // Both basins list the gauge, each with its own query.
  for (const q of ["bacia=taquari&pm=3&s=5&sr=6", "bacia=guaiba&pm=46&s=53&sr=54"]) {
    assert.match(pastFlood(false, false)({ k: "river", name: "Muçum", q }), /href="\/br\/river-levels\/mucum-2024"/);
    assert.match(pastFlood(false, true)({ k: "river", name: "Muçum", q }), /href="\/river-levels\/mucum-2024"/);
  }
  assert.equal(pastFlood(false, false)({ k: "river", name: "Encantado" }), "");
});
