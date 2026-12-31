# 11 — Bozza outreach: ARPA Puglia Centro Regionale Mare / Regione Puglia

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `crm@arpa.puglia.it`
- **Cc:** `acquaesalute@regione.puglia.it`; `opendata@regione.puglia.it`
- **Tier:** 1
- **Contatto/i shortlist:** C21 (ARPA Puglia Centro Regionale Mare); C22 (Regione Puglia — open data / acqua e salute)
- **Domande coda:** #20 `ws3-puglia-bathing-assessment-period`
- **Dossier di riferimento:** `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: C21 https://dati.puglia.it/v2/dataset/aree-balneazione ; https://arpapuglia.portaleamministrazionetrasparente.it/pagina65_telefono-e-posta-elettronica.html ; C22 https://dati.puglia.it/v2/dataset/classificazione-delle-acque-di-balneazione-per-la-stagione-balneare-qualita-2024/risorsa/20b0381b-7356-4fd3-b369-e5a659dd56bb ; https://dati.puglia.it/v2/dataset/dati-controlli-qualita-acque-destinate-al-consumo-umano (shortlist C21/C22, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 03 (o estratto pertinente) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Oggetto:** Chiarimento su stagione, duplicati e geometria della classificazione balneazione Puglia (Qualità 2024)

Gentile Centro Regionale Mare ARPA Puglia, in copia Ufficio Acqua e Salute e Open Data della Regione Puglia,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo per un chiarimento documentale sulla classificazione delle acque di balneazione, senza richiesta di parere legale, valutazione del rischio sanitario o endorsement.

Esaminiamo il pacchetto CKAN "Classificazione … Qualità 2024", pubblicato il 18 novembre 2025 e descritto come valutazione ai sensi del D.Lgs. 116/2008 art. 7(c) sul quadriennio 2021–2024, ma con CSV intestato `QUALITÀ 2025`. Il datastore riporta 676 righe senza dizionario, mentre il file raw ha 999 righe, 322 duplicati e 6 colonne popolate. Il GeoJSON `arpa-puglia-aree-balneazione` (v1.0, 675 feature, 9 proprietà, CRS OGC:CRS84, CC BY 4.0) è stato confrontato con la classificazione: 674 corrispondenze, 2 class ID non abbinati e 1 geometria non abbinata. La guida API (Rev 09/10/2023) indica mesi 4–9 e `version` = "versione del tracciato dati"; PugliaSalute indica stagione 1 maggio–30 settembre e campionamento ARPA 1 aprile–30 settembre. La Direttiva 2006/7/CE e il D.Lgs. 116/2008 prevedono una valutazione su stagione corrente + 3 precedenti (quadriennio), con opzione motivata e soglie/classi specifiche.

Vorremmo un chiarimento scritto su:

1. Quale stagione e finestra di valutazione si applicano a questa distribuzione (2024 o 2025; quadriennio 2021–2024 o stagione singola)? Qual è la data di pubblicazione ufficiale?
2. Perché il datastore ha 676 righe mentre il CSV raw ha 999 righe con 322 duplicati? Sono la stessa release e quali duplicati sono attesi?
3. Quale versione e data di riferimento ha il GeoJSON (v1.0, 675 feature, OGC:CRS84)? File raw, datastore e GeoJSON sono la stessa release?
4. Per i 2 class ID non abbinati e la 1 geometria non abbinata esiste una sostituzione, omissione o spiegazione di ambito autoritativa? (Chiediamo un esempio, senza inviare geometrie.)
5. Cosa significa il campo `version` nella guida API ("versione del tracciato dati") e come si concilia con l'intestazione `QUALITÀ 2025` rispetto allo slug 2024?

Il dossier 03 è disponibile su richiesta; non alleghiamo dati grezzi, righe, geometrie o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni su licenze, privacy e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C21 è l'ufficio competente per la classificazione balneazione (stagione, finestra, geometria, ID non abbinati); C22 è titolare/gestore del portale open data e dei dati acqua/salute (Tier 1, #20).
- **Allegato suggerito:** dossier 03, solo su richiesta o dopo approvazione; nessun dato grezzo o geometria.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta. Per la classificazione tecnica usare C21; per metadati/pubblicazione C22.
- **Caveat:** conflitto 2024/2025, duplicati 676 vs 999/322 e 2 ID/1 geometria non abbinati non sono riconciliati; nessun overlay o interpretazione di rischio sanitario finché non confermati; la licenza CC BY 4.0 non autorizza automaticamente dati personali/localizzativi;.
- **Ufficio vs persona:** entrambi uffici; C21 in A, C22 in Cc come da shortlist.
