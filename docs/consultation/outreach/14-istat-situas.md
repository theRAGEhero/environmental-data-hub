# 14 — Bozza outreach: ISTAT SITUAS / contatto metadati geoportale

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `geoportal.note@istat.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C26 (ISTAT SITUAS / contatto metadati geoportale); C27 (ANPR/Ministero dell'Interno) solo come follow-up successivo
- **Domande coda:** #9 `cross-domain-identifiers-and-comparisons`; #15 `ws3-municipality-vintage-links`; #16 `ws3-municipal-waste-reporting-scope`; #18 `ws3-grins-station-territory-context`
- **Dossier di riferimento:** `docs/consultation/dossiers/06-geografia-identita-e-storia-amministrativa.md`
- **Lingua:** Italian
- **Canale:** email (contatto metadati geoportale; portale SITUAS)
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://situas.istat.it/web/ ; https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ ; https://geodati.gov.it/geoportale/visualizzazione-metadati/scheda-metadati?metadataid=istat%3A000021%3A20230411%3A123418 (shortlist C26, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 06 (o estratto pertinente) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Oggetto:** Chiarimento su SITUAS, codici storici e vintage dei confini comunali 2026

Gentile Ufficio SITUAS / contatto metadati geoportale ISTAT,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti periodi, vintage e codici; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come autorità statistica per confini, codici e variazioni amministrative per un chiarimento documentale, senza richiesta di parere legale né di endorsement.

Esaminiamo i confini amministrativi ISTAT 2026 (statistici generalizzati 10 m, ETRS89/UTM32N, CC BY 4.0): 7.896 comuni al vintage 1-1-2026 (7.892 geometrie valide; 4 invalide: 072037 Rutigliano, 072040 Sannicandro di Bari, 081019 Santa Ninfa, 087009 Bronte), a fronte di 7.894 codici nella lista aggiornata al 21 febbraio 2026, dopo Lirio→Montalto Pavese (31 gennaio 2026, 7.896→7.895) e Castegnero+Nanto→Castegnero Nanto (codice 024129, 21 febbraio 2026, 7.895→7.894). La Sardegna è interamente recodificata dal 1° gennaio 2026 (es. 092009→118006). SITUAS copre le variazioni dal 1861 al presente con atti, date di validità, ricostruzione codici e report di Traslazione (es. report JSON `pdata=01/01/2025&pfun=61`), ma l'XLSX 1991–2025 contiene solo conteggi aggregati, non un crosswalk record.

Vorremmo un chiarimento scritto su:

1. Quali regole legano il periodo di riferimento del dato (2024/2025) al vintage dei confini e dei codici (1 gennaio 2026 vs lista 21 febbraio 2026)? Un codice invariato è sufficiente per un collegamento storico o serve un atto?
2. SITUAS può fornire report/API stabili con atti e date di validità per fusioni/scissioni (es. Lirio→Montalto Pavese; Castegnero+Nanto→Castegnero Nanto, 024129; Sardegna 092009→118006)? I report hanno ID durevoli e versionati?
3. Per split/merge, esiste una relazione ufficiale successore e una regola di allocazione territoriale (senza ripartizione automatica di area o popolazione)? L'XLSX 1991–2025 resta solo conteggi aggregati?
4. Come si spiega la differenza tra confini al 1-1-2026 (7.896) e lista codici al 21-02-2026 (7.894)? Le 4 geometrie invalide vanno conservate con geometria nulla, profilo testuale ed esclusione dall'eleggibilità spaziale?
5. Esiste una tabella di corrispondenza ufficiale/versionata per fusioni e recoding Sardegna, e come va citata (CC BY 4.0)?

Il dossier 06 è disponibile su richiesta; non alleghiamo dati grezzi, righe o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche, licenze e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C26 è l'autorità statistica per confini, codici, vintage e SITUAS e può chiarire le regole di collegamento storico, split/merge e stabilità dei report (Tier 1, #9/#15/#16/#18).
- **Allegato suggerito:** dossier 06, solo su richiesta o dopo approvazione; nessun dato grezzo o geometria.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta. ANPR/Ministero (C27) è solo follow-up successivo, senza richieste massive né dati personali.
- **Caveat:** nessuna email personale verificata per Tiziana Clary (usare solo l'ufficio C26); niente backcast al 2026 né allocazione automatica di area/popolazione; 4 geometrie invalide; la lista codici 21-02-2026 differisce dai confini 1-1-2026; lo XLSX SITUAS non è un crosswalk; eventuale risposta = evidenza, non approvazione.
- **Ufficio vs persona:** usare l'ufficio C26 e il portale SITUAS; nessun contatto personale.
