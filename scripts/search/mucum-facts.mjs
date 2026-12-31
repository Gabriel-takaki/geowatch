// What official pages said during the May 2024 flood, beside the readings in mucum-levels.json.
// Heights are cm on the staff of gauge 86510000. Times are local, UTC-3.
// Where these facts come from, how they were checked and what is missing: docs/SOURCES.md.

const saved = "https://rigeo.sgb.gov.br/handle/doc/25002";
const inmet = ["INMET", "Weather institute"],
  sgb = ["Serviço Geológico", "Geological Survey"],
  state = ["Governo do Estado", "State government"],
  defense = ["Defesa Civil estadual", "State Civil Defense"];

// SGB bulletin: the hour in its file name, the reading it prints and the level it calls likely 4 hours later.
const bulletin = (at, read, next, more) => ({ at, by: sgb, url: saved, read, next, ...more });

export const facts = {
  // SGB report on this gauge, 2022, figure 3. The same values stand in SGB's note of November 2026.
  stages: [
    { cm: 500, name: ["Cota de atenção", "Attention stage"], short: ["Atenção", "Attention"] },
    { cm: 900, name: ["Cota de alerta", "Alert stage"], short: ["Alerta", "Alert"] },
    { cm: 1800, name: ["Cota de inundação", "Flood stage"], short: ["Inundação", "Flood"] },
  ],
  // ANA observer series, and the maximum SGB gives for this flood.
  staff: { at: "2024-05-02T07:00", cm: 2600 },
  // Right bank at the staff, surveyed by SGB on 22 July 2022: distance in m, height in cm.
  // Read from the vector drawing on printed page 82 of the 2022 report, which allows reuse with credit.
  bank: [
    [278.2, 100], [283.2, 275], [284.2, 327], [286, 427], [287.9, 577], [288.9, 663], [289.9, 793],
    [291.9, 941], [293.9, 1045], [296.5, 1116], [301.4, 1139], [306.4, 1132], [309.5, 1189],
    [314.4, 1308], [318.4, 1412], [323.5, 1519], [326.9, 1627], [329.9, 1723], [333.4, 1857],
    [338.4, 1970], [340.4, 2024], [347.5, 2081], [358.8, 2099], [363.3, 2169],
  ],
  // The key to the spacing of the lines: the fastest whole hour, and the longest run of
  // whole hours above the alert stage in which no reading left a band of 1.35 m.
  jump: ["2024-05-01T12:00", "2024-05-01T13:00"],
  pause: ["2024-04-30T17:00", "2024-05-01T09:00"],
  // `label` is the short form that stands in the picture. `more` is a later page about the same notice.
  notices: [
    {
      at: "2024-04-29T20:19", by: inmet, url: "https://avisos.inmet.gov.br/47240",
      text: [
        "Aviso vermelho de chuva, o nível mais alto, para Muçum e outras cidades. Grande risco de transbordamento de rios",
        "Red rain warning, the highest level, for Muçum and other cities. Great risk of rivers overflowing",
      ],
      label: ["Aviso vermelho de chuva, com Muçum na lista", "Red rain warning, with Muçum on the list"],
    },
    bulletin("2024-04-30T07:54", ["2024-04-30T06:00", 675], ["2024-04-30T10:00", 701], {
      label: ["Primeiro de 28 boletins do rio", "First of 28 river bulletins"],
    }),
    {
      at: "2024-04-30T10:12", by: inmet, url: "https://avisos.inmet.gov.br/47245",
      text: ["Novo aviso vermelho de chuva, até as 18:00", "New red rain warning, until 18:00"],
      more: {
        url: "https://avisos.inmet.gov.br/47251",
        text: ["Depois estendido até as 18:00 de 1º de maio", "Later extended to 18:00 on May 1"],
      },
      label: ["Novo aviso vermelho de chuva", "New red rain warning"],
    },
    bulletin("2024-04-30T11:49", ["2024-04-30T10:00", 993], ["2024-04-30T14:00", 1332]),
    {
      at: "2024-04-30T13:53", by: state,
      url: "https://www.estado.rs.gov.br/governo-do-estado-aciona-gabinete-de-crise-diante-de-aumento-das-chuvas-e-risco-de-inundacoes",
      text: [
        "Gabinete de crise acionado. As regiões dos rios Caí e Taquari podem ser as mais atingidas",
        "Crisis cabinet called. The regions of the Caí and Taquari rivers may be hit hardest",
      ],
      label: ["Caí e Taquari podem ser os mais atingidos", "Caí and Taquari may be hit hardest"],
    },
    {
      at: "2024-04-30T15:08", by: defense,
      url: "https://www.estado.rs.gov.br/defesa-civil-estadual-alerta-que-as-pessoas-devem-ser-retiradas-de-locais-com-risco-de-inundacao",
      text: [
        "As pessoas devem ser retiradas de locais com risco de inundação. O Vale do Taquari é citado",
        "People should be moved out of places at risk of flooding. The Taquari valley is named",
      ],
      label: ["Retirar pessoas de locais com risco de inundação", "Move people out of places at risk of flooding"],
    },
    bulletin("2024-04-30T16:42", ["2024-04-30T14:00", 1156], ["2024-04-30T18:00", 1524]),
    {
      at: "2024-04-30T18:33", by: defense,
      url: "https://www.defesacivil.rs.gov.br/alerta-de-inundacao-do-rio-taquari-a-partir-de-encantado",
      text: [
        "Rio Taquari acima da cota de inundação a partir de Encantado, rio abaixo de Muçum, e segue em elevação",
        "Taquari above flood stage from Encantado, downstream of Muçum, and still rising",
      ],
      label: ["Taquari em inundação a partir de Encantado", "Taquari in flood from Encantado downstream"],
    },
    bulletin("2024-04-30T21:52", ["2024-04-30T19:00", 1484], ["2024-04-30T23:00", 1610]),
    bulletin("2024-04-30T23:27", ["2024-04-30T22:00", 1496], ["2024-05-01T02:00", 1338]),
    bulletin("2024-05-01T03:52", ["2024-05-01T02:00", 1433], ["2024-05-01T06:00", 1275]),
    bulletin("2024-05-01T07:39", ["2024-05-01T06:00", 1407], ["2024-05-01T10:00", 1506]),
    {
      at: "2024-05-01T09:27", by: inmet, url: "https://avisos.inmet.gov.br/47261",
      text: ["Novo aviso vermelho de chuva, até as 08:00 de 2 de maio", "New red rain warning, until 08:00 on May 2"],
      label: ["Novo aviso vermelho de chuva", "New red rain warning"],
    },
    bulletin("2024-05-01T11:18", ["2024-05-01T10:00", 1522], ["2024-05-01T14:00", 1952], { label: true }),
    // SGB marks this reading as an estimate. The sensor had 20.75 m.
    bulletin("2024-05-01T16:28", ["2024-05-01T14:00", 2245], ["2024-05-01T18:00", 3027], { about: true, label: true }),
    {
      at: "2024-05-01T20:32", by: state,
      url: "https://www.estado.rs.gov.br/governador-projeta-desastre-pior-do-que-em-2023-e-alerta-populacao",
      text: [
        "Moradores de áreas de risco devem deixar suas casas. Muçum está entre os municípios que deverão ser mais afetados",
        "People in risk areas must leave their homes. Muçum is among the cities expected to be hit hardest",
      ],
      label: ["Deixar casas em áreas de risco. Muçum na lista", "Leave homes in risk areas. Muçum on the list"],
    },
    bulletin("2024-05-02T00:28", ["2024-05-01T22:00", 2377], ["2024-05-02T02:00", 2246]),
    {
      at: "2024-05-02T01:12", by: defense,
      url: "https://www.defesacivil.rs.gov.br/alerta-para-inundacao-severa-do-rio-taquari",
      text: [
        "Rio Taquari em inundação severa, com extremo risco à vida. Busque abrigo em locais seguros",
        "Taquari in severe flood, with extreme risk to life. Seek shelter in safe places",
      ],
      more: {
        url: "https://www.defesacivil.rs.gov.br/alerta-extremo-rio-taquari-em-inundacao-severa",
        text: ["Alerta extremo às 01:15", "Extreme alert at 01:15"],
      },
      label: ["Inundação severa, extremo risco à vida", "Severe flood, extreme risk to life"],
    },
    // The table of this one says only that the river is rising again.
    bulletin("2024-05-02T03:48", ["2024-05-02T02:00", 2377], null),
  ],
};
