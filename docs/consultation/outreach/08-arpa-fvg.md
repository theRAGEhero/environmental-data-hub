# 08 — Bozza outreach: ARPA FVG URP e Antonella Zanello

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `urp@arpa.fvg.it`; `antonella.zanello@arpa.fvg.it`
- **Cc:** —
- **Tier:** 1 (C16 ufficio) / 2 (C17 referente acque)
- **Contatto/i shortlist:** C16 (ARPA FVG URP/PEC); C17 (Antonella Zanello, Responsabile SOS Qualità acque interne); alternativa C18 (Regione FVG)
- **Domande coda:** #13 `regional-socrata-duplicates-and-long-format`
- **Dossier di riferimento:** `docs/consultation/dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`; `docs/consultation/dossiers/02-monitoraggio-atmosferico.md`
- **Lingua:** Italian
- **Canale:** email (URP; PEC `arpa@certregione.fvg.it` solo se approvata dal titolare)
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: C16 https://arpa.fvg.it/contatti/sedi-e-contatti ; C17 https://arpa.fvg.it/temi/temi/acqua (shortlist C16/C17, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 04 e 02 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Chiarimento su duplicati Socrata NO₂ e formato lungo acque/sedimenti ARPA FVG

Gentile URP ARPA FVG, gentile Antonella Zanello (Responsabile SOS Qualità acque interne),

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come produttore regionale e referente per le acque interne per un chiarimento documentale su duplicati Socrata e formato lungo, senza richiesta di parere legale né di endorsement.

Esaminiamo il dataset NO₂ `ke9b-p6z2` (311.169 righe/16 colonne, 197.711 distinte, 113.458 duplicati esatti, molteplicità massima 45, unità `ug/m3`, IODL 2.0; descrizioni colonne vuote) e PM10 `qp5k-6pvm` (197.266 righe/12 colonne, 0 duplicati). Esaminiamo inoltre i quattro dataset in formato lungo: `wthn-aebz` acque sotterranee (518.643 righe), `q8d6-8b5n` acque superficiali interne (959.573), `qcsf-bwk5` acque marino-costiere-transizione (277.147) e `f68q-kif9` sedimenti (5.577). Mescolano CAS, parametro, unità, matrice e risultato senza un dizionario di campo; la pagina dichiara conversione a unità comune, ma osserviamo unità miste; i PDF di laboratorio elencano LOQ non mappati; `Matrice` è la categoria del corpo idrico (sotterraneo, superficiale, marino, sedimento), mentre la matrice di campione è in campi come profondità, granulometria o specie; il CAS è vuoto per le somme e `chiave` è composita.

Vorremmo un chiarimento scritto su:

1. I 113.458 duplicati esatti del NO₂ (max 45; assenti in PM10) sono repliche legittime, revisioni o artefatti di esportazione? Quale chiave stabile, row ID e campi di sistema (`:id`, `:created_at`, `:updated_at`) consigliate?
2. Potete fornire un dizionario di campo ufficiale e i LOQ per parametro, matrice e periodo per i quattro dataset long-format (~1,76 milioni di righe), con la mappatura dei PDF di laboratorio?
3. La pagina dichiara conversione a unità comune ma i dati mostrano unità miste: quale unità di destinazione e quale fattore di conversione si applicano per parametro?
4. Come vanno letti `Matrice` (categoria del corpo idrico) e i campi di matrice di campione (profondità, granulometria, specie)?
5. Come trattare il CAS vuoto e le righe di somma, e la chiave composita `chiave`, senza mappare automaticamente identità o somme?

I dossier 04 e 02 sono disponibili su richiesta; non alleghiamo dati grezzi, righe, geometrie o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C16 è l'ufficio ARPA FVG (Tier 1) e C17 la referente SOS Qualità acque interne (Tier 2) per duplicati Socrata, formato lungo, unità e qualifier (#13).
- **Allegato suggerito:** dossier 04 e 02, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** usare URP C16 per la richiesta formale; C17 in copia/alternativa solo per domanda circoscritta; attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** nessun contatto dedicato per l'aria è verificato: per l'aria usare URP C16; C18 è l'alternativa regionale per titolarità/ambito. La PEC `arpa@certregione.fvg.it` va usata solo con approvazione umana. La causa dei duplicati non è stabilita; deduplicare senza chiave non è difendibile; il formato lungo non va pivotato senza dizionario/unità/matrice; `Matrice` non è la matrice di campione.
- **Ufficio vs persona:** ufficio prima; persona (C17) solo per domande circoscritte alle acque interne, come da shortlist.
