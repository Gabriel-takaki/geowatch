// Writes the page about the May 2024 flood in both languages, with the picture, the list and the table.
// Everything is drawn here, so the picture, the list and the table work without JavaScript.
import fs from "node:fs";
import { facts } from "./mucum-facts.mjs";
import { after, against, before, full, meters, moment, stamp } from "../../src/mucum-2024.js";

const readings = JSON.parse(fs.readFileSync("scripts/search/mucum-levels.json", "utf8"));
export const paths = { pt: "/br/river-levels/mucum-2024", en: "/river-levels/mucum-2024" };
export const title = {
  pt: "A enchente de 2024 em Muçum, hora a hora",
  en: "The 2024 flood at Muçum, hour by hour",
};
const lead = {
  pt: "Por 16 horas o Rio Taquari ficou entre 13,7 e 15 m em Muçum, no sul do Brasil. Depois, em 1º de maio de 2024, subiu 1,92 m em uma hora.",
  en: "For 16 hours the Taquari river held between 13.7 and 15 m at Muçum, in southern Brazil. Then, on May 1, 2024, it rose 1.92 m in one hour.",
};

// The picture is measured in cm: from 275 to 363.3 m along the survey and from 27.40 to 1.15 m on the staff.
const left = 27500, width = 8830, top = 2740, height = 2625;
const px = (m) => Math.round(m * 100 - left),
  py = (cm) => top - cm;
const pct = (n, whole) => +((n / whole) * 100).toFixed(2) + "%";
const X = (m) => pct(px(m), width),
  Y = (cm) => pct(py(cm), height);
const crest = facts.bank.at(-1)[1];
// The smallest and the largest picture of each layout in mucum-2024.css, in px.
const sizes = [[288, 342], [327, 389], [328, 293], [567, 506], [550, 327], [849, 505], [850, 379], [1179, 526], [1180, 351], [1240, 369]];
// Where the bank has a height. The survey ends at 21.69 m, so higher water has no place on it.
function shore(cm) {
  const i = facts.bank.findIndex(([, v]) => v >= cm);
  if (i < 1) return facts.bank.at(i)[0];
  const [a, u] = facts.bank[i - 1], [b, v] = facts.bank[i];
  return a + ((b - a) * (cm - u)) / (v - u);
}
const ground = (m) => {
  const i = facts.bank.findIndex(([x]) => x >= m);
  if (i < 1) return facts.bank.at(i)[1];
  const [a, u] = facts.bank[i - 1], [b, v] = facts.bank[i];
  return u + ((v - u) * (m - a)) / (b - a);
};
// Move labels apart as little as possible, each inside its own limits.
function spread(items, gap) {
  const at = items.map(({ cm, low, high }) => Math.min(high, Math.max(low, cm)));
  for (let n = 0; n < 400; n++)
    for (let i = 1; i < at.length; i++) {
      const push = (gap - at[i] + at[i - 1]) / 2;
      if (push <= 0.01) continue;
      at[i - 1] = Math.max(items[i - 1].low, at[i - 1] - push);
      at[i] = Math.min(items[i].high, at[i] + push);
    }
  return at;
}

const pause = (series, [from, to]) => {
  const cm = series.cm.slice(before(series, from), before(series, to) + 1).filter((v) => v != null);
  return [Math.min(...cm), Math.max(...cm)];
};

function notice(n, en) {
  const pick = ([pt, us]) => (en ? us : pt);
  if (n.text) return { by: pick(n.by), text: pick(n.text), label: pick(n.label) };
  const clock = (at) => at.slice(11),
    read = meters(n.read[1], en) + (en ? " at " : " às ") + clock(n.read[0]),
    next = n.next && (en ? `${meters(n.next[1], en)} likely by ${clock(n.next[0])}` : `provavelmente ${meters(n.next[1], en)} até as ${clock(n.next[0])}`);
  return {
    by: pick(n.by),
    text:
      (en ? "River bulletin. " : "Boletim do rio. ") + (n.about ? (en ? "About " : "Cerca de ") : "") + read + ", " +
      (next || (en ? "rising again" : "voltando a subir")),
    label: n.label === true ? next : n.label && pick(n.label),
  };
}

