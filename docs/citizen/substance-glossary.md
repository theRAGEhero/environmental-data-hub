# Cosa ci circonda? — glossario delle sostanze e dei parametri ambientali

This document records the plain-Italian environmental-literacy wording used by
`web/citizen/content.js` (`SUBSTANCES`, `GLOSSARY_INTRO`,
`GLOSSARY_SOURCES`) for the internal **Cosa ci circonda?** (cosacicirconda.it)
citizen prototype, powered by Environmental Data Hub, together with the
authoritative sources behind it.

**Status and scope.** This is general environmental-literacy wording for the
internal citizen prototype. It is **not a health assessment**, does not
estimate personal exposure or health effects, and is **not an approved
methodology or interpretation in `decisions/methodology.yaml`**. It does not
replace source metadata, units, qualifiers, flags or caveats. A measurement at
a monitoring station or on one sample describes that point/matrix and time; it
does not determine the air a person breathes, the water a person drinks, or
any individual health outcome. Missing data, below-quantification results and
zeros remain distinct. `content.js` contains citation names and years only; the
full URLs are kept here.

## Sources (as verified for this wording)

- **OMS (WHO)** — *Global air quality guidelines: particulate matter (PM2.5
  and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide*
  (2021). https://www.who.int/publications/i/item/9789240034228
- **OMS (WHO)** — *Ambient (outdoor) air pollution — fact sheet* (aggiornata
  2026). https://www.who.int/en/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health
- **EEA (Agenzia europea dell'ambiente)** — *Air quality status report 2025*
  (2025). https://www.eea.europa.eu/en/analysis/publications/air-quality-status-report-2025
- **EEA** — *PFAS pollution in European waters* (2024).
  https://www.eea.europa.eu/en/analysis/publications/pfas-pollution-in-european-waters
- **EFSA** — Parere scientifico sui PFAS negli alimenti, *Risk to human health
  related to the presence of perfluoroalkyl substances in food*, EFSA Journal
  2020;18(9):6223 (2020). https://www.efsa.europa.eu/en/efsajournal/pub/6223
- **Commissione europea** — *Commission Notice: Technical guidelines on
  monitoring and analysis of PFAS in drinking water*, C/2024/4910 (2024).
  https://eur-lex.europa.eu/eli/C/2024/4910/oj/eng
- **OMS (WHO)** — *Arsenic — fact sheet* (2022).
  https://www.who.int/news-room/fact-sheets/detail/arsenic
- **EFSA** — *Update of the risk assessment of inorganic arsenic in food*,
  EFSA Journal 2024;22(1):e8488 (2024).
  https://www.efsa.europa.eu/en/efsajournal/pub/8488
- **OMS (WHO)** — *Lead poisoning — fact sheet* (aggiornata 2026).
  https://www.who.int/news-room/fact-sheets/detail/lead-poisoning-and-health
- **EFSA** — *Scientific Opinion on Lead in Food*, EFSA Journal
  2010;8(4):1570 (2010). https://www.efsa.europa.eu/en/efsajournal/pub/1570
- **OMS (WHO)** — *Mercury — fact sheet* (2024).
  https://www.who.int/news-room/fact-sheets/detail/mercury-and-health
- **EFSA** — Parere scientifico su mercurio e metilmercurio negli alimenti,
  EFSA Journal 2012;10(12):2985 (2012).
  https://www.efsa.europa.eu/en/efsajournal/pub/2985
- **EFSA** — *The 2024 European Union report on pesticide residues in food*,
  EFSA Journal 2026;24(5):e10054 (pubblicato nel 2026).
  https://www.efsa.europa.eu/en/efsajournal/pub/10054
- **EEA** — *Pesticides in rivers, lakes and groundwater in Europe*
  (indicatore, consultato nel 2026).
  https://www.eea.europa.eu/en/analysis/indicators/pesticides-in-rivers-lakes-and
- **Commissione europea** — *Questions and answers on maximum residue levels
  (MRLs) of pesticides* (consultata nel 2026).
  https://food.ec.europa.eu/plants/pesticides/maximum-residue-levels/qas-pesticides_en

## Intro (exact wording in `GLOSSARY_INTRO`)

> Queste spiegazioni sono un'introduzione divulgativa ai parametri ambientali:
> descrivono che cosa sono e che cosa misura un'osservazione. Non sono una
> valutazione sanitaria, non stimano l'esposizione personale e non
> stabiliscono effetti sulla salute. Non sostituiscono i metadati della fonte
> né le decisioni metodologiche del progetto.

## PM2.5 (`pm25`)

- **Cosa è:** Particolato atmosferico fine: una frazione dimensionale del
  particolato sospeso, formata da particelle solide e liquide con diametro
  aerodinamico indicativamente fino a 2,5 micrometri. Non è una singola
  sostanza chimica e comprende componenti di origine naturale e antropica.
- **Dove:** Aria ambiente, sia esterna sia interna; può essere emesso
  direttamente da combustione, traffico e attività industriali oppure formarsi
  in atmosfera da altri inquinanti.
- **Cosa misura:** Una stazione di monitoraggio misura la concentrazione di
  PM2.5 nell'aria in un punto e in un intervallo di tempo, secondo il metodo e
  le unità dichiarati dalla fonte. È un'osservazione ambientale locale: non
  misura l'aria respirata da una persona e non determina l'esposizione
  personale.
- **Cosa possiamo concludere:**
  - documentare la concentrazione riportata dalla fonte in quel punto e in quel
    periodo
  - osservare l'andamento della serie nella stazione senza interpolare i
    giorni o le ore mancanti
  - distinguere i valori numerici dai dati mancanti
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o l'aria respirata in un altro luogo
  - stabilire effetti sulla salute o un rischio sanitario
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di soglie normative o sanitarie non dichiarate dalla
    fonte
  - confrontare direttamente medie orarie, giornaliere e annuali come se
    fossero equivalenti
- **Fonte:** OMS — Global air quality guidelines (2021) / OMS — Ambient
  (outdoor) air pollution, scheda informativa / EEA — Air quality status
  report 2025.

## PM10 (`pm10`)

- **Cosa è:** Particolato atmosferico con diametro aerodinamico indicativamente
  fino a 10 micrometri: una frazione dimensionale che include sia il particolato
  fine (PM2.5) sia particelle più grandi. Non è una singola sostanza chimica; le
  fonti sono naturali (ad esempio polveri e sale marino) e antropiche
  (traffico, combustione, industrie, cantieri).
- **Dove:** Aria ambiente esterna e interna; può essere presente vicino alle
  sorgenti e essere trasportato dal vento.
- **Cosa misura:** Una stazione di monitoraggio misura la concentrazione di
  PM10 nell'aria in un punto e in un intervallo di tempo, con il metodo e le
  unità dichiarati dalla fonte. Il valore riguarda quel punto di monitoraggio e
  non descrive l'esposizione personale.
- **Cosa possiamo concludere:**
  - documentare la concentrazione riportata dalla fonte in quel punto e in quel
    periodo
  - osservare l'andamento della serie nella stazione senza interpolare i dati
    mancanti
  - distinguere i valori numerici dai giorni o dalle ore senza dato
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o l'aria respirata in un altro luogo
  - stabilire effetti sulla salute o un rischio sanitario
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di soglie normative o sanitarie non dichiarate dalla
    fonte
  - confrontare direttamente medie orarie, giornaliere e annuali come se
    fossero equivalenti
- **Fonte:** OMS — Global air quality guidelines (2021) / OMS — Ambient
  (outdoor) air pollution, scheda informativa / EEA — Air quality status
  report 2025.

## NO₂ (`no2`)

- **Cosa è:** Biossido (o diossido) di azoto: un gas reattivo prodotto
  soprattutto dalla combustione ad alta temperatura, in particolare dal
  traffico veicolare, dagli impianti di combustione e dalle attività
  industriali. Non è un ossido di azoto generico (NOx) e non è ozono; partecipa
  alla formazione di ozono e particolato secondario.
- **Dove:** Aria ambiente, con concentrazioni spesso più elevate vicino a
  strade e a sorgenti di combustione.
- **Cosa misura:** Una stazione di monitoraggio misura la concentrazione di NO₂
  nell'aria in un punto e in un intervallo di tempo, secondo il metodo e le
  unità dichiarati dalla fonte. È un'osservazione ambientale locale: non misura
  l'aria respirata da una persona e non determina l'esposizione personale.
- **Cosa possiamo concludere:**
  - documentare la concentrazione oraria o giornaliera riportata dalla
    stazione per il periodo indicato
  - osservare la variabilità della serie nella stazione senza medie né
    interpolazioni non dichiarate
  - distinguere i dati mancanti e i flag della fonte dai valori numerici
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o l'aria respirata in un altro luogo
  - stabilire effetti sulla salute o un rischio sanitario
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di soglie normative o sanitarie non dichiarate dalla
    fonte
  - confrontare direttamente medie orarie, giornaliere e annuali come se
    fossero equivalenti
- **Fonte:** OMS — Global air quality guidelines (2021) / OMS — Ambient
  (outdoor) air pollution, scheda informativa / EEA — Air quality status
  report 2025.

## Ozono (`o3`, voce opzionale)

- **Cosa è:** Ozono (O₃): un gas presente in atmosfera; nella troposfera è un
  inquinante secondario che si forma per reazioni fotochimiche tra altri
  inquinanti, ad esempio ossidi di azoto e composti organici volatili, in
  presenza di luce solare.
- **Dove:** Aria ambiente, soprattutto nelle giornate soleggiate e calde; può
  essere trasportato anche a distanza.
- **Cosa misura:** Una stazione di monitoraggio misura la concentrazione di
  ozono nell'aria in un punto e in un intervallo di tempo, con il metodo e le
  unità dichiarati dalla fonte. È un'osservazione ambientale locale e non una
  stima dell'esposizione personale.
- **Cosa possiamo concludere:**
  - documentare la concentrazione riportata dalla stazione per il punto e il
    periodo indicati
  - osservare la variabilità oraria o giornaliera della serie senza
    interpolazioni
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o l'aria respirata in un altro luogo
  - stabilire effetti sulla salute o un rischio sanitario
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di soglie normative o sanitarie non dichiarate dalla
    fonte
- **Fonte:** OMS — Global air quality guidelines (2021) / EEA — Air quality
  status report 2025.

## Benzene (`benzene`, voce opzionale)

- **Cosa è:** Benzene (C₆H₆): un idrocarburo aromatico volatile presente nelle
  benzine e in altri combustibili, emesso da traffico, combustione e attività
  industriali.
- **Dove:** Aria ambiente, in particolare vicino a strade e ad aree urbane o
  industriali.
- **Cosa misura:** Una stazione di monitoraggio misura la concentrazione di
  benzene nell'aria in un punto e in un intervallo di tempo, con il metodo e le
  unità dichiarati dalla fonte. Il dato descrive il punto di monitoraggio e non
  l'esposizione personale.
- **Cosa possiamo concludere:**
  - documentare la concentrazione riportata dalla stazione per il punto e il
    periodo indicati
  - osservare la variabilità della serie senza interpolazioni
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o l'aria respirata in un altro luogo
  - stabilire effetti sulla salute o un rischio sanitario
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di soglie normative o sanitarie non dichiarate dalla
    fonte
- **Fonte:** OMS — Global air quality guidelines (2021) / EEA — Air quality
  status report 2025.

## PFAS (`pfas`)

- **Cosa è:** PFAS (sostanze per- e polifluoroalchiliche): una famiglia di
  sostanze chimiche sintetiche con legami carbonio-fluoro molto stabili, usate
  in vari prodotti e processi industriali; sono persistenti nell'ambiente e
  includono composti come PFOA, PFOS, PFHxS e PFNA. Le fonti possono riportare
  anche somme, ad esempio la somma di 4 o di 30 PFAS, come parametri distinti e
  non equivalenti ai singoli composti.
- **Dove:** Acque superficiali e sotterranee, suolo, sedimenti, alimenti e altri
  comparti ambientali; possono essere presenti per attività industriali, uso di
  prodotti o fonti diffuse.
- **Cosa misura:** Un campionamento misura la concentrazione di uno o più PFAS
  in un campione d'acqua o di un'altra matrice, in un punto e in una data,
  secondo il metodo e le unità della fonte. Una somma riportata dalla fonte è
  un parametro aggregato della fonte, non una misura di tossicità; un valore
  sotto il limite di quantificazione non è zero e non equivale all'assenza. Il
  risultato riguarda il campione e non determina l'esposizione personale né
  effetti sulla salute.
- **Cosa possiamo concludere:**
  - documentare il valore o l'esito sotto limite riportato dalla fonte per quel
    punto e quella data
  - distinguere valori numerici, valori sotto limite di quantificazione e non
    determinati
  - seguire lo storico dei campionamenti dello stesso parametro e della stessa
    matrice senza aggregazioni
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o sanitaria
  - stabilire effetti sulla salute o un rischio
  - confrontare composti diversi o sommatorie come se fossero equivalenti
  - generalizzare a tutta la rete idrica o a tutta la popolazione
  - valutare il rispetto di limiti normativi o sanitari non presenti nella
    fonte
  - trattare un valore sotto il limite di quantificazione come zero o come
    assenza di PFAS
- **Fonte:** EEA — PFAS pollution in European waters (2024) / EFSA — Parere
  scientifico sui PFAS negli alimenti (2020) / Commissione europea —
  Orientamenti tecnici sui PFAS nell'acqua potabile (2024).

## Arsenico (`arsenico`)

- **Cosa è:** Arsenico: un metalloide presente naturalmente nella crosta
  terrestre, nei suoli, nelle rocce e nelle acque sotterranee; può anche
  derivare da attività antropiche come attività minerarie, industriali e uso
  storico di pesticidi. L'arsenico totale e l'arsenico inorganico sono
  parametri diversi e non vanno confusi.
- **Dove:** Acque superficiali e sotterranee, suolo, sedimenti e alimenti; nelle
  acque sotterranee può essere presente per dissoluzione naturale delle rocce.
- **Cosa misura:** Un campionamento misura la concentrazione di arsenico in un
  campione d'acqua o di un'altra matrice, in un punto e in una data, secondo il
  metodo e le unità della fonte. Il risultato è un'osservazione del campione e
  non una stima dell'esposizione personale o di effetti sulla salute.
- **Cosa possiamo concludere:**
  - documentare la concentrazione o l'esito riportato dalla fonte per quel
    campione e quella data
  - distinguere valori numerici, valori sotto limite e non determinati
  - seguire lo storico dei campionamenti dello stesso parametro senza
    aggregazioni
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o sanitaria
  - stabilire effetti sulla salute o un rischio
  - considerare equivalenti arsenico totale e arsenico inorganico
  - generalizzare a tutta l'acqua o a tutta la popolazione di un territorio
  - valutare il rispetto di limiti normativi o sanitari non presenti nella
    fonte
- **Fonte:** OMS — Arsenic, scheda informativa (2022) / EFSA — Aggiornamento
  della valutazione dell'arsenico inorganico negli alimenti (2024).

## Piombo (`piombo`)

- **Cosa è:** Piombo: un metallo pesante presente naturalmente in piccole
  quantità nell'ambiente; le fonti antropiche includono attività industriali,
  rifiuti, vernici, benzine storiche ed emissioni che possono contaminare suoli
  e acque. La matrice della misura (aria, acqua, suolo, alimento) è parte del
  significato del dato.
- **Dove:** Aria (nel particolato), suolo, acque, sedimenti e alimenti; può
  accumularsi in sedimenti e suoli.
- **Cosa misura:** Un campionamento o una misura ambientale riporta la
  concentrazione di piombo in una matrice, in un punto e in un periodo, con il
  metodo e le unità della fonte. Il dato descrive il campione o il punto di
  monitoraggio: non è una misura del piombo nel sangue, non determina
  l'esposizione personale e non stima il rischio sanitario.
- **Cosa possiamo concludere:**
  - documentare la concentrazione o l'esito riportato dalla fonte per la
    matrice, il punto e la data indicati
  - distinguere valori numerici, valori sotto limite e non determinati
  - osservare lo storico dei campionamenti senza aggregazioni tra matrici
    diverse
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o la concentrazione di piombo nel
    sangue
  - stabilire effetti sulla salute o un rischio sanitario
  - confrontare direttamente misure in matrici diverse come se fossero
    equivalenti
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di limiti normativi o sanitari non presenti nella
    fonte
- **Fonte:** OMS — Lead poisoning, scheda informativa (2026) / EFSA — Parere
  scientifico sul piombo negli alimenti (2010).

## Mercurio (`mercurio`)

- **Cosa è:** Mercurio: un metallo pesante presente naturalmente e rilasciato
  anche da attività antropiche (combustione, attività industriali, rifiuti);
  può trasformarsi in ambiente in forme organiche come il metilmercurio. Il
  mercurio totale misura la somma delle forme riportate dalla fonte e non
  equivale al solo metilmercurio.
- **Dove:** Aria, acque, sedimenti, suolo e alimenti, in particolare pesce e
  prodotti ittici; può depositarsi e accumularsi lungo le catene alimentari.
- **Cosa misura:** Una misura o un campionamento riporta la concentrazione di
  mercurio o di mercurio totale in una matrice, in un punto e in un periodo,
  secondo il metodo e le unità della fonte. È un'osservazione ambientale
  locale: non determina l'esposizione personale e non stima effetti sulla
  salute.
- **Cosa possiamo concludere:**
  - documentare la concentrazione o l'esito riportato dalla fonte per la
    matrice, il punto e la data indicati
  - distinguere valori numerici, valori sotto limite e non determinati
  - osservare lo storico dei campionamenti senza aggregazioni tra matrici
    diverse
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o sanitaria
  - stabilire effetti sulla salute o un rischio
  - considerare equivalenti mercurio totale e metilmercurio
  - confrontare direttamente misure in matrici diverse come se fossero
    equivalenti
  - generalizzare a tutta la popolazione o a un'intera area
  - valutare il rispetto di limiti normativi o sanitari non presenti nella
    fonte
- **Fonte:** OMS — Mercury, scheda informativa (2024) / EFSA — Parere
  scientifico su mercurio e metilmercurio negli alimenti (2012).

## Pesticidi (`pesticidi`)

- **Cosa è:** Pesticidi: sostanze o miscele usate per proteggere le colture,
  controllare organismi indesiderati e proteggere la salute pubblica; includono
  erbicidi, fungicidi, insetticidi e relativi metaboliti. La sostanza attiva, i
  suoi metaboliti e il residuo misurato sono parametri distinti; le fonti
  possono riportare singole sostanze (ad esempio glifosate, atrazina,
  metolachlor) o categorie di residui.
- **Dove:** Acque superficiali e sotterranee, suolo, aria e alimenti; la
  presenza può dipendere da usi agricoli, uso urbano e persistenza dei composti
  o dei loro metaboliti.
- **Cosa misura:** Un campionamento misura la concentrazione di una sostanza o
  di un residuo in un campione d'acqua, di alimento o di un'altra matrice, in
  un punto e in una data, secondo il metodo e le unità della fonte; i valori
  sotto il limite di quantificazione sono riportati come tali e non come zero.
  Il dato non determina l'esposizione personale né effetti sulla salute. Un
  limite massimo di residuo negli alimenti è un limite legale basato sulle
  buone pratiche agricole e non una soglia di sicurezza individuale, e non va
  confrontato con limiti per l'acqua.
- **Cosa possiamo concludere:**
  - riportare la concentrazione o l'esito testuale del campione per la sostanza
    e la data indicate
  - distinguere valori quantificati, valori sotto limite e non determinati
  - mostrare lo storico dei campionamenti senza aggregazioni tra sostanze o
    matrici
- **Cosa non possiamo concludere:**
  - determinare l'esposizione personale o sanitaria
  - stabilire effetti sulla salute o un rischio
  - considerare equivalenti sostanze diverse, metaboliti o sommatorie non
    dichiarate dalla fonte
  - stimare la conformità o il rispetto di limiti non presenti nella fonte
  - confrontare limiti massimi di residui negli alimenti con limiti per l'acqua
  - generalizzare a tutta l'acqua o a tutti gli alimenti di un territorio
- **Fonte:** EFSA — The 2024 European Union report on pesticide residues in
  food (2026) / EEA — Pesticides in rivers, lakes and groundwater in Europe /
  Commissione europea — Domande e risposte sui limiti massimi di residui dei
  pesticidi.

## Notes on interpretation boundaries

- The PM2.5 and PM10 entries describe **size fractions of particulate
  matter**, not separate chemical compounds; NO₂ is **not** a generic NOx
  value and is not ozone.
- PFAS is a **family**; single compounds, source-reported sums and "PFAS
  total" are different parameters. A `< LOQ` result is not zero and is not
  proof of absence.
- Arsenic total and inorganic arsenic are different; lead and mercury results
  depend on the matrix (air, water, soil, food) and, for mercury, total vs
  methylmercury. A single environmental value is not a blood lead measurement
  or a personal-exposure estimate.
- For pesticides, active substance, metabolite and measured residue are
  distinct; an EU maximum residue level (MRL) in food is a legal
  trade/good-agricultural-practice limit, not an individual safety threshold,
  and must not be compared with water limits.
- Annual, daily and hourly averages differ; missing values are not zero; one
  station does not represent personal exposure or legal compliance. These
  cautions are reflected in `LIMITS` and `DISCOVERY` in `content.js` and do not
  change any pending question in `decisions/methodology.yaml`.
