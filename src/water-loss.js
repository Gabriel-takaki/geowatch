(() => {
  const minute = 60000,
    file = "/water-loss-br.json",
    site =
      "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa";
  // Share of the water that stays in the city. One hue, light to dark.
  const steps = [
    [50, "#5b21b6"],
    [35, "#9a6be0"],
    [0, "#d6c3f7"],
  ];
  const color = (row) =>
    row.untreated ? "#94a3b8" : steps.find(([from]) => row.stays >= from)[1];
  const parse = (body) => {
    const good = (value) => Number.isFinite(value) && value >= 0;
    if (
      !Number.isInteger(body?.year) ||
      !body.regions?.length ||
      body.regions.some(({ place, rows }) => !rows?.length || !place?.[0] || !place[1])
    )
      throw Error("No cities in file");
    for (const row of body.regions.flatMap(({ rows }) => rows)) {
      const { enters, passes, lost, published, stays } = row;
      if (
        !row.name ||
        !row.utility ||
        ![enters, passes, lost, published, stays, row.liters, row.untreated].every(good) ||
        lost > enters - passes ||
        Math.abs((lost / enters) * 100 - published) > 0.2 ||
        Math.abs((lost / (enters - passes)) * 100 - stays) > 0.2 ||
        !row.rings?.length ||
        ![...row.rings.flat(), row.at].every((point) => point?.length === 2 && point.every(Number.isFinite))
      )
        throw Error("Unreadable city");
    }
    return {
      year: body.year,
      regions: body.regions.map(({ place, rows }) => ({
        place,
        rows: [...rows].sort((a, b) => !!a.untreated - !!b.untreated || b.stays - a.stays),
      })),
    };
  };
  // Even-odd rule on the outline, with points as latitude and longitude.
  const inside = ({ rings }, { lat, lng }) =>
    rings.some((ring) =>
      ring.reduce((odd, [y, x], i) => {
        const [v, u] = ring.at(i - 1);
        return y > lat !== v > lat && lng < ((u - x) * (lat - y)) / (v - y) + x ? !odd : odd;
      }, false),
    );
  // The region whose cities are closest to a point, on average.
  const nearest = (regions, { lat, lng }) => {
    const mean = (rows, i) => rows.reduce((sum, row) => sum + row.at[i], 0) / rows.length,
      far = ({ rows }) => Math.hypot(mean(rows, 0) - lat, mean(rows, 1) - lng);
    return regions.reduce((a, b) => (far(b) < far(a) ? b : a));
  };
  const wait = (n) => Math.min(2 ** (n - 1), 15) * minute;
  const percent = (value, t, digits = 1) =>
    value.toLocaleString(t("pt-BR", "en-US"), {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }) + "%";
  // Volumes come in 1,000 m³.
  const million = (value, t) =>
    (value / 1000).toLocaleString(t("pt-BR", "en-US"), {
      maximumSignificantDigits: value >= 100000 ? 3 : 2,
    });
  const describe = (row, t) =>
    [
      t("Perda sobre a água que entra: ", "Loss of the water that enters: ") +
        percent(row.published, t),
      t("Perda sobre a água que fica: ", "Loss of the water that stays: ") +
        percent(row.stays, t),
      row.passes
        ? t(
            `Entram ${million(row.enters, t)} milhões de m³ por ano e ${million(row.passes, t)} seguem para outra cidade.`,
            `${million(row.enters, t)} million m³ enter each year and ${million(row.passes, t)} go on to another city.`,
          )
        : t(
            `Entram ${million(row.enters, t)} milhões de m³ por ano e nada segue para outra cidade.`,
            `${million(row.enters, t)} million m³ enter each year and none goes on to another city.`,
          ),
      t(
        `${row.liters} litros perdidos por ligação por dia`,
        `${row.liters} liters lost per connection per day`,
      ),
      row.untreated &&
        t(
          `Fora do ranking: a ${row.utility} informa aqui ${million(row.untreated, t)} milhões de m³ a mais de água produzida do que tratada. Essa diferença pode estar contada como perda.`,
          `Not ranked: ${row.utility} reports ${million(row.untreated, t)} million m³ more water produced than treated here. That difference may be counted as lost.`,
        ),
    ].filter(Boolean);
  // A loss in a shared pipe can be counted in either city; the total does not change with it.
  const together = (rows, t) => {
    const sum = (list, value) => list.reduce((all, row) => all + value(row), 0),
      lost = (list) => sum(list, (row) => row.lost),
      stays = (list) => sum(list, (row) => row.enters - row.passes),
      share = (list, less = 0) => ((lost(list) - less) / (stays(list) - less)) * 100,
      doubtful = rows.filter((row) => row.untreated),
      clear = rows.filter((row) => !row.untreated),
      text = t(
        `As ${rows.length} cidades juntas perdem ${percent(share(rows), t)} da água que fica nelas: ${million(lost(rows), t)} de ${million(stays(rows), t)} milhões de m³ por ano. O total é o mesmo, seja qual for a cidade em que se conta a perda dos canos que as ligam.`,
        `Together, the ${rows.length} cities lose ${percent(share(rows), t)} of the water that stays in them: ${million(lost(rows), t)} of ${million(stays(rows), t)} million m³ a year. The total is the same whichever city the loss in the pipes between them is counted in.`,
      );
    if (!doubtful.length || !clear.length) return text;
    // Either the untreated water was not lost, or the city is left out.
    const ends = [share(rows, sum(doubtful, (row) => row.untreated)), share(clear)].sort((a, b) => a - b),
      names = doubtful.map((row) => row.name).join(", ");
    return (
      text +
      t(
        ` A dúvida sobre ${names} deixa o total entre ${percent(ends[0], t, 0)} e ${percent(ends[1], t, 0)}.`,
        ` The doubt about ${names} leaves the total between ${percent(ends[0], t, 0)} and ${percent(ends[1], t, 0)}.`,
      )
    );
  };
  const caution = (rows, t) => {
    const names = [...new Set(rows.map((row) => row.utility))].join(", ") || t("cada empresa", "each utility");
    return t(
      `Dado anual informado ao governo federal por ${names}, não uma leitura ao vivo. Perda soma vazamentos e água usada sem registro.`,
      `Yearly figures reported to the federal government by ${names}, not a live reading. Loss adds leaks and water used but not recorded.`,
    );
  };
  const label = ({ year, rows, failed }, t) =>
    year
      ? rows.length + t(" cidades · dados de ", " cities · data for ") + year
      : failed
        ? t("indisponível", "unavailable")
        : t("carregando…", "loading…");
  const table = (rows, { t, esc }, full) =>
    "<table><thead><tr><th scope=col>" +
    t("Cidade", "City") +
    "</th><th scope=col>" +
    t("Do que entra", "Of what enters") +
    "</th><th scope=col>" +
    t("Do que fica", "Of what stays") +
    "</th>" +
    (full
      ? "<th scope=col>" + t("Litros por ligação por dia", "Liters per connection per day") + "</th>"
      : "") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr" +
          (row.untreated ? ' class="apart"' : "") +
          ' data-city="' +
          esc(row.id) +
          '"><th scope=row><button type="button"><i style="background:' +
          color(row) +
          '"></i>' +
          esc(row.name) +
          (row.untreated ? "*" : "") +
          "</button></th><td>" +
          percent(row.published, t) +
          "</td><td>" +
          percent(row.stays, t) +
          "</td>" +
          (full ? "<td>" + row.liters + "</td>" : "") +
          "</tr>",
      )
      .join("") +
    "</tbody></table>" +
    "<small>" +
    [
      !full && t("No mapa: do que entra | do que fica", "On the map: of what enters | of what stays"),
      rows.some((row) => row.untreated) &&
        t("* Fora do ranking: dado em dúvida", "* Not ranked: figure in doubt"),
    ]
      .filter(Boolean)
      .join("\n") +
    "</small>";
  window.geowatchWaterLoss = (map, { t, esc, dialog, close, redraw }) => {
    const stop = new AbortController(),
      pane = map.getPane("waterloss") || map.createPane("waterloss"),
      canvas = L.canvas({ pane: "waterloss" }),
      group = L.layerGroup().addTo(map),
      node = document.createElement("div"),
      shapes = new Map();
    let data = { regions: [], year: 0 },
      region = { rows: [] },
      fails = 0,
      picked = null,
      drawn = "",
      timer;
    // Below smoke, clouds and weather warnings: a yearly figure never covers them.
    pane.style.zIndex = 240;
    node.id = "waterloss";
    node.innerHTML =
      '<label><strong></strong><select hidden></select></label><strong role="status"></strong><div></div><small aria-live="polite"></small><button type="button"></button><small></small><a href="' +
      site +
      '" target="_blank" rel="noopener"><u></u></a>';
    document.querySelector("#mapTools").before(node);
    const bounds = (rows) => L.latLngBounds(rows.flatMap((row) => row.rings.flat()));
    const outline = (row) => ({
      color: row === picked ? "#0b6cff" : "#ffffff",
      weight: row === picked ? 4 : 1.5,
      dashArray: row.untreated && row !== picked ? "5 4" : null,
      fillColor: color(row),
      fillOpacity: row.untreated ? 0.4 : 0.6,
    });
    const heading = node.querySelector("label strong");
    const picker = node.querySelector("select");
    const title = (area = region) =>
      t("Perda de água", "Water loss") + (area.place ? " " + t(...area.place) : "");
    picker.onchange = () => {
      const area = data.regions[picker.selectedIndex];
      if (!area || area === region) return;
      changeRegion(area);
      show(true);
    };
    function select(row) {
      picked = row;
      region = data.regions.find(({ rows }) => rows.includes(row));
      for (const [other, { shape }] of shapes) shape.setStyle(outline(other));
      shapes.get(row).shape.bringToFront();
      render();
    }
    function draw() {
      group.clearLayers();
      shapes.clear();
      for (const row of data.regions.flatMap(({ rows }) => rows)) {
        const shape = L.polygon(
          row.rings.map((ring) => [ring]),
          { pane: "waterloss", renderer: canvas, interactive: false, ...outline(row) },
        ).addTo(group);
        const mark = L.marker(row.at, {
          interactive: false,
          keyboard: false,
          icon: icon(row),
        }).addTo(group);
        shapes.set(row, { shape, mark });
      }
    }
    // The base map already names the cities from afar, and labels need room.
    const near = () => map.getZoom() >= 11;
    const icon = (row) =>
      L.divIcon({
        className: "water-share",
        iconSize: [0, 0],
        html:
          "<b>" +
          (near() ? "<em>" + esc(row.name) + "</em>" : "") +
          percent(row.published, t, 0) +
          " | " +
          percent(row.stays, t, 0) +
          (row.untreated ? "*" : "") +
          "</b>",
      });
    function write() {
      const key = [near(), t("pt", "en")].join();
      if (key === drawn) return;
      drawn = key;
      for (const [row, { mark }] of shapes) mark.setIcon(icon(row));
    }
    // Give live icons priority. Keep each shifted label inside its own municipality.
    function place(used, dots, spec) {
      const placed = [];
      for (const [row, { mark }] of shapes) {
        const label = mark.getElement()?.firstElementChild;
        if (!label) continue;
        const p = map.latLngToContainerPoint(row.at);
        const h = near() ? 18 : 10;
        let found = false;
        for (const [dx, dy] of [[0, 0], [0, 32], [0, -36], [-32, 32], [32, 32], [0, 48], [0, -54], [60, 0], [-60, 0]]) {
          const q = p.add([dx, dy]);
          const hits = (v, w, height) => Math.abs(q.x - v.x) < w && Math.abs(q.y - v.y) < height;
          if (used.some(v => hits(v, 38 + spec / 2, h + spec * 0.6)) ||
              dots.some(v => hits(v, 45, h + 13)) ||
              placed.some(v => hits(v, 72, h * 2)) ||
              ((dx || dy) && !inside(row, map.containerPointToLatLng(q)))) continue;
          label.style.translate = dx + "px " + dy + "px";
          placed.push(q);
          found = true;
          break;
        }
        label.hidden = !found;
      }
      return placed;
    }
    function pick({ latlng }) {
      const row = [...shapes.keys()].find((r) => inside(r, latlng));
      if (row) select(row);
    }
    // The panel follows the map to the closest region.
    function follow() {
      if (data.regions.length < 2) return;
      const next = nearest(data.regions, map.getCenter());
      changeRegion(next);
    }
    function changeRegion(next) {
      if (next === region) return;
      const left = picked;
      region = next;
      picked = null;
      shapes.get(left)?.shape.setStyle(outline(left));
      render();
    }
    function render() {
      if (!node.isConnected) return;
      const [, state, list, facts, more, note] = node.children,
        put = (line, text) => {
          if (line.textContent !== text) line.textContent = text;
        };
      put(heading, title());
      picker.hidden = data.regions.length < 2;
      if (!picker.hidden) {
        picker.setAttribute("aria-label", t("Escolher região", "Choose region"));
        const options = data.regions.map(area => "<option>" + esc(title(area)) + "</option>").join("");
        if (picker.html !== options) picker.innerHTML = picker.html = options;
        picker.selectedIndex = data.regions.indexOf(region);
      }
      put(state, label({ year: data.year, rows: region.rows, failed: fails > 0 }, t));
      const html = data.year ? table(region.rows, { t, esc }) : "";
      if (list.html !== html) list.innerHTML = list.html = html;
      put(facts, picked ? [picked.name, ...describe(picked, t)].join("\n") : "");
      node.classList.toggle("chosen", !!picked);
      more.hidden = !data.year;
      put(more, t("Comparar cidades", "Compare cities"));
      put(note, caution(region.rows, t));
      put(node.querySelector("u"), t("Fonte: SINISA", "Source: SINISA"));
      if (data.year) write();
    }
    function show(force = false) {
      const area = bounds(region.rows);
      const { x, y } = map.getSize();
      if (force || map.getZoom() < 9 || !map.getBounds().intersects(area))
        map.fitBounds(area, {
          // Keep the region clear of the legend when opening or switching.
          paddingTopLeft: x < 560 ? [20, Math.min(179, y * 0.4)] : [268, 20],
          paddingBottomRight: [20, 38],
          animate: false,
        });
    }
    async function load() {
      try {
        const response = await fetch(file, {
          signal: AbortSignal.any([stop.signal, AbortSignal.timeout(20000)]),
        });
        if (!response.ok) throw Error("HTTP " + response.status);
        data = parse(await response.json());
        region = nearest(data.regions, map.getCenter());
        draw();
        // After a retry the reader may be looking elsewhere.
        if (!fails) show();
        redraw?.();
        fails = 0;
      } catch {
        if (stop.signal.aborted) return;
        timer = setTimeout(load, wait(++fails));
      }
      if (!stop.signal.aborted) render();
    }
    const choose = ({ target }) => {
      const id = target.closest("tr")?.dataset.city,
        row = region.rows.find((r) => String(r.id) === id);
      if (row) select(row);
      return row;
    };
    function explain() {
      const { rows } = region,
        most = rows.reduce((a, b) =>
          b.stays - b.published > a.stays - a.published ? b : a,
        );
      dialog(
        title(),
        "<p>" +
          esc(
            t(
              "As duas porcentagens usam a mesma perda. A primeira, que é o índice federal IAG2013, divide por toda a água que entra no sistema da cidade, produzida ali ou comprada, mesmo a que segue para a vizinha. A segunda divide só pela água que fica.",
              "Both percentages use the same loss. The first, the federal indicator IAG2013, divides it by all the water that enters the city's supply, produced there or bought, even the part that goes on to a neighbor. The second divides it by the water that stays.",
            ),
          ) +
          "</p><p>" +
          esc(
            t(
              `Em ${most.name}, entram ${million(most.enters, t)} milhões de m³ por ano e ${million(most.passes, t)} seguem adiante. Por isso a perda vai de ${percent(most.published, t)} para ${percent(most.stays, t)}. O que se perde nos canos que levam água à vizinha não é informado à parte e pode pesar contra a cidade que repassa.`,
              `In ${most.name}, ${million(most.enters, t)} million m³ enter each year and ${million(most.passes, t)} go on. That is why its loss moves from ${percent(most.published, t)} to ${percent(most.stays, t)}. Losses in the pipes that carry water to a neighbor are not reported separately, and may count against the city that passes it on.`,
            ),
          ) +
          '</p><div id="waterLossList">' +
          table(rows, { t, esc }, true) +
          "</div><p>" +
          esc(together(rows, t)) +
          "</p><p>" +
          rows
            .filter((row) => row.untreated)
            .map((row) => esc(row.name + ". " + describe(row, t).at(-1)))
            .join("</p><p>") +
          "</p><p>" +
          esc(
            t(
              "Uma porcentagem também depende de quanto a cidade consome. Uma cidade que usa pouca água pode ter porcentagem alta perdendo poucos litros por ligação.",
              "A percentage also depends on how much water a city uses. One that uses little can show a high percentage while losing few liters per connection.",
            ),
          ) +
          "</p><p>" +
          esc(caution(rows, t)) +
          "</p>",
      );
      document.querySelector("#waterLossList").onclick = (event) => {
        const row = choose(event);
        if (!row) return;
        close();
        map.fitBounds(bounds([row]), { padding: [40, 40], maxZoom: 12, animate: false });
      };
    }
    node.children[2].onclick = choose;
    node.children[4].onclick = explain;
    map.on("zoomend", write);
    map.on("moveend", follow);
    map.on("click", pick);
    render();
    load();
    return {
      render,
      place,
      remove() {
        stop.abort();
        clearTimeout(timer);
        map.off("zoomend", write);
        map.off("moveend", follow);
        map.off("click", pick);
        group.remove();
        canvas.remove();
        node.remove();
      },
    };
  };
  Object.assign(window.geowatchWaterLoss, {
    caution,
    color,
    describe,
    inside,
    label,
    nearest,
    parse,
    percent,
    table,
    together,
    wait,
  });
})();