function scene(en, series, notices) {
  const last = series.cm.length - 1,
    hours = series.cm.map((cm, i) => [i, cm]).filter(([i, cm]) => cm != null && moment(series, i) % 3600000 === 0),
    midnights = hours.filter(([i]) => moment(series, i) % 86400000 === 0).map(([i]) => i),
    days = [0, ...midnights];
  // The highest water so far, so each day keeps the band it added.
  let seen = 0;
  const highest = series.cm.map((cm) => (seen = Math.max(seen, cm ?? 0)));
  const bands = days.map((i, n) => ({ i, low: n ? highest[i] : top - height, high: highest[days[n + 1] ?? last] }));
  const bank = facts.bank.map(([m, cm]) => px(m) + "," + py(cm)).join(" ");
  const line = (cm, x1, x2, kind) => `<path class="${kind}" d="M${x1} ${py(cm)}H${x2}"/>`;
  const svg = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="${
    en
      ? "Right bank of the Taquari at the Muçum gauge, with one line of water for every hour. The water climbs from 2.34 m to 25.57 m in 84 hours, past the flood stage of 18 m and past the top of the surveyed bank at 21.69 m. The notices and the hourly levels are listed below."
      : "Margem direita do Taquari na régua de Muçum, com uma linha de água para cada hora. A água sobe de 2,34 m a 25,57 m em 84 horas, acima da cota de inundação de 18 m e do topo da margem levantada, a 21,69 m. Os avisos e os níveis por hora estão listados abaixo."
  }"><defs><clipPath id="air"><path d="M0 0V${height}L${bank.replaceAll(" ", "L")}V0Z"/></clipPath><clipPath id="wet"><rect id="depth" y="${py(series.cm[last])}" width="${width}" height="${height * 2}"/></clipPath></defs>
${facts.stages.map((s, n) => line(s.cm, 0, px(shore(s.cm)), "ahead s" + n)).join("")}
<g clip-path="url(#air)"><g clip-path="url(#wet)">${bands
    .map((b, n) => `<rect class="d${n}" y="${py(b.high)}" width="${width}" height="${b.high - b.low + 2}"/>`)
    .join("")}
