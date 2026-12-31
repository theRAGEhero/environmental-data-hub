# 09 — Bozza outreach: ARPA Lazio — Dipartimento Stato dell'Ambiente / Servizio Qualità dell'Aria e Monitoraggio Agenti Fisici

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `giada.marchegiani@arpalazio.gov.it`; `giorgio.evangelisti@arpalazio.gov.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C19 (ARPA Lazio — Dipartimento Stato dell'Ambiente / Servizio Qualità dell'Aria e Monitoraggio Agenti Fisici / Unità Centro Regionale Qualità Aria)
- **Domande coda:** #11 `lazio-air-network-and-drinking-water-scope`; #5 `water-regional-classification-comparability`; #21 `ws3-public-release-disclosure`
- **Dossier di riferimento:** `docs/consultation/dossiers/02-monitoraggio-atmosferico.md`; `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`; `docs/consultation/dossiers/08-licenze-privacy-e-pubblicazione.md`
- **Lingua:** Italian
- **Canale:** email (contatti CKAN pubblicati; richiedere instradamento all'ufficio competente)
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://dati.lazio.it/dataset/rete-di-monitoraggio-della-qualita-dell-aria ; https://dati.lazio.it/dataset/radioattivita-acque-potabili ; https://www.arpalazio.it/ambiente/aria/sistema-di-monitoraggio; laboratorio radioattività Viterbo senza contatto separato verificato (shortlist C19, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 02, 03 e 08 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga, indirizzo, coordinata, geometria o campione

---

**Oggetto:** Chiarimento su registro stazioni aria 2024, radioattività acque potabili e dati di localizzazione (ARPA Lazio)

Gentile Servizio Qualità dell'Aria e Monitoraggio Agenti Fisici / Centro Regionale Qualità Aria,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come ARPA Lazio per un chiarimento documentale su registro stazioni aria, radioattività delle acque potabili e dati di localizzazione, senza richiesta di parere legale né di endorsement.

Esaminiamo il registro stazioni aria 2024 (`arpaaria2024.csv`: 54 righe, 9 colonne, nessuna osservazione; pacchetto CKAN "Nessuna licenza trovata", risorsa 2024 CC BY 4.0, risorsa 2023 Pubblico Dominio) e il report 2024, che cita 55 stazioni di rete, 41 nel programma regionale, 14 escluse, 45 fisse pianificate con 4 da sistemare, 53 localizzazioni attive, lo spostamento Santa Marinella→Santa Severa, Tarquinia non operativa e l'interruzione Fiumaretta di agosto 2024. Esaminiamo inoltre il CSV radioattività acque potabili 2024 (392 righe/21 colonne, marzo–dicembre 2024, byte Latin-1, 13 radionuclidi): in 13 righe `MAR` contiene `<` e sotto `Attività specifica` compare un numero che sembra il limite di rilevazione (es. 0,044 T-ALFA; 0,17 T-BETA; 0,002 Co-60), l'incertezza è vuota, e si osservano 5 zone vs 117 codici e codice matrice 181. Il quadro include D.Lgs. 28/2016 e WHO 2018 (non legge italiana); un singolo campione non dimostra conformità.

Vorremmo un chiarimento scritto su:

1. Come si riconciliano le 54 righe del registro, le 55 stazioni del report, 41 nel programma regionale, 14 escluse e 53 localizzazioni attive? Quali stazioni erano attive e in quali date (spostamento Santa Marinella→Santa Severa, Tarquinia, interruzione Fiumaretta)?
2. Cosa significano `MAR` con `<` e il valore numerico sotto `Attività specifica`? L'incertezza vuota significa assente/non calcolata? Quale disegno di campionamento e contesto (RR, AL, zone/ASL, codice matrice 181, 5 zone vs 117 codici) si applica?
3. Senza richiedere dati personali, indirizzi o coordinate esatte, quali campi, livelli di precisione (comune, provincia, zona) o aggregati sono pubblicabili in sicurezza per la radioattività e per le stazioni?
4. Quale licenza si applica tra pacchetto senza licenza, risorsa 2024 CC BY 4.0, risorsa 2023 pubblico dominio e note istituzionali restrittive? Quale attribuzione va usata?
5. Potete indicare definizioni ed esclusioni per un uso descrittivo (nessuna conclusione di conformità da singole misure) e instradare eventualmente al laboratorio competente?

I dossier 02, 03 e 08 sono disponibili su richiesta; non alleghiamo dati grezzi, righe, indirizzi, coordinate o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni su privacy, licenze e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C19 è il produttore regionale dei dataset aria, acque e radioattività e può riconciliare 54/55/53, chiarire `MAR`, incertezza, zone/codici, licenza e privacy (Tier 1, #11/#5/#21).
- **Allegato suggerito:** dossier 02, 03 e 08, solo su richiesta o dopo approvazione; nessun dato grezzo, indirizzo o coordinata.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** i contatti sono manutentori CKAN pubblicati, non necessariamente l'ufficio competente: chiedere instradamento. La radioattività contiene zone, ASL, coordinate e possibili dati sanitari: massima prudenza privacy; non chiedere né inviare dati personali o indirizzi; la licenza è conflittuale (pacchetto vs risorsa vs note); il laboratorio Viterbo non ha contatto separato verificato;.
- **Ufficio vs persona:** tono d'ufficio; usare entrambi gli indirizzi CKAN pubblicati e chiedere instradamento; nessuna PEC verificata in shortlist.
