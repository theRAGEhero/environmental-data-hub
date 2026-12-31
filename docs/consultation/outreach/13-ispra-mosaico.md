# 13 — Bozza outreach: ISPRA MOSAICO / Dipartimento per il Servizio Geologico d'Italia

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `mosaico@isprambiente.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C08 (ISPRA MOSAICO / Dipartimento per il Servizio Geologico d'Italia); C09 (ISPRA URP/protocollo/affari legali) per conferma formale/licenza
- **Domande coda:** #4 `soil-mosaico-status-and-coverage`; #8 `mosaic-and-piemonte-licence-scope`; #21 `ws3-public-release-disclosure`
- **Dossier di riferimento:** `docs/consultation/dossiers/07-siti-contaminati-e-bonifica.md`; `docs/consultation/dossiers/08-licenze-privacy-e-pubblicazione.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://isprambiente.gov.it/it/attivita/suolo-e-territorio/siti-contaminati/anagrafe-dei-siti-da-bonificare ; https://www.dati.gov.it/node/view-dataset/dataset?id=6cb01abf-ffd6-42c5-b8d2-493071bc9e90 (shortlist C08, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 07 e 08 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Oggetto:** Chiarimento su rilascio, copertura, date e licenza del layer WFS MOSAICO 2024

Gentile Ufficio MOSAICO / Dipartimento per il Servizio Geologico d'Italia,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti gli stati amministrativi; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come produttore del layer MOSAICO per un chiarimento documentale su rilascio, copertura, date e licenza del WFS, senza richiesta di parere legale né di endorsement.

Esaminiamo il WFS `MOSAICO24:Procedimenti_anno_2024` (GeoJSON richiesto in `EPSG:32632`; 17.545 feature; 3.905 `Contaminato`, 2.641 `Potenzialmente contaminato`, 1.422 celle con data esatta `1970-01-01`; 17.543/17.545 comuni principali corrispondono a ISTAT 2026). Il documento MOSAICO 2024 indica il riferimento al 1° gennaio 2024; il Rapporto ISPRA 424/2025 parla di 38.556 procedure escludendo SIN e Sardegna, mentre il documento dataset riporta 38.695 procedimenti registrati e 17.545 visibili pubblicamente. Il viewer avverte che la copertura non è omogenea, completa o definitiva e indica scala massima 1:25.000. Il punto è un representative point reale o convenzionale (centroide del comune principale), il comune principale è quello al 1-1-2024 con fino a 2 comuni aggiuntivi, e l'ID nazionale incorpora i codici al momento dell'inserimento ed è immutabile. La nota legale ISPRA dichiara CC BY 4.0 salvo diverso e la Data Policy (Delibera 31/CA 2023 art. 7) richiama CC BY 4.0, ma il record CSW/WFS non contiene un campo licenza esplicito.

Vorremmo un chiarimento scritto su:

1. Qual è la data di rilascio/versione esatta del WFS `Procedimenti_anno_2024` e la copertura regionale? Esiste un campo release date o aggiornamenti oltre il 1° gennaio 2024?
2. Le 1.422 celle `1970-01-01` sono convenzionali anche nel WFS e vanno escluse dalla cronologia? Come distinguere data reale e convenzionale?
3. Qual è il ruolo del comune principale e dei fino a 2 comuni aggiuntivi, e come mostrare un procedimento senza attribuirlo all'intero territorio? Il representative point reale/convenzionale (centroide) può essere distinto nel pubblico?
4. La licenza site-wide ISPRA si applica al layer WFS privo di campo licenza? Qual è l'attribuzione esatta e possiamo mostrare metadati/aggregati in attesa di conferma?
5. Quali formulazioni pubbliche consigliate per presentare gli stati dei procedimenti senza implicare contaminazione confermata o prevalenza/rischio?

I dossier 07 e 08 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni su licenze, privacy e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C08 è il produttore/contatto metadati del layer MOSAICO e può chiarire rilascio, copertura, date, ruoli comunali e applicabilità del notice; C09 per conferma formale/licenza (Tier 1, #4/#8/#21).
- **Allegato suggerito:** dossier 07 e 08, solo su richiesta o dopo approvazione; nessun dato grezzo o geometria.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta. Per conferma formale della licenza sul notice coinvolgere C09 (URP/PEC `urp.isprambiente.it` / `urp.ispra@ispra.legalmail.it` / `aff_legali.ispra@ispra.legalmail.it`) solo con approvazione del titolare.
- **Caveat:** procedimento ≠ sito confermato; 38.695/17.545/38.556 e copertura non omogenea; `1970-01-01` convenzionale; punto rappresentativo non perimetro; licenza del layer non esplicita (site notice vs layer); nessun parere legale dagli agenti.
- **Ufficio vs persona:** ufficio C08; eventuale C09 solo per aspetti formali/licenza; nessun nominativo personale.