${hours.map(([i, cm]) => `<path class="hour" data-i="${i}" d="M0 ${py(cm)}H${width}"/>`).join("")}</g>
<path id="surface" d="M0 0H${width}" transform="translate(0 ${py(series.cm[last])})"/></g>
<path class="ground" d="M${bank.replaceAll(" ", "L")}V${height}H${bank.split(",")[0]}Z"/>
${facts.stages.map((s, n) => line(s.cm, px(shore(s.cm)), width, "s" + n)).join("")}
<polyline class="bank" points="${bank}"/>
<path class="staff" data-i="${before(series, facts.staff.at)}" d="M0 ${py(facts.staff.cm)}H${width}"/></svg>`;

  const words = [];
  const label = (kind, style, html, i) =>
    words.push(`<span data-label class="${kind}"${i == null ? "" : ` data-i="${i}"`} style="${style}">${html}</span>`);
  const day = (i) => stamp(moment(series, i), en).split(",")[0];
  bands.forEach((b, n) => label("day d" + n, `top:${Y((b.low + b.high) / 2)}`, day(b.i), days[n + 1] ? b.i + 40 : b.i + 14));
  const key = ([from, to], [low, high], words) => {
    if (low == null || high == null) return;
    const h = (before(series, to) - before(series, from)) * (series.minutes / 60);
    label("key", `top:${Y(high)};height:${pct(high - low, height)}`, `<b>${h} ${h === 1 ? (en ? "hour" : "hora") : en ? "hours" : "horas"}<span class="wide">${words(low, high)}</span></b>`, before(series, to));
  };
  key(facts.jump, facts.jump.map((at) => series.cm[before(series, at)]), (low, high) => ", +" + meters(high - low, en));
  key(facts.pause, pause(series, facts.pause), (low, high) => `, ${meters(low, en)} ${en ? "to" : "a"} ${meters(high, en)}`);
  facts.stages.forEach((s) => {
    const i = series.cm.findIndex((cm) => cm != null && cm >= s.cm);
    const when = `<span class="wide" data-i="${i}">${stamp(moment(series, i), en)}</span>`;
    label("stage", `bottom:${pct(s.cm - (top - height), height)}`, `${when} <b><span class="long">${s.name[+en]}</span><span class="short">${s.short[+en]}</span> ${s.cm / 100} m</b>`);
  });
  label("town wide", `top:${Y(2010)}`, en ? "Town of Muçum →" : "Cidade de Muçum →");
  label("peak", `bottom:${pct(facts.staff.cm - (top - height), height)}`, `${meters(facts.staff.cm, en)} ${en ? "read on the staff" : "lidos na régua"}<span class="wide">, ${stamp(facts.staff.at, en)}</span>`, before(series, facts.staff.at));
  label("peak sensor", `bottom:${pct(facts.staff.cm - (top - height), height)}`, `${meters(series.cm[last], en)} ${en ? "on the sensor" : "no sensor"}<span class="wide">, ${stamp(moment(series, last), en)}</span>`, last);
  label("scale", `width:${pct(1000, width)}`, `<span class="x1">${en ? "10 m, true scale" : "10 m, escala real"}</span>`);
  for (const n of ["1.5", "2", "3", "4"]) label("scale stretch x" + n[0], "", `${en ? "Heights" : "Alturas"} × ${en ? n : n.replace(".", ",")}`);

  // Labels start 4 m to the right of their dot, between the stage lines and under the bank.
  const drawn = notices.filter((n) => n.cm != null),
    named = drawn.filter((n) => n.label),
    dry = named.filter((n) => n.cm < crest).sort((a, b) => a.cm - b.cm),
    wet = named.filter((n) => n.cm >= crest).sort((a, b) => a.cm - b.cm);
  const lines = [top - height, ...facts.stages.map((s) => s.cm), crest];
  const place = (list, limits, gap) => spread(list.map((n) => ({ cm: n.cm, ...limits(n) })), gap).forEach((cm, i) => (list[i].row = cm));
  place(dry, (n) => ({
    low: Math.max(...lines.filter((v) => v <= n.cm)) + 78,
    high: Math.min(Math.min(...lines.filter((v) => v > n.cm)) - 75, ground(shore(n.cm) + 4) - 75),
  }), 132);
  place(wet, () => ({ low: crest + 72, high: (series.cm[last] ?? crest) - 62 }), 126);
  // A mark keeps its height and steps aside, 11 px at a time, until no other lies on its center: on the bank into the water,
  // above it from the edge inwards. How close two marks are depends on the width of the page.
  const apart = (a, b) =>
    sizes.every(([w, h]) => Math.hypot(((px(a.m) - px(b.m)) / width) * w - 11 * (a.k - b.k), ((a.cm - b.cm) / height) * h) >= 7.5);
  const taken = [];
  const step = (n) => {
    const mark = { m: shore(n.cm), cm: n.cm, k: n.read && n.cm < crest ? 1 : 0 };
    while (!taken.every((o) => apart(mark, o))) mark.k++;
    taken.push(mark);
    return mark.k;
  };
  const leader = (n, k, over) => {
    const [a, b] = [Y(n.cm), Y(n.row)].map(parseFloat),
      box = `top:${Math.min(a, b)}%;height:${+Math.abs(a - b).toFixed(2)}%;`;
    const d = over ? (b < a ? "M0 0L1 1" : "M0 1L1 0") : b < a ? "M0 1L1 0" : "M0 0L1 1";
    return `<svg class="lead${over ? " over" : ""}" data-i="${n.i}" style="${box}${over ? "" : `left:${X(shore(n.cm))};`}--k:${k}" viewBox="0 0 1 1" preserveAspectRatio="none"><path d="${d}"/></svg>`;
  };
  const leads = [], marks = [];
  for (const n of [...drawn].sort((a, b) => !!a.read - !!b.read || b.cm - a.cm)) {
    const over = n.cm >= crest,
      k = step(n);
    marks.push(`<i class="mark${n.read ? " ring" : ""}${over ? " over" : ""}" data-i="${n.i}" data-at="${n.at}" style="left:${over ? "100%" : X(shore(n.cm))};top:${Y(n.cm)}${k ? `;--k:${k}` : ""}"></i>`);
    if (!n.label) continue;
    leads.push(leader(n, k, over));
    label("notice" + (over ? " over" : ""), `${over ? "" : `left:${X(shore(n.cm) + 4)};`}top:${Y(n.row)}`, `<b>${stamp(n.at, en)}<span class="wide"> ${n.by}</span></b><span class="wide"> ${n.label}</span>`, n.i);
  }

  // The same readings on a time axis. A missing one breaks the area.
  const area = days.flatMap((from, n) => {
    const runs = [[]];
    for (let i = from; i <= (days[n + 1] ?? last); i++)
      if (series.cm[i] == null) runs.push([]);
      else runs.at(-1).push(i + " " + (full - series.cm[i]));
    return runs.filter((r) => r.length > 1).map((r) => `<path class="area d${n}" d="M${r[0].split(" ")[0]} ${full}L${r.join("L")}V${full}Z"/>`);
  });
  const dots = drawn.map((n) => `<i class="mark${n.read ? " ring" : ""}" style="left:${pct(n.i, last)};top:${pct(full - n.cm, full)}"></i>`);
  const end = series.cm[last];
  return `<div id="scene" data-range="${top} ${height}">${svg}<div aria-hidden="true">${leads.join("")}${marks.join("")}${words.join("")}</div></div>
