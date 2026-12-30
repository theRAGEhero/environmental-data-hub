/* Cosa ci circonda? — citizen content glossary + discovery metadata (classic script).
   Plain Italian environmental literacy wording only: no health, exposure or
   risk conclusions. Citation names/years only; full URLs live in
   docs/citizen/substance-glossary.md. No external requests or URLs. */
(function (root) {
  "use strict";

  const GLOSSARY_INTRO = "Queste spiegazioni sono un'introduzione divulgativa ai parametri ambientali: descrivono che cosa sono e che cosa misura un'osservazione. Non sono una valutazione sanitaria, non stimano l'esposizione personale e non stabiliscono effetti sulla salute. Non sostituiscono i metadati della fonte né le decisioni metodologiche del progetto.";

  const GLOSSARY_SOURCES = [
    {
      id: "who-aqg-2021",
      organization: "OMS (WHO)",
      publication: "Global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide",
      year: 2021,
      citation: "OMS — Global air quality guidelines (2021)",
    },
    {
      id: "who-ambient-air",
      organization: "OMS (WHO)",
      publication: "Ambient (outdoor) air pollution — fact sheet",
      year: 2026,
      citation: "OMS — Ambient (outdoor) air pollution, scheda informativa (aggiornata 2026)",
    },
    {
      id: "eea-aq-status-2025",
      organization: "EEA (Agenzia europea dell'ambiente)",
      publication: "Air quality status report 2025",
      year: 2025,
      citation: "EEA — Air quality status report 2025",
    },
    {
      id: "eea-pfas-waters-2024",
      organization: "EEA (Agenzia europea dell'ambiente)",
      publication: "PFAS pollution in European waters",
      year: 2024,
      citation: "EEA — PFAS pollution in European waters (2024)",
    },
    {
      id: "efsa-pfas-2020",
      organization: "EFSA (Autorità europea per la sicurezza alimentare)",
      publication: "Risk to human health related to the presence of perfluoroalkyl substances in food",
      year: 2020,
      citation: "EFSA — Parere scientifico sui PFAS negli alimenti (2020)",
    },
    {
      id: "eu-pfas-drinking-water-2024",
      organization: "Commissione europea",
      publication: "Technical guidelines on monitoring and analysis of PFAS in drinking water (Commission Notice C/2024/4910)",
      year: 2024,
      citation: "Commissione europea — Orientamenti tecnici sui PFAS nell'acqua potabile (2024)",
    },
    {
      id: "who-arsenic",
      organization: "OMS (WHO)",
      publication: "Arsenic — fact sheet",
      year: 2022,
      citation: "OMS — Arsenic, scheda informativa (2022)",
    },
    {
      id: "efsa-arsenic-2024",
      organization: "EFSA (Autorità europea per la sicurezza alimentare)",
      publication: "Update of the risk assessment of inorganic arsenic in food",
      year: 2024,
      citation: "EFSA — Aggiornamento della valutazione dell'arsenico inorganico negli alimenti (2024)",
    },
    {
      id: "who-lead",
      organization: "OMS (WHO)",
      publication: "Lead poisoning — fact sheet",
      year: 2026,
      citation: "OMS — Lead poisoning, scheda informativa (aggiornata 2026)",
    },
    {
      id: "efsa-lead-2010",
      organization: "EFSA (Autorità europea per la sicurezza alimentare)",
      publication: "Scientific Opinion on Lead in Food",
      year: 2010,
      citation: "EFSA — Parere scientifico sul piombo negli alimenti (2010)",
    },
    {
      id: "who-mercury",
      organization: "OMS (WHO)",
      publication: "Mercury — fact sheet",
      year: 2024,
      citation: "OMS — Mercury, scheda informativa (2024)",
    },
    {
      id: "efsa-mercury-2012",
      organization: "EFSA (Autorità europea per la sicurezza alimentare)",
      publication: "Risk for public health related to the presence of mercury and methylmercury in food",
      year: 2012,
      citation: "EFSA — Parere scientifico su mercurio e metilmercurio negli alimenti (2012)",
    },
    {
      id: "efsa-pesticides-residues-2024",
      organization: "EFSA (Autorità europea per la sicurezza alimentare)",
      publication: "The 2024 European Union report on pesticide residues in food",
      year: 2026,
      citation: "EFSA — The 2024 European Union report on pesticide residues in food (2026)",
    },
    {
      id: "eea-pesticides-indicator",
      organization: "EEA (Agenzia europea dell'ambiente)",
      publication: "Pesticides in rivers, lakes and groundwater in Europe",
      year: 2026,
      citation: "EEA — Pesticides in rivers, lakes and groundwater in Europe (indicatore, consultato nel 2026)",
    },
    {
      id: "eu-mrl-qa",
      organization: "Commissione europea",
      publication: "Questions and answers on maximum residue levels (MRLs) of pesticides",
      year: 2026,
      citation: "Commissione europea — Domande e risposte sui limiti massimi di residui dei pesticidi (consultata nel 2026)",
    },
  ];

  const SUBSTANCES = {
    pm25: {
      id: "pm25",
      label: "PM2.5",
      aliases: [
        "PM2.5",
        "PM₂.₅",
        "PM 2.5",
        "PM25",
        "PM2,5",
        "particolato fine",
        "particolato PM2.5",
        "particulate matter 2.5",
      ],
      what: "Particolato atmosferico fine: una frazione dimensionale del particolato sospeso, formata da particelle solide e liquide con diametro aerodinamico indicativamente fino a 2,5 micrometri. Non è una singola sostanza chimica e comprende componenti di origine naturale e antropica.",
      where: "Aria ambiente, sia esterna sia interna; può essere emesso direttamente da combustione, traffico e attività industriali oppure formarsi in atmosfera da altri inquinanti.",
      measurement: "Una stazione di monitoraggio misura la concentrazione di PM2.5 nell'aria in un punto e in un intervallo di tempo, secondo il metodo e le unità dichiarati dalla fonte. È un'osservazione ambientale locale: non misura l'aria respirata da una persona e non determina l'esposizione personale.",
      canConclude: [
        "documentare la concentrazione riportata dalla fonte in quel punto e in quel periodo",
        "osservare l'andamento della serie nella stazione senza interpolare i giorni o le ore mancanti",
        "distinguere i valori numerici dai dati mancanti",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o l'aria respirata in un altro luogo",
        "stabilire effetti sulla salute o un rischio sanitario",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di soglie normative o sanitarie non dichiarate dalla fonte",
        "confrontare direttamente medie orarie, giornaliere e annuali come se fossero equivalenti",
      ],
      source: "OMS — Global air quality guidelines (2021) / OMS — Ambient (outdoor) air pollution, scheda informativa / EEA — Air quality status report 2025",
    },
    pm10: {
      id: "pm10",
      label: "PM10",
      aliases: [
        "PM10",
        "PM 10",
        "PM₁₀",
        "particolato PM10",
        "particolato grossolano",
        "particulate matter 10",
      ],
      what: "Particolato atmosferico con diametro aerodinamico indicativamente fino a 10 micrometri: una frazione dimensionale che include sia il particolato fine (PM2.5) sia particelle più grandi. Non è una singola sostanza chimica; le fonti sono naturali (ad esempio polveri e sale marino) e antropiche (traffico, combustione, industrie, cantieri).",
      where: "Aria ambiente esterna e interna; può essere presente vicino alle sorgenti e essere trasportato dal vento.",
      measurement: "Una stazione di monitoraggio misura la concentrazione di PM10 nell'aria in un punto e in un intervallo di tempo, con il metodo e le unità dichiarati dalla fonte. Il valore riguarda quel punto di monitoraggio e non descrive l'esposizione personale.",
      canConclude: [
        "documentare la concentrazione riportata dalla fonte in quel punto e in quel periodo",
        "osservare l'andamento della serie nella stazione senza interpolare i dati mancanti",
        "distinguere i valori numerici dai giorni o dalle ore senza dato",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o l'aria respirata in un altro luogo",
        "stabilire effetti sulla salute o un rischio sanitario",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di soglie normative o sanitarie non dichiarate dalla fonte",
        "confrontare direttamente medie orarie, giornaliere e annuali come se fossero equivalenti",
      ],
      source: "OMS — Global air quality guidelines (2021) / OMS — Ambient (outdoor) air pollution, scheda informativa / EEA — Air quality status report 2025",
    },
    no2: {
      id: "no2",
      label: "NO₂",
      aliases: [
        "NO₂",
        "NO2",
        "biossido di azoto",
        "diossido di azoto",
        "biossido d'azoto",
        "nitrogen dioxide",
      ],
      what: "Biossido (o diossido) di azoto: un gas reattivo prodotto soprattutto dalla combustione ad alta temperatura, in particolare dal traffico veicolare, dagli impianti di combustione e dalle attività industriali. Non è un ossido di azoto generico (NOx) e non è ozono; partecipa alla formazione di ozono e particolato secondario.",
      where: "Aria ambiente, con concentrazioni spesso più elevate vicino a strade e a sorgenti di combustione.",
      measurement: "Una stazione di monitoraggio misura la concentrazione di NO₂ nell'aria in un punto e in un intervallo di tempo, secondo il metodo e le unità dichiarati dalla fonte. È un'osservazione ambientale locale: non misura l'aria respirata da una persona e non determina l'esposizione personale.",
      canConclude: [
        "documentare la concentrazione oraria o giornaliera riportata dalla stazione per il periodo indicato",
        "osservare la variabilità della serie nella stazione senza medie né interpolazioni non dichiarate",
        "distinguere i dati mancanti e i flag della fonte dai valori numerici",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o l'aria respirata in un altro luogo",
        "stabilire effetti sulla salute o un rischio sanitario",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di soglie normative o sanitarie non dichiarate dalla fonte",
        "confrontare direttamente medie orarie, giornaliere e annuali come se fossero equivalenti",
      ],
      source: "OMS — Global air quality guidelines (2021) / OMS — Ambient (outdoor) air pollution, scheda informativa / EEA — Air quality status report 2025",
    },
    o3: {
      id: "o3",
      label: "Ozono",
      aliases: ["Ozono", "O₃", "O3", "ozone", "ozono troposferico"],
      what: "Ozono (O₃): un gas presente in atmosfera; nella troposfera è un inquinante secondario che si forma per reazioni fotochimiche tra altri inquinanti, ad esempio ossidi di azoto e composti organici volatili, in presenza di luce solare.",
      where: "Aria ambiente, soprattutto nelle giornate soleggiate e calde; può essere trasportato anche a distanza.",
      measurement: "Una stazione di monitoraggio misura la concentrazione di ozono nell'aria in un punto e in un intervallo di tempo, con il metodo e le unità dichiarati dalla fonte. È un'osservazione ambientale locale e non una stima dell'esposizione personale.",
      canConclude: [
        "documentare la concentrazione riportata dalla stazione per il punto e il periodo indicati",
        "osservare la variabilità oraria o giornaliera della serie senza interpolazioni",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o l'aria respirata in un altro luogo",
        "stabilire effetti sulla salute o un rischio sanitario",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di soglie normative o sanitarie non dichiarate dalla fonte",
      ],
      source: "OMS — Global air quality guidelines (2021) / EEA — Air quality status report 2025",
    },
    benzene: {
      id: "benzene",
      label: "Benzene",
      aliases: ["Benzene", "C6H6", "C₆H₆"],
      what: "Benzene (C₆H₆): un idrocarburo aromatico volatile presente nelle benzine e in altri combustibili, emesso da traffico, combustione e attività industriali.",
      where: "Aria ambiente, in particolare vicino a strade e ad aree urbane o industriali.",
      measurement: "Una stazione di monitoraggio misura la concentrazione di benzene nell'aria in un punto e in un intervallo di tempo, con il metodo e le unità dichiarati dalla fonte. Il dato descrive il punto di monitoraggio e non l'esposizione personale.",
      canConclude: [
        "documentare la concentrazione riportata dalla stazione per il punto e il periodo indicati",
        "osservare la variabilità della serie senza interpolazioni",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o l'aria respirata in un altro luogo",
        "stabilire effetti sulla salute o un rischio sanitario",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di soglie normative o sanitarie non dichiarate dalla fonte",
      ],
      source: "OMS — Global air quality guidelines (2021) / EEA — Air quality status report 2025",
    },
    pfas: {
      id: "pfas",
      label: "PFAS",
      aliases: [
        "PFAS",
        "PFOA",
        "PFOS",
        "PFHxS",
        "PFNA",
        "PFBA",
        "PFBS",
        "PFHxA",
        "PFPeA",
        "GenX",
        "HFPO-DA",
        "6:2 FTS",
        "acidi perfluoroalchilici",
        "sostanze perfluoroalchiliche",
        "perfluorurati",
        "polifluoroalchilici",
        "Somma di 4 PFAS",
        "Somma di 30 PFAS",
      ],
      what: "PFAS (sostanze per- e polifluoroalchiliche): una famiglia di sostanze chimiche sintetiche con legami carbonio-fluoro molto stabili, usate in vari prodotti e processi industriali; sono persistenti nell'ambiente e includono composti come PFOA, PFOS, PFHxS e PFNA. Le fonti possono riportare anche somme, ad esempio la somma di 4 o di 30 PFAS, come parametri distinti e non equivalenti ai singoli composti.",
      where: "Acque superficiali e sotterranee, suolo, sedimenti, alimenti e altri comparti ambientali; possono essere presenti per attività industriali, uso di prodotti o fonti diffuse.",
      measurement: "Un campionamento misura la concentrazione di uno o più PFAS in un campione d'acqua o di un'altra matrice, in un punto e in una data, secondo il metodo e le unità della fonte. Una somma riportata dalla fonte è un parametro aggregato della fonte, non una misura di tossicità; un valore sotto il limite di quantificazione non è zero e non equivale all'assenza. Il risultato riguarda il campione e non determina l'esposizione personale né effetti sulla salute.",
      canConclude: [
        "documentare il valore o l'esito sotto limite riportato dalla fonte per quel punto e quella data",
        "distinguere valori numerici, valori sotto limite di quantificazione e non determinati",
        "seguire lo storico dei campionamenti dello stesso parametro e della stessa matrice senza aggregazioni",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o sanitaria",
        "stabilire effetti sulla salute o un rischio",
        "confrontare composti diversi o sommatorie come se fossero equivalenti",
        "generalizzare a tutta la rete idrica o a tutta la popolazione",
        "valutare il rispetto di limiti normativi o sanitari non presenti nella fonte",
        "trattare un valore sotto il limite di quantificazione come zero o come assenza di PFAS",
      ],
      source: "EEA — PFAS pollution in European waters (2024) / EFSA — Parere scientifico sui PFAS negli alimenti (2020) / Commissione europea — Orientamenti tecnici sui PFAS nell'acqua potabile (2024)",
    },
    arsenico: {
      id: "arsenico",
      label: "Arsenico",
      aliases: ["Arsenico", "As", "arsenic", "arsenico totale"],
      what: "Arsenico: un metalloide presente naturalmente nella crosta terrestre, nei suoli, nelle rocce e nelle acque sotterranee; può anche derivare da attività antropiche come attività minerarie, industriali e uso storico di pesticidi. L'arsenico totale e l'arsenico inorganico sono parametri diversi e non vanno confusi.",
      where: "Acque superficiali e sotterranee, suolo, sedimenti e alimenti; nelle acque sotterranee può essere presente per dissoluzione naturale delle rocce.",
      measurement: "Un campionamento misura la concentrazione di arsenico in un campione d'acqua o di un'altra matrice, in un punto e in una data, secondo il metodo e le unità della fonte. Il risultato è un'osservazione del campione e non una stima dell'esposizione personale o di effetti sulla salute.",
      canConclude: [
        "documentare la concentrazione o l'esito riportato dalla fonte per quel campione e quella data",
        "distinguere valori numerici, valori sotto limite e non determinati",
        "seguire lo storico dei campionamenti dello stesso parametro senza aggregazioni",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o sanitaria",
        "stabilire effetti sulla salute o un rischio",
        "considerare equivalenti arsenico totale e arsenico inorganico",
        "generalizzare a tutta l'acqua o a tutta la popolazione di un territorio",
        "valutare il rispetto di limiti normativi o sanitari non presenti nella fonte",
      ],
      source: "OMS — Arsenic, scheda informativa (2022) / EFSA — Aggiornamento della valutazione dell'arsenico inorganico negli alimenti (2024)",
    },
    piombo: {
      id: "piombo",
      label: "Piombo",
      aliases: ["Piombo", "Pb", "lead", "piombo totale"],
      what: "Piombo: un metallo pesante presente naturalmente in piccole quantità nell'ambiente; le fonti antropiche includono attività industriali, rifiuti, vernici, benzine storiche ed emissioni che possono contaminare suoli e acque. La matrice della misura (aria, acqua, suolo, alimento) è parte del significato del dato.",
      where: "Aria (nel particolato), suolo, acque, sedimenti e alimenti; può accumularsi in sedimenti e suoli.",
      measurement: "Un campionamento o una misura ambientale riporta la concentrazione di piombo in una matrice, in un punto e in un periodo, con il metodo e le unità della fonte. Il dato descrive il campione o il punto di monitoraggio: non è una misura del piombo nel sangue, non determina l'esposizione personale e non stima il rischio sanitario.",
      canConclude: [
        "documentare la concentrazione o l'esito riportato dalla fonte per la matrice, il punto e la data indicati",
        "distinguere valori numerici, valori sotto limite e non determinati",
        "osservare lo storico dei campionamenti senza aggregazioni tra matrici diverse",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o la concentrazione di piombo nel sangue",
        "stabilire effetti sulla salute o un rischio sanitario",
        "confrontare direttamente misure in matrici diverse come se fossero equivalenti",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di limiti normativi o sanitari non presenti nella fonte",
      ],
      source: "OMS — Lead poisoning, scheda informativa (2026) / EFSA — Parere scientifico sul piombo negli alimenti (2010)",
    },
    mercurio: {
      id: "mercurio",
      label: "Mercurio",
      aliases: ["Mercurio", "Hg", "mercury", "mercurio totale"],
      what: "Mercurio: un metallo pesante presente naturalmente e rilasciato anche da attività antropiche (combustione, attività industriali, rifiuti); può trasformarsi in ambiente in forme organiche come il metilmercurio. Il mercurio totale misura la somma delle forme riportate dalla fonte e non equivale al solo metilmercurio.",
      where: "Aria, acque, sedimenti, suolo e alimenti, in particolare pesce e prodotti ittici; può depositarsi e accumularsi lungo le catene alimentari.",
      measurement: "Una misura o un campionamento riporta la concentrazione di mercurio o di mercurio totale in una matrice, in un punto e in un periodo, secondo il metodo e le unità della fonte. È un'osservazione ambientale locale: non determina l'esposizione personale e non stima effetti sulla salute.",
      canConclude: [
        "documentare la concentrazione o l'esito riportato dalla fonte per la matrice, il punto e la data indicati",
        "distinguere valori numerici, valori sotto limite e non determinati",
        "osservare lo storico dei campionamenti senza aggregazioni tra matrici diverse",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o sanitaria",
        "stabilire effetti sulla salute o un rischio",
        "considerare equivalenti mercurio totale e metilmercurio",
        "confrontare direttamente misure in matrici diverse come se fossero equivalenti",
        "generalizzare a tutta la popolazione o a un'intera area",
        "valutare il rispetto di limiti normativi o sanitari non presenti nella fonte",
      ],
      source: "OMS — Mercury, scheda informativa (2024) / EFSA — Parere scientifico su mercurio e metilmercurio negli alimenti (2012)",
    },
    pesticidi: {
      id: "pesticidi",
      label: "Pesticidi",
      aliases: [
        "Pesticidi",
        "Pesticide",
        "fitofarmaci",
        "prodotti fitosanitari",
        "residui di pesticidi",
        "Glifosate",
        "Glyphosate",
        "Glifosato",
        "Atrazina",
        "Desetilatrazina",
        "Terbutilazina",
        "Metolachlor",
        "Bentazone",
        "Boscalid",
        "Dimetomorf",
        "Diuron",
        "Metribuzina",
        "Terbutrina",
        "MCPA",
        "Pendimetalin",
        "Alachlor",
        "Mecoprop",
        "2,4-D",
      ],
      what: "Pesticidi: sostanze o miscele usate per proteggere le colture, controllare organismi indesiderati e proteggere la salute pubblica; includono erbicidi, fungicidi, insetticidi e relativi metaboliti. La sostanza attiva, i suoi metaboliti e il residuo misurato sono parametri distinti; le fonti possono riportare singole sostanze (ad esempio glifosate, atrazina, metolachlor) o categorie di residui.",
      where: "Acque superficiali e sotterranee, suolo, aria e alimenti; la presenza può dipendere da usi agricoli, uso urbano e persistenza dei composti o dei loro metaboliti.",
      measurement: "Un campionamento misura la concentrazione di una sostanza o di un residuo in un campione d'acqua, di alimento o di un'altra matrice, in un punto e in una data, secondo il metodo e le unità della fonte; i valori sotto il limite di quantificazione sono riportati come tali e non come zero. Il dato non determina l'esposizione personale né effetti sulla salute. Un limite massimo di residuo negli alimenti è un limite legale basato sulle buone pratiche agricole e non una soglia di sicurezza individuale, e non va confrontato con limiti per l'acqua.",
      canConclude: [
        "riportare la concentrazione o l'esito testuale del campione per la sostanza e la data indicate",
        "distinguere valori quantificati, valori sotto limite e non determinati",
        "mostrare lo storico dei campionamenti senza aggregazioni tra sostanze o matrici",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o sanitaria",
        "stabilire effetti sulla salute o un rischio",
        "considerare equivalenti sostanze diverse, metaboliti o sommatorie non dichiarate dalla fonte",
        "stimare la conformità o il rispetto di limiti non presenti nella fonte",
        "confrontare limiti massimi di residui negli alimenti con limiti per l'acqua",
        "generalizzare a tutta l'acqua o a tutti gli alimenti di un territorio",
      ],
      source: "EFSA — The 2024 European Union report on pesticide residues in food (2026) / EEA — Pesticides in rivers, lakes and groundwater in Europe / Commissione europea — Domande e risposte sui limiti massimi di residui dei pesticidi",
    },
  };

  const DISCOVERY = {
    pfas: {
      id: "pfas",
      question: "Dove sono stati effettuati i campionamenti dei PFAS?",
      coverage: "Solo Veneto · 1.373 punti di campionamento",
      period: "2013–2026",
      context: "Punti di campionamento delle acque superficiali, sotterranee e sorgenti/risorgive. Il livello mostra singoli parametri o le somme riportate dalla fonte (ad esempio somma di 4 PFAS e somma di 30 PFAS): somme e singoli composti non sono equivalenti; i valori sotto limite di quantificazione restano distinti e non sono zero; i punti sono quelli della fonte e non un censimento della contaminazione.",
      shortContext: "Solo Veneto; campioni e somme riportati dalla fonte; < LOQ e (-) distinti, mai zero; non un censimento della contaminazione.",
      category: "acqua",
      layer: "acqua-pfas-veneto",
      selectors: { param: "somma4", year: "2025", matrix: "SOTTERRANEE" },
      target: { category: "acqua", layer: "acqua-pfas-veneto", selectors: { param: "somma4", year: "2025", matrix: "SOTTERRANEE" } },
    },
    pm10: {
      id: "pm10",
      question: "Come sono cambiate le concentrazioni di PM10?",
      coverage: "Friuli-Venezia Giulia · stazioni ARPA FVG",
      period: "2005–2026",
      context: "Serie giornaliere; nessuna media tra stazioni. Ogni valore è quello riportato dalla stazione per il giorno selezionato; i giorni senza dato non vengono interpolati e i flag sono quelli della fonte.",
      shortContext: "Solo Friuli-Venezia Giulia; valori giornalieri grezzi, nessuna media; i giorni mancanti non vengono interpolati.",
      category: "aria",
      layer: "aria-fvg",
      selectors: { param: "pm10" },
      target: { category: "aria", layer: "aria-fvg", selectors: { param: "pm10" } },
    },
    siti: {
      id: "siti",
      question: "Dove si trovano i procedimenti di bonifica?",
      coverage: "Italia · 17.545 record di procedura (non siti unici)",
      period: "2024",
      context: "Classificazioni amministrative riportate dalla fonte (contaminato, potenzialmente contaminato, non contaminato, in attesa di accertamenti analitici, non disponibile). I record sono procedimenti amministrativi, non siti unici né misure di gravità; alcune posizioni sono convenzionali o incerte e alcune date possono essere convenzionali.",
      shortContext: "Procedimenti amministrativi, non siti unici né misure di gravità; alcune posizioni sono convenzionali o incerte.",
      category: "siti",
      layer: "siti-mosaico",
      selectors: { status: "all" },
      target: { category: "siti", layer: "siti-mosaico", selectors: { status: "all" } },
    },
    suolo: {
      id: "suolo",
      question: "Quanto territorio abbiamo consumato?",
      coverage: "Italia · comuni ISTAT 2026-01-01",
      period: "2025",
      context: "Percentuale di suolo consumato per comune secondo ISPRA/SNPA; la mappa mostra il valore comunale così come riportato, senza stime e senza confronti con soglie.",
      shortContext: "Italia comune per comune; classi di visualizzazione, non soglie; abbinamento al codice comunale non ancora verificato.",
      category: "suolo",
      layer: "suolo-consumo",
      selectors: {},
      target: { category: "suolo", layer: "suolo-consumo", selectors: {} },
    },
    potabile: {
      id: "potabile",
      question: "Cosa sappiamo dell'acqua che beviamo?",
      coverage: "Solo Puglia · 229 comuni · 2023",
      period: "2023",
      context: "Conteggi di analisi, non tasso di conformità: il pannello mostra quante analisi riportano un valore numerico, un valore sotto limite o un esito qualitativo, per comune e parametro. Nessuna coordinata geografica e nessuna stima di esposizione.",
      shortContext: "Solo Puglia 2023; conteggi di analisi, non tassi di conformità; nessuna geografia dei punti di prelievo.",
      category: "acqua",
      layer: "acqua-puglia-potabile",
      selectors: {},
      target: { category: "acqua", layer: "acqua-puglia-potabile", selectors: {} },
    },
    eea: {
      id: "eea",
      question: "Che aria c'era in Italia a gennaio 2024?",
      coverage: "Italia · 632 stazioni (posizione provvisoria)",
      period: "gennaio 2024",
      context: "Osservazioni orarie grezze della rete EEA per l'ora selezionata; nessuna media e sentinella -9999 esclusa. Le coordinate delle 632 stazioni derivano da un abbinamento provvisorio al registro GRINS; 16 stazioni non abbinate restano fuori dalla mappa.",
      shortContext: "Italia; valori orari grezzi, nessuna media; posizioni delle stazioni provvisorie (abbinamento provvisorio).",
      category: "aria",
      layer: "aria-eea",
      selectors: { param: "no2", time: "2024-01-15T12:00:00" },
      target: { category: "aria", layer: "aria-eea", selectors: { param: "no2", time: "2024-01-15T12:00:00" } },
    },
    emissioni: {
      id: "emissioni",
      label: "Emissioni industriali — non disponibili",
      question: "Quali emissioni industriali sono presenti?",
      coverage: "Nessun livello verificato disponibile",
      period: "—",
      context: "Non è ancora disponibile un dataset verificato delle emissioni industriali: questa vista è disattivata e non mostra valori inventati.",
      shortContext: "Nessun dataset verificato disponibile: la vista è disattivata e non mostra valori inventati.",
      disabled: true,
      category: null,
      layer: null,
      selectors: null,
      target: null,
    },
  };
  // Alias non enumerabile per chi cerca la voce disattivata con chiave "disabled".
  if (typeof Object.defineProperty === "function") {
    try {
      Object.defineProperty(DISCOVERY, "disabled", {
        value: DISCOVERY.emissioni,
        enumerable: false,
        configurable: false,
        writable: false,
      });
    } catch (err) {
      /* alias opzionale */
    }
  }

  const LIMITS = {
    eea: {
      canConclude: [
        "conoscere il valore orario grezzo riportato dalla stazione per l'ora selezionata",
        "vedere i codici di validità e verifica della fonte e distinguere ore mancanti o sentinella",
        "seguire la serie oraria senza medie né interpolazioni",
      ],
      cannotConclude: [
        "stimare l'aria respirata in un luogo diverso dalla stazione o l'esposizione personale",
        "stabilire effetti sulla salute o un rischio sanitario",
        "confrontare inquinanti diversi o aggregare ore in medie non pubblicate",
        "generalizzare la copertura a tutte le stazioni italiane: la posizione di 632 stazioni è provvisoria",
      ],
    },
    fvg: {
      canConclude: [
        "conoscere il valore giornaliero grezzo riportato dalla stazione per la data selezionata",
        "vedere i flag della fonte (dati insufficienti, superamento segnalato) come dichiarati",
        "seguire la serie giornaliera senza collegare i giorni mancanti",
      ],
      cannotConclude: [
        "stimare l'aria respirata in un altro luogo o l'esposizione personale",
        "stabilire effetti sulla salute o un rischio sanitario",
        "calcolare medie tra stazioni o aggregazioni non presenti nella fonte",
        "valutare il rispetto di soglie normative non dichiarate nella fonte",
      ],
    },
    water: {
      canConclude: [
        "leggere il valore o l'esito riportato dalla fonte per il punto, il parametro, la matrice e la data selezionati",
        "distinguere valori numerici, valori sotto limite di quantificazione, non determinati e altri esiti testuali",
        "seguire lo storico dei campionamenti senza aggregazioni tra date, matrici o parametri",
      ],
      cannotConclude: [
        "determinare l'esposizione personale o effetti sulla salute",
        "trattare un valore sotto limite come zero o come assenza di sostanza",
        "considerare equivalenti sostanze, matrici o sommatorie diverse",
        "generalizzare a tutta la rete idrica o a tutta la popolazione",
        "valutare il rispetto di limiti normativi non presenti nella fonte",
      ],
    },
    mosaico: {
      canConclude: [
        "localizzare i record di procedura amministrativa e leggere le classificazioni dichiarate dalla fonte",
        "vedere lo stato del procedimento, il tipo, l'autorità e le date come riportati",
        "segnalare le coordinate convenzionali e le date convenzionali 01/01/1970",
      ],
      cannotConclude: [
        "contare siti contaminati unici o stimare la prevalenza di contaminazione",
        "misurare la gravità della contaminazione o un rischio sanitario",
        "assumere che la copertura territoriale sia omogenea",
        "trattare le coordinate convenzionali o incerte come posizioni esatte",
      ],
    },
    soil: {
      canConclude: [
        "leggere la percentuale di suolo consumato riportata per il comune selezionato",
        "confrontare il valore comunale con gli altri comuni della stessa fonte e dello stesso periodo",
        "vedere la superficie consumata in ettari quando riportata",
      ],
      cannotConclude: [
        "stimare l'esposizione personale o effetti sulla salute",
        "valutare la qualità ambientale complessiva del territorio",
        "confrontare valori di periodi o fonti diverse senza verificare metodi e definizioni",
        "trattare i valori come soglie normative o sanitarie",
      ],
    },
    food: {
      canConclude: [
        "leggere i conteggi di risultati riportati dalla fonte per parametro, alimento e stato",
        "distinguere risultati quantificati (VAL), sotto limite di quantificazione (LOQ) e altri stati della fonte",
        "vedere la distribuzione mensile e le categorie alimentari di cui alla fonte",
      ],
      cannotConclude: [
        "stimare concentrazioni continue, esposizione personale o rischio sanitario",
        "calcolare tassi di conformità o prevalenza non dichiarati dalla fonte",
        "attribuire i campioni a una regione o a un luogo di produzione",
        "confrontare alimenti o sostanze diverse come se fossero equivalenti",
      ],
    },
    potabile: {
      canConclude: [
        "leggere il numero di analisi riportate dalla fonte per comune, parametro e stato del risultato",
        "distinguere valori numerici, valori sotto limite, esiti qualitativi e dati mancanti",
        "vedere la distribuzione mensile e i comuni con più analisi riportate",
      ],
      cannotConclude: [
        "calcolare un tasso di conformità dell'acqua potabile",
        "determinare l'esposizione personale o effetti sulla salute",
        "localizzare i punti di prelievo: il livello non contiene coordinate geografiche",
        "generalizzare i risultati del 2023 ad altri anni o ad altre regioni",
      ],
    },
  };

  /* ------------------------------------------------------------------ */
  /* Substance lookup                                                    */
  /* ------------------------------------------------------------------ */

  function normalizeLookup(value) {
    return String(value === null || value === undefined ? "" : value)
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/₂/g, "2")
      .replace(/₃/g, "3")
      .replace(/₅/g, "5")
      .replace(/₁/g, "1")
      .replace(/₆/g, "6")
      .replace(/[’']/g, "'")
      .toLowerCase()
      .trim();
  }

  function compactLookup(value) {
    return normalizeLookup(value).replace(/[^a-z0-9]/g, "");
  }

  function aliasesOf(entry) {
    const out = [];
    const push = function (value) {
      if (value === null || value === undefined) return;
      const text = String(value);
      if (!text.trim()) return;
      if (out.indexOf(text) === -1) out.push(text);
    };
    push(entry.id);
    push(entry.label);
    if (Array.isArray(entry.aliases)) {
      for (let i = 0; i < entry.aliases.length; i++) push(entry.aliases[i]);
    }
    return out;
  }

  const substanceEntries = Object.keys(SUBSTANCES).map(function (key) {
    const entry = SUBSTANCES[key];
    entry.aliases = Array.isArray(entry.aliases) ? entry.aliases : [];
    return entry;
  });

  function matchScore(entry, input) {
    const normText = normalizeLookup(input);
    const compText = compactLookup(input);
    if (!compText) return 0;
    const aliases = aliasesOf(entry);
    let best = 0;
    for (let i = 0; i < aliases.length; i++) {
      const aliasNorm = normalizeLookup(aliases[i]);
      const aliasComp = compactLookup(aliases[i]);
      if (!aliasComp) continue;
      if (compText === aliasComp) return 1000 + aliasComp.length;
      if (normText === aliasNorm) return 950 + aliasNorm.length;
      if (aliasComp.length <= 2) {
        const escaped = aliasNorm.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        const pattern = new RegExp("(^|[^a-z0-9])" + escaped + "([^a-z0-9]|$)");
        if (pattern.test(normText)) best = Math.max(best, 700 + aliasComp.length);
        continue;
      }
      if (compText.indexOf(aliasComp) !== -1) {
        best = Math.max(best, 500 + aliasComp.length);
      } else if (normText.indexOf(aliasNorm) !== -1) {
        best = Math.max(best, 450 + aliasNorm.length);
      }
    }
    return best;
  }

  function getSubstanceInfo(textOrId) {
    if (textOrId === null || textOrId === undefined) return null;
    const text = String(textOrId);
    if (!text.trim()) return null;
    let bestEntry = null;
    let bestScore = 0;
    for (let i = 0; i < substanceEntries.length; i++) {
      const entry = substanceEntries[i];
      const score = matchScore(entry, text);
      if (score > bestScore) {
        bestScore = score;
        bestEntry = entry;
      }
    }
    return bestEntry;
  }

  const api = {
    SUBSTANCES: SUBSTANCES,
    getSubstanceInfo: getSubstanceInfo,
    DISCOVERY: DISCOVERY,
    LIMITS: LIMITS,
    GLOSSARY_INTRO: GLOSSARY_INTRO,
    GLOSSARY_SOURCES: GLOSSARY_SOURCES,
  };

  root.TIContent = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
