// Writes the page about rain warnings and disasters in both languages, from the table that scripts/rain_warnings.py made.
// The lines of time and the choice of a level need no JavaScript.
import fs from "node:fs";

export const paths = { pt: "/br/weather-warnings/before-or-after", en: "/weather-warnings/before-or-after" };
export const title = {
  pt: "O aviso de chuva veio antes do desastre?",
  en: "Did the rain warning come before the disaster?",
};
const lead = {
  pt: "O INMET já tinha enviado um aviso de chuva antes de cada um dos 21 deslizamentos e enxurradas com mortes com horário estimado, mas isso também ocorre em cerca de metade dos dias comuns. Um vermelho, o nível mais alto, veio antes de 13 deles.",
  en: "Brazil’s weather institute had sent a rain warning before each of the 21 deadly landslides and flash floods with estimated timing, but it also does so on about half of ordinary days. A red one, the highest level, came before 13 of them.",
};

const [names, ...lines] = fs
  .readFileSync("docs/rain-warnings.csv", "utf8")
  .trim()
  .split("\n")
  .map((line) => [...line.matchAll(/(?:^|,)(?:"([^"]*)"|([^,]*))/g)].map(([, quoted, plain]) => quoted ?? plain));
const hour = (text) => Date.parse(text.replace(" ", "T") + "Z") / 3600000;
const table = lines.map((cells) => {
  const r = Object.fromEntries(names.map((name, i) => [name, cells[i]]));
  r.warnings = r.warnings.split("; ").map((text) => {
    const [number, color, , by] = text.split(" "),
      [sent, start, end] = text.match(/\d{4}-\d\d-\d\d \d\d:\d\d/g);
    return { number, color, by: by === "by", sent, start, end };
  });
  return r;
});

const levels = ["any", "orange_or_red", "red"],
  colors = ["yellow", "orange", "red"];
const main = "landslide or flash flood",
  known = table.filter((r) => r.group === main && r.start),
  // Each spell of rain once, by its disaster with most deaths.
  spells = known.filter((r) => !known.some((o) => o.event === r.event && +o.deaths > +r.deaths));
const before = (rows, level) => rows.filter((r) => r[level] === "before").length;
const usual = (level) => known.reduce((sum, r) => sum + +r[level + "_ordinary"], 0) / known.length;
const wide = (part) => +(100 * part).toFixed(1) + "%";
// 95% Wilson interval of a share.
function between(hits, n) {
  const z = 1.959964,
    p = hits / n,
    middle = p + z ** 2 / (2 * n),
    half = z * Math.sqrt((p * (1 - p)) / n + z ** 2 / (4 * n * n));
  return [middle - half, middle + half].map((v) => Math.round((100 * v) / (1 + z ** 2 / n)));
}

// The line of time, in hours from the earliest hour of the disaster.
const from = -48,
  to = 36;
const share = (h) => +((h / (to - from)) * 100).toFixed(2) + "%";
function bar(kind, a, b) {
  const start = Math.max(a, from),
    end = Math.min(b, to);
  return end > start ? `<i class="${kind}" style="left:${share(start - from)};width:${share(end - start)}"></i>` : "";
}

function body(en) {
  const t = (pt, us) => (en ? us : pt),
    a = (url, text) => `<a href="${url}">${text}</a>`,
    number = (n) => (en ? n : n.replace(".", ",")),
    percent = (part) => number((100 * part).toFixed(+part && part < 0.1 ? 1 : 0)) + "%";
  const months = t("jan fev mar abr mai jun jul ago set out nov dez", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(" ");
  const day = (text, year = true) => `${+text.slice(8, 10)}\u00a0${months[text.slice(5, 7) - 1]}${year ? " " + text.slice(0, 4) : ""}`,
    stamp = (text, by) => `${day(text, false)}, ${by ? t("até ", "by ") : ""}${text.slice(11)}`;
  const level = {
    any: t("Qualquer nível", "Any level"),
    orange_or_red: t("Laranja ou vermelho", "Orange or red"),
    red: t("Vermelho", "Red"),
  };
  const color = {
    yellow: t("Amarelo", "Yellow"),
    orange: t("Laranja", "Orange"),
    red: t("Vermelho", "Red"),
  };
  const notes = {
    R05: t("A hora encontrada é a da entrada da água na cidade, não a das mortes.", "The hour that was found is when the water entered the town, not when people died."),
    R08: t(
      `O registro oficial é de 6 de setembro, mas o governador já havia ${a("https://sul21.com.br/noticias/geral/2023/09/chuvas-deixam-21-mortos-no-rs-15-vitimas-sao-da-cidade-de-mucum/", "confirmado mortes na cidade no dia 5")}.`,
      `The official record is dated 6 September, but the governor had already ${a("https://sul21.com.br/noticias/geral/2023/09/chuvas-deixam-21-mortos-no-rs-15-vitimas-sao-da-cidade-de-mucum/", "confirmed deaths in the town on the 5th")}.`,
    ),
    R09: t("O serviço geológico data o deslizamento em 2 de maio. O prefeito e notícias de 30 de abril datam os deslizamentos em 29 e 30 de abril. Se foi na madrugada do dia 30, um aviso vermelho também veio antes.", "The geological survey dates the landslide to 2 May. The mayor and news of 30 April date the landslides to 29 and 30 April. If it was in the early hours of the 30th, a red warning also came before."),
    R11: t("As horas encontradas são as dos chamados, que chegam depois dos deslizamentos.", "The hours that were found are those of the notices, which come after the landslides."),
    R12: t("O registro oficial não liga a queda da rocha à chuva.", "The official record does not link the fall of the rock to rain."),
    R19: t("O registro oficial é de 29 de abril, mas as notícias datam o deslizamento em 2 de maio, sem a hora.", "The official record is dated 29 April, but the news dates the landslide to 2 May, without its hour."),
    R22: t("O aviso laranja das 09:48 foi trocado por um amarelo até 09:59.", "The orange warning of 09:48 was replaced by a yellow one by 09:59."),
    R33: t("O deslizamento com hora conhecida matou 2 pessoas. As outras 3 mortes foram em uma casa perto do limite com Itaara, em hora desconhecida.", "The landslide with a known hour killed 2 people. The other 3 deaths were in one house near the border with Itaara, at an unknown hour."),
  };
  function answer(r, name) {
    if (!r.start) return t("Hora desconhecida", "Hour not known");
    if (r[name] !== "before")
      return { after: t("Enviado depois", "Sent after"), during: t("Enviado durante", "Sent during"), none: t("Nenhum em vigor", "None in force") }[r[name]];
    const [least, most] = r[name + "_hours_before"].split(" to ");
    return t(`${number(least)} a ${number(most)} h antes`, `${least} to ${most} h before`);
  }
  function row(r) {
    const zero = hour(r.start || r.record_date + " 00:00"),
      since = (text) => hour(text) - zero,
      shown = r.warnings.filter((w) => since(w.sent) > from && since(w.sent) < to);
    const track =
      r.warnings.map((w) => (w.start ? bar(w.color, since(w.start), since(w.end)) : "")).join("") +
      (r.start ? bar("range", 0, since(r.end)) : bar("day", 0, 24)) +
      shown.map((w) => `<b class="${w.color}" style="left:${share(since(w.sent) - from)}"></b>`).join("");
    const range = !r.start
      ? ""
      : r.start.slice(0, 10) === r.end.slice(0, 10)
        ? t(`Entre ${r.start.slice(11)} e ${r.end.slice(11)} de ${day(r.start)}.`, `Between ${r.start.slice(11)} and ${r.end.slice(11)} on ${day(r.start)}.`)
        : t(`Entre ${r.start.slice(11)} de ${day(r.start)} e ${r.end.slice(11)} de ${day(r.end)}.`, `Between ${r.start.slice(11)} on ${day(r.start)} and ${r.end.slice(11)} on ${day(r.end)}.`);
    const how = {
      "both readers": t("Dois leitores acharam essa hora.", "Two readers found this hour."),
      "one reader, source accepted": t("Só um leitor achou a hora, e a fonte foi conferida.", "Only one reader found the hour, and its source was checked."),
      "one reader, source refused": t("Um leitor achou uma hora, mas a fonte não foi aceita.", "One reader found an hour, but its source was not accepted."),
      "no hour": t("Nenhum leitor achou a hora.", "No reader found the hour."),
    }[r.hour_from];
    const urls = r.sources.split(" ").filter(Boolean),
      hosts = urls.map((url) => new URL(url).hostname.replace(/^www\./, "") + (url.endsWith(".csv") ? " (CSV, 86\u00a0MB)" : ""));
    const moved =
      r.start && ![r.start, r.end].some((text) => text.startsWith(r.record_date))
        ? t(`O registro oficial é de ${day(r.record_date, false)}.`, `The official record is dated ${day(r.record_date, false)}.`)
        : "";
    const said = [range, how, moved, notes[r.row]].filter(Boolean).join(" ");
    const days = r.start
      ? `<p>${t(
          `Em ${r.ordinary_days} dias comuns na cidade, às mesmas horas, já havia aviso em ${percent(r.any_ordinary)}, laranja ou vermelho em ${percent(r.orange_or_red_ordinary)} e vermelho em ${percent(r.red_ordinary)}.`,
          `On ${r.ordinary_days} ordinary days in the town, at the same hours, there was already a warning on ${percent(r.any_ordinary)}, orange or red on ${percent(r.orange_or_red_ordinary)} and red on ${percent(r.red_ordinary)}.`,
        )}</p>`
      : "";
    return `<details id="${r.row.toLowerCase()}"><summary><span class="place"><b>${r.town}, ${r.state}</b> <span>${day(r.start || r.record_date)} · ${r.deaths} ${t("mortes", "deaths")}</span></span>
<span class="track" aria-hidden="true">${track}</span>
<span class="answer">${levels.map((name) => `<span class="${name}">${answer(r, name)}</span>`).join("")}</span></summary>
<div class="more"><div><p>${said}</p>${urls.length ? `<p>${t("Fontes da hora:", "Sources of the hour:")} ${urls.map((url, i) => a(url.replaceAll("&", "&amp;"), hosts[i])).join(", ")}.</p>` : ""}${days}</div>
<table><thead><tr><th scope="col">${t("Aviso", "Warning")}</th><th scope="col">${t("Nível", "Level")}</th><th scope="col">${t("Enviado", "Sent")}</th><th scope="col">${t("Em vigor", "In force")}</th></tr></thead><tbody>
${r.warnings
  .map((w) => `<tr><td>${a("https://avisos.inmet.gov.br/" + w.number, w.number)}</td><td class="level"><i class="${w.color}" aria-hidden="true"></i>${color[w.color]}</td><td>${stamp(w.sent, w.by)}</td><td>${w.start ? `<span>${stamp(w.start)}</span> <span>${t("a", "to")} ${stamp(w.end)}</span>` : t("Nunca", "Never")}</td></tr>`)
  .join("\n")}
</tbody></table></div></details>`;
  }
  const axis = (middle, day) =>
    `<div class="axis" aria-hidden="true"><div>${[-48, -24, 24]
      .filter((h) => !day || h < 0)
      .map((h) => `<span style="left:${share(h - from)}">${Math.abs(h)} h ${h < 0 ? t("antes", "before") : t("depois", "after")}</span>`)
      .join("")}<b style="left:${share((day ? 12 : 0) - from)}">${middle}</b></div></div>`;
  const group = (name, rows, head) => `<section class="group"><h2>${name}</h2>${head}
${rows.map(row).join("\n")}</section>`;
  const disaster = t("Desastre", "Disaster"),
    recorded = t("Dia do registro", "Day in the record"),
    of = t("de", "of");
  const other = (name) => table.filter((r) => r.group === name);
  const counted = (rows, name) => {
    const [low, high] = between(before(rows, name), rows.length);
    return `<td>${before(rows, name)} ${of} ${rows.length} <small>${low} ${t("a", "to")} ${high}%</small></td>`;
  };
  const repository = "https://github.com/Tokens4Humanity/geowatch/blob/main/";
  return `<header><a href="${t("/br", "/")}" id="brand"><span class="globe" aria-hidden="true"></span>Geowatch</a><nav><a href="/br/weather-warnings">${t("Avisos agora", "Warnings now")}</a><a href="${paths[t("en", "pt")]}" hreflang="${t("en", "pt-BR")}" lang="${t("en", "pt-BR")}">${t("English", "Português")}</a></nav></header>
<main>
<h1>${title[t("pt", "en")]}</h1><p>${lead[t("pt", "en")]}</p>
<p>${t(
    "Estes são os 34 desastres de chuva com mais mortes no Brasil entre agosto de 2021 e dezembro de 2025. Dois modelos de IA estimaram os intervalos de horário para o evento mais letal de cada cidade. Esses horários ainda não passaram por revisão humana. O arquivo mostra quando o INMET enviou um aviso, não quem o recebeu nem o que outros órgãos enviaram.",
    "These are the 34 deadliest rain disasters in Brazil from August 2021 to December 2025. Two AI models estimated the time windows for the event that killed most people in the town. No one has independently verified those times yet. The archive shows when the institute sent a warning, not who received it or what other agencies sent.",
  )}</p>
<fieldset><legend>${t("Aviso enviado antes do desastre", "Warning sent before the disaster")}</legend>
${levels
  .map(
    (name, i) => `<input type="radio" name="level" id="${name}"${i ? "" : " checked"}><label for="${name}"><span class="name">${colors.slice(i).map((c) => `<i class="${c}"></i>`).join("")}${level[name]}</span>
<b>${before(known, name)} ${of} ${known.length}</b><i class="share" style="width:${wide(before(known, name) / known.length)}"></i>
<span>${percent(usual(name))} ${t("dos dias comuns", "of ordinary days")}</span><i class="share usual" style="width:${wide(usual(name))}"></i></label>`,
  )
  .join("\n")}</fieldset>
<p class="key" aria-hidden="true"><span><b class="dot"></b>${t("Aviso enviado", "Warning sent")}</span><span><i class="yellow"></i><i class="orange"></i><i class="red"></i>${t("Em vigor", "In force")}</span><span><i class="range"></i>${t("Horas possíveis do desastre", "Possible hours of the disaster")}</span></p>
${group(t("Deslizamentos e enxurradas", "Landslides and flash floods"), known, axis(disaster))}
${group(t("Queda de rocha", "Rock fall"), other("rock fall"), axis(disaster))}
${group(t("Deslizamentos e enxurradas sem hora conhecida", "Landslides and flash floods without a known hour"), other(main).filter((r) => !r.start), axis(recorded, true))}
${group(t("Cheias de rios", "River floods"), other("river flood"), axis(recorded, true))}
${group(t("Cheias sazonais, que duram semanas", "Seasonal floods, which last for weeks"), other("seasonal flood"), axis(recorded, true))}
<div class="text"><section><h2>${t("O que os números dizem", "What the numbers say")}</h2>
<p>${t(
    `Um aviso de chuva é comum. Nas mesmas cidades, horas e época do ano, em outros anos e longe de desastres, a mesma regra encontra um aviso já enviado em ${percent(usual("any"))} dos dias. Um vermelho aparece em ${percent(usual("red"))}.`,
    `A rain warning is common. In the same towns, hours and time of year, in other years and away from disasters, the same rule finds a warning already sent on ${percent(usual("any"))} of days. It finds a red one on ${percent(usual("red"))}.`,
  )}</p>
<table id="counts"><thead><tr><th scope="col">${t("Enviado antes", "Sent before")}</th>${[t("Desastres", "Disasters"), t("Episódios de chuva", "Spells of rain")].map((name) => `<th scope="col">${name} <small>${t("Intervalo de 95%", "95% interval")}</small></th>`).join("")}<th scope="col">${t("Dias comuns", "Ordinary days")}</th></tr></thead><tbody>
${levels.map((name) => `<tr><th scope="row">${level[name]}</th>${counted(known, name)}${counted(spells, name)}<td>${percent(usual(name))}</td></tr>`).join("\n")}
</tbody></table>
<p>${t(
    `Os ${known.length} desastres vêm de ${spells.length} episódios de chuva, e cada episódio conta uma vez, pelo desastre com mais mortes. Desastres maiores são mais fáceis de documentar, então os que ficaram sem hora podem ser diferentes. Nenhuma das ${other("river flood").length} cheias de rios tem hora.`,
    `The ${known.length} disasters come from ${spells.length} spells of rain, and each spell counts once, by its disaster with most deaths. Larger disasters are easier to document, so the ones without an hour may differ. None of the ${other("river flood").length} river floods has one.`,
  )}</p>
<p>${t(
    "A comparação é só da ordem entre dois horários. Ela não diz quem recebeu o aviso, o que as pessoas ouviram nem se algo teria mudado. Alertas do CEMADEN, dos estados e das cidades não estão aqui.",
    "This compares only the order of two times. It does not say who received a warning, what people were told or whether anything would have changed. Alerts from CEMADEN, the states and the cities are not here.",
  )}</p></section>
<section><h2>${t("Como a hora foi encontrada", "How the hour was found")}</h2>
<p>${t(
    "Dois leitores, ambos modelos de IA, procuraram a hora cada um por si, sem ver os avisos, em documentos oficiais, bombeiros e Defesa Civil, artigos científicos e notícias de até 3 dias depois. O intervalo cobre as duas leituras. “À tarde” vale das 12:00 às 18:00. Mais de 12 horas não conta como hora conhecida. Outras mortes na mesma cidade podem ser de outras horas ou dias. Nenhuma pessoa conferiu essas horas ainda.",
    "Two readers, both AI models, looked for the hour, each alone and without seeing the warnings, in official documents, statements of fire brigades and Civil Defense, papers and news of up to 3 days after. The range covers both readings. “In the afternoon” means 12:00 to 18:00. More than 12 hours does not count as a known hour. Other deaths in the same town can be from other hours or days. No person has checked these hours yet.",
  )}</p>
<p>${t(
    `A regra foi escrita antes de abrir os avisos. Dois pontos foram decididos depois. Um aviso trocado por outro agora termina na troca: sem isso, laranja ou vermelho seria 16 de ${known.length}. E as horas de cada linha contam do primeiro aviso ainda em vigor, não de um anterior já cancelado. ${a(repository + "docs/RAIN_WARNINGS.md", "O estudo")} explica o método e os limites, e a ${a(repository + "docs/rain-warnings.csv", "tabela")} traz cada linha.`,
    `The rule was written before the warnings were opened. Two points were decided after. A warning replaced by another now ends at that moment: without this, orange or red would be 16 of ${known.length}. And the hours in each row count from the first warning still in force, not from an earlier one already canceled. ${a(repository + "docs/RAIN_WARNINGS.md", "The study")} explains the method and its limits, and ${a(repository + "docs/rain-warnings.csv", "the table")} has every row.`,
  )}</p>
<p>${t(
    `Avisos do ${a("https://avisos.inmet.gov.br/", "INMET")}, no ${a("https://github.com/Eduardo-Ferraz/geowatch/tree/abafdfd4600187539cc733176918dae0d465052d/rain-warnings", "arquivo de Eduardo-Ferraz")}. Desastres e mortes do ${a("https://atlasdigital.mdr.gov.br/", "Atlas Digital de Desastres no Brasil")}. Horários de Brasília.`,
    `Warnings by ${a("https://avisos.inmet.gov.br/", "INMET")}, the National Institute of Meteorology, from the ${a("https://github.com/Eduardo-Ferraz/geowatch/tree/abafdfd4600187539cc733176918dae0d465052d/rain-warnings", "archive by Eduardo-Ferraz")}. Disasters and deaths from the ${a("https://atlasdigital.mdr.gov.br/", "Digital Atlas of Disasters in Brazil")}. Times are in Brasília time.`,
  )}</p></section></div>
</main>`;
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
    <link rel="stylesheet" href="/rain-warnings.css" />
  </head>
  <body>
${body(lang === "en")}
  </body>
</html>
`;

export const rainWarningPages = [
  { path: paths.pt, lang: "pt-BR", title: title.pt + " | Brasil", description: lead.pt, layout: layout("pt"), crumbs: [["/br", "Brasil"], ["/br/weather-warnings", "Avisos meteorológicos"]] },
  { path: paths.en, lang: "en", title: title.en + " | Brazil", description: lead.en, layout: layout("en"), crumbs: [["/br/weather-warnings", "Weather warnings in Brazil"]] },
];