<div id="curve"><svg viewBox="0 0 ${last} ${full}" preserveAspectRatio="none" aria-hidden="true">${area.join("")}</svg><div aria-hidden="true">${dots.join("")}<i id="ahead" style="left:100%"></i><i id="knob" style="left:100%;top:${pct(full - end, full)}"></i>${midnights
    .map((i) => `<span style="left:${pct(i, last)}">${day(i)}</span>`)
    .join("")}</div><input id="time" type="range" min="0" max="${last}" value="${last}" step="1" aria-label="${en ? "Time" : "Hora"}" /></div>`;
}

export function floodBody(en, series = readings) {
  const t = (pt, us) => (en ? us : pt),
    a = (url, words) => `<a href="${url}">${words}</a>`,
    last = series.cm.length - 1,
    peak = series.cm[last];
  const notices = facts.notices.map((n) => ({
    ...n,
    ...notice(n, en),
    cm: series.cm[before(series, n.at)],
    i: after(series, n.at),
  }));
  const said = (n) => `<b>${a(n.url, n.by)}</b> ${n.text}${n.more ? ". " + a(n.more.url, n.more.text[+en]) : ""}`;
  const row = (n) =>
    `<tr data-from="${n.i}"><th scope="row"><i class="mark${n.read ? " ring" : ""}" aria-hidden="true"></i><time datetime="${n.at}-03:00">${stamp(n.at, en)}</time></th><td>${meters(n.cm, en)}</td><td>${said(n)}</td></tr>`;
  const hourly = series.cm.flatMap((cm, i) => {
    if (moment(series, i) % 3600000) return [];
    const earlier = series.cm[i - 60 / series.minutes],
      gap = cm == null || earlier == null ? "" : (cm < earlier ? "-" : "+") + meters(Math.abs(cm - earlier), en);
    return [`<tr><th scope="row">${stamp(moment(series, i), en)}</th><td>${meters(cm, en)}</td><td>${gap}</td></tr>`];
  });
  const latest = notices.at(-1);
  const ana = "http://telemetriaws1.ana.gov.br/ServiceANA.asmx",
    report = "https://rigeo.sgb.gov.br/handle/doc/22943",
    press = "https://auonline.com.br/noticia/vale-do-taquari-defesa-civil-emite-alerta-de-inundacao-dos-rios-jacui-e-taquari/119340",
    sent = "https://apiprevmet3.inmet.gov.br/avisos/rss/47240",
    count = "https://www.defesacivil.rs.gov.br/defesa-civil-atualiza-lista-de-obitos-e-desaparecidos-decorrentes-da-inundacao-de-2024";
  return `<header><a href="${t("/br", "/")}" id="brand"><span class="globe" aria-hidden="true"></span>Geowatch</a><nav><a href="/br/river-levels">${t("Rios agora", "Rivers now")}</a><a href="${paths[t("en", "pt")]}" hreflang="${t("en", "pt-BR")}" lang="${t("en", "pt-BR")}" data-lang="${t("en", "pt")}">${t("English", "Português")}</a></nav></header>
<main>
<div class="top"><div><h1>${title[t("pt", "en")]}</h1><p>${lead[t("pt", "en")]}</p>
<p>${t(
    `As enchentes daquele mês mataram 185 pessoas no Rio Grande do Sul, e 23 seguiam desaparecidas na ${a(count, "contagem de 19 de agosto de 2025")}.`,
    `The floods of that month killed 185 people in the state of Rio Grande do Sul, and 23 were still missing in the ${a(count, "count of August 19, 2025")}.`,
  )}</p></div>
<div class="now"><b id="level">${meters(peak, en)}</b><p><span id="when">${stamp(moment(series, last), en, "year")}</span><br><span id="stage">${against(peak, en)}</span></p><button id="play" type="button"><svg viewBox="0 0 18 18" aria-hidden="true"><path class="go" d="M5 2.5v13l10.5-6.5z"/><path class="wait" d="M4 3h3.5v12H4zM10.5 3H14v12h-3.5z"/></svg></button></div></div>
${scene(en, series, notices)}
<p id="latest"><b><i class="mark${latest.read ? " ring" : ""}" aria-hidden="true"></i><time>${stamp(latest.at, en)}</time></b> ${said(latest)}</p>
<section><h2>${t("O que páginas oficiais já tinham publicado", "What official pages had published")}</h2>
<p>${t(
    "Estes são os avisos vermelhos de chuva, os boletins do rio e as páginas do Estado encontradas que citam Muçum ou o Taquari. Alertas por celular, avisos da prefeitura e boletins do tempo do Estado não estão neste registro, então um intervalo aqui não quer dizer silêncio. A hora é a da publicação da página, ou a do arquivo no caso dos boletins do rio, e não a de quando as pessoas receberam.",
    "These are the red rain warnings, the river bulletins and the state pages found that name Muçum or the Taquari. Phone alerts, city notices and the state's weather bulletins are not in this record, so a gap here does not mean silence. The hour is when a page was published, or when the file was saved for river bulletins, not when people received it.",
  )}</p>
<table id="notices"><thead><tr><th scope="col">${t("Hora em Muçum", "Time in Muçum")}</th><th scope="col">${t("Rio", "River")}</th><th scope="col">${t("Publicado", "Published")}</th></tr></thead><tbody>
${notices.map(row).join("\n")}
</tbody></table>
<p>${t(
    `Em 30 de abril, ${a(press, "a imprensa noticiou")} um alerta do Estado naquela manhã para inundação do Taquari. A página desse alerta não foi encontrada. Na noite de 1º de maio, ${a("https://serranossa.com.br/defesa-civil-do-rs-pede-que-cidades-do-vale-do-taquari-sejam-evacuadas/", "foi noticiada")} uma orientação do Estado para que moradores de áreas de risco em Muçum saíssem. ${a("https://www.defesacivil.rs.gov.br/emergencia-atencao-moradores-do-vale-do-taquari", "A página do Estado com essas palavras")} é de 2 de maio, 15:54, por isso não está nesta lista.`,
    `On April 30 ${a(press, "the press reported")} that the state had sent a flood alert for the Taquari that morning. The page of that alert was not found. On the night of May 1 ${a("https://serranossa.com.br/defesa-civil-do-rs-pede-que-cidades-do-vale-do-taquari-sejam-evacuadas/", "the press also reported")} a state instruction for people in risk areas of Muçum to leave. ${a("https://www.defesacivil.rs.gov.br/emergencia-atencao-moradores-do-vale-do-taquari", "The state page with those words")} is dated May 2, 15:54, so it is not in this list.`,
  )}</p></section>
<section><h2>${t("As medições", "The readings")}</h2>
<p>${t(
    `O ${a(ana, "sensor da ANA")} mede o nível a cada 15 minutos e chegou a ${meters(peak, en)}. Na régua, lida por uma pessoa, a água estava a ${meters(facts.staff.cm, en)} às 07:00 de 2 de maio. É o máximo que o ${a("https://rigeo.sgb.gov.br/handle/doc/26209", "Serviço Geológico")} usa para esta enchente.`,
    `The ${a(ana, "ANA sensor")} reads the level every 15 minutes and reached ${meters(peak, en)}. On the staff, read by a person, the water stood at ${meters(facts.staff.cm, en)} at 07:00 on May 2. That is the maximum the ${a("https://rigeo.sgb.gov.br/handle/doc/26209", "Geological Survey")} uses for this flood.`,
  )}</p>
<p>${t(
    `A margem e as cotas vêm do ${a(report, "Serviço Geológico")}. A margem foi levantada em 22 de julho de 2022, antes das enchentes de 2023 e 2024, até 21,69 m. A figura mostra só a seção da régua, não até onde a água entrou na cidade.`,
    `The bank and the stages come from the ${a(report, "Geological Survey")}. The bank was surveyed on July 22, 2022, before the floods of 2023 and 2024, up to 21.69 m. The picture shows only the section at the gauge, not how far the water went into town.`,
  )}</p>
<p>${t(
    `A hora de um aviso do INMET é a do envio. Só o ${a(sent, "arquivo do aviso")} traz essa hora, em UTC, embora marcada como -03:00. Aqui ela está na hora local. A página do INMET mostra o início do aviso, de 1 a 3 minutos depois. As páginas do Estado foram lidas em 30 de dezembro de 2026, e a maioria foi editada depois da hora de publicação.`,
    `The hour of a warning by INMET, the weather institute, is when it was sent. Only the ${a(sent, "file of the warning")} has that hour, in UTC although marked -03:00. Here it is local. INMET's page shows when the warning starts, 1 to 3 minutes later. The state pages were read on December 30, 2026, and most were edited after their hour of publication.`,
  )}</p>
<details><summary>${t("Nível de hora em hora", "Level hour by hour")}</summary><table id="hours"><thead><tr><th scope="col">${t("Hora em Muçum", "Time in Muçum")}</th><th scope="col">${t("Nível", "Level")}</th><th scope="col">${t("Em 1 hora", "In 1 hour")}</th></tr></thead><tbody>
${hourly.join("\n")}
</tbody></table></details></section>
</main>
<script type="application/json" id="levels">${JSON.stringify(series)}</script>`;
}

const layout = (lang) => (head) => `<!doctype html>
<html lang="${lang === "pt" ? "pt-BR" : "en"}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <meta name="theme-color" content="#ffffff" />
    ${head}
    <link rel="alternate" hreflang="pt-BR" href="https://geowatch.cc${paths.pt}" />
    <link rel="alternate" hreflang="en" href="https://geowatch.cc${paths.en}" />
    <link rel="icon" href="/icon.svg" />
    <link rel="preload" href="/inter.woff2" as="font" type="font/woff2" crossorigin />
    <link rel="stylesheet" href="/mucum-2024.css" />
    <script type="module" src="/mucum-2024.js"></script>
  </head>
  <body>
${floodBody(lang === "en")}
  </body>
</html>
`;

export const floodPages = [
  { lang: "pt-BR", path: paths.pt, title: title.pt + " | Brasil", description: lead.pt, layout: layout("pt"), crumbs: [["/br", "Brasil"], ["/br/river-levels", "Nível dos rios"]] },
  { lang: "en", path: paths.en, title: title.en + " | Brazil", description: lead.en, layout: layout("en"), crumbs: [["/br/river-levels", "River levels in Brazil"]] },
];
