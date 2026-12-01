## Novità 1.4.1

- **Uscite dedicate della scheda con firmware 5** (relè, "Uscita 1", "Uscita 2"…): ora vengono cercate dove il firmware 5 le tiene (terminali 1505–1509, nomi in un'altra tabella); prima comparivano solo con il firmware 4.
- `debug_read_terminals` e `debug_watch_terminals` arrivano fino al terminale 1599 (firmware 5).
- **Radio (solo Prime Native, firmware 4 e 5)**: per ogni rilevatore radio dei ricevitori BS200 il **campo radio** (0–7, come il "x/7" di Prime/STUDIO) e la **batteria** in %, su un nuovo dispositivo **Radio**. Letti ogni 5 minuti; compaiono da soli se la centrale ha rilevatori radio.
- **Terminali**: i terminali a cui sono associati rilevatori radio non hanno più il sensore in kΩ (non hanno una linea da misurare).
- Alla fine dell'installazione e nella prima schermata delle opzioni c'è un promemoria su come creare la plancia automatica, con le due righe da incollare.
- **Plancia automatica**: viene registrata appena Home Assistant carica l'integrazione, prima dei controlli sulla centrale; così si evita l'errore *"Timeout waiting for strategy element"* dopo un riavvio.
- **Plancia automatica, nuova vista Uscite**: tutte le uscite in ordine alfabetico (un tocco per accendere o spegnere) e le tapparelle (apri / chiudi / stop). Compare solo se la centrale ne ha; si può aggiungere anche a una plancia esistente con `custom:inim-uscite`.
- **Plancia automatica, nuova vista Termostati**: la temperatura di ogni termostato e il grafico delle ultime 24 ore. Compare solo se la centrale ha termostati (`custom:inim-termostati`).
- **Terminali con firmware 5**: la lettura delle resistenze ora trova soglie e bilanciamento anche sulle centrali con firmware 5.x (prima i sensori non venivano creati).
- Nuovo servizio di diagnostica **`inim_prime.debug_find_bytes`** (Native, solo lettura): cerca una sequenza di byte in un tratto di memoria della centrale. Indirizzo, lunghezza e sequenza (in esadecimale) si indicano nella chiamata; restituisce gli indirizzi dove la trova.

## Novità 1.4.0

> **🛡️ Nuova plancia automatica dell'allarme.** Crea una plancia vuota, apri l'*Editor di configurazione grezza* e incolla:
> ```yaml
> strategy:
>   type: custom:inim-prime
> ```
> Home Assistant costruisce da solo la vista **Allarme** e, se la lettura delle resistenze è attiva, la vista **Terminali**. Istruzioni passo passo nel [README](https://github.com/Skacco/inim-prime#plancia-automatica).

- **Plancia automatica**: con la strategia `custom:inim-prime` (vedi sopra) Home Assistant genera da solo la plancia dell'allarme e la tiene aggiornata quando cambiano zone, terminali o nomi (istruzioni nel README).
  - Vista **Allarme**: pannello con le modalità (quello con PIN, se configurato; lampeggia quando è inserito, se è installato card-mod), scenario attivo, tensione, zone escluse, memorie allarme, "Riattiva tutte le zone", zone aperte, tutte le zone, guasti, registro eventi.
  - Vista **Terminali**, solo se la lettura delle resistenze è attiva: tabella dei terminali non a riposo e una card per terminale, divise per centrale ed espansioni.
  - Le due viste si possono aggiungere anche a una plancia esistente (`custom:inim-allarme`, `custom:inim-terminali`).
- **Terminali (solo Prime Native)**: lettura in tempo reale della resistenza di ogni terminale cablato, sulla centrale e sulle espansioni: lo stesso valore del "Tempo reale" di Prime/STUDIO.
  - Si attiva da *Configura → Intervalli di scansione → "Intervallo lettura resistenze terminali"*: **consigliato 30000 ms**, 0 = disattivato (default), minimo 5000 ms.
  - Nuovo dispositivo **Terminali**: per ogni terminale un sensore in kΩ, con grafico storico, e un sensore diagnostico **Configurazione** con il tipo di bilanciamento.
  - Lo stato della linea (riposo, allarme, aperto, corto, taglio, sabotaggio) è ricavato dalle soglie e dal bilanciamento programmati nella centrale; per le zone doppie c'è lo stato di ciascuna delle due zone.
  - Bilanciamenti supportati: normalmente chiuso, doppio bilanciamento, zona doppia, zona doppia con EOL. Normalmente aperto e singolo bilanciamento risultano "sconosciuto".
  - Verificato su Prime120 firmware 4.07: su altri firmware, se la memoria della centrale non è quella attesa, i sensori non vengono creati e c'è un avviso nel log.
- **Card `inim-zone-gauge`**: la barra colorata di Prime/STUDIO per un terminale, con soglie, valore e stato; versione compatta con `compact: true`. La registra l'integrazione, non va aggiunta tra le risorse.

## Novità 1.3.2

- Fix Prime Native: in alcuni casi lo scenario attivo non veniva riportato correttamente.

## Novità 1.3.0

- Nuovo nome: Inim Prime & SmartLiving.
- Supporto alle centrali Inim SmartLiving con scheda SmartLAN.
- Prime Native: scenari e scenario attivo, registro eventi, guasti e tensione di alimentazione.
- Pannello allarme con scenari anche con solo Native.
- Intervalli di scansione: indicato da dove arriva ogni dato; minimo 1000 ms per scenari, guasti, eventi e GSM.
- Controllo della porta anche per la SmartLAN.
- Diagnostica: nascosto il nome dell'utente negli eventi.

## Novità 1.2.2

- Rimosse le azioni di debug che scrivono o mandano comandi alla centrale; quelle di lettura sono solo per amministratori.
- Diagnostica: nascosti numero di serie, webhook e chi inserisce o disinserisce.
- I nomi e gli ID delle entità modificati dall'utente non vengono più ripristinati all'avvio.

## Novità 1.2.1

- Corretta la configurazione Native sulle centrali con nomi mai programmati.
- Centrali con firmware 2.x: non vengono più lette zone inesistenti.

## Novità 1.2.0

- **Riavvio periodico della centrale**: con la connessione Native, l'integrazione chiude le sue connessioni (anche PrimeLAN, se configurata) per circa un secondo attorno al riavvio periodico della rete della centrale (ogni ~71,6 minuti), che così non fa più cadere le connessioni.
- **Manutenzione interna**: adeguamenti ai controlli di validazione di Home Assistant e HACS.
- **Pacchetto di installazione**: l'integrazione viene ora distribuita da HACS come pacchetto unico allegato alla release.
- **Zone doppie con firmware 4**: l'esclusione della seconda zona ora funziona anche con firmware 4.
- **Password di connessione rifiutata**: se la centrale non accetta la password della connessione Native, l'integrazione smette di riprovare e mostra un avviso in Riparazioni (ogni tentativo fa cadere le connessioni locali della centrale per una decina di secondi).
- **Cadute di connessione**: nuova azione «Cadute di connessione», che elenca le cadute registrate nello storico con ora di inizio e durata di ogni connessione; Native e PrimeLAN cadute insieme contano come una sola caduta.
- **Scarica diagnostica**: il download della diagnostica dell'integrazione dava errore; ora funziona e include anche le modalità del pannello allarme e gli scenari (senza PIN).
- **Controllo porta esposta**: verifica se la porta Native della centrale è raggiungibile da Internet. All'installazione è un'opzione del modulo, che in caso si ferma con un avviso; dopo, una voce di Configura che mostra il risultato.

## Novità 1.1.7

### Push in tempo reale (webhook)
- **Stato applicato subito**: quando la centrale segnala una zona aperta o chiusa, un'uscita accesa o spenta, un'area disinserita o in allarme, l'entità cambia all'istante con lo stato scritto nella riga, senza aspettare la lettura della centrale. Subito dopo l'integrazione rilegge comunque la centrale.
- **Impulsi brevi delle uscite**: un'uscita che resta accesa meno di un giro di polling ora viene vista, con le due righe «accesa» e «spenta».
- **Nuova riga per le uscite**: `?ev=output&id=<uscita>&state=1` (accesa) e `state=0` (spenta). Senza parametri aggiuntivi, `?ev=output` fa partire la sola rilettura.
- **Numeri da scrivere nelle righe**: ora si leggono negli attributi delle entità: `zone_id` sulla zona, `output_id` sull'uscita, `partition_id` sull'area.

## Novità 1.1.6

### Zone doppie con firmware 5
- **Nome della seconda zona**: sulle centrali con firmware 5 la seconda zona di un morsetto a zona doppia compariva senza nome (una riga chiamata solo «Zone»). Ora ha il nome impostato sulla centrale.
- **Numero di zona corretto**: la seconda zona viene ora identificata con il numero che usa il firmware 5, anche per le impostazioni.
- **Esclusione della seconda zona**: l'interruttore «Esclusione» della seconda zona tornava spento da solo e la zona non veniva esclusa. Ora esclusione e riattivazione funzionano.

## Novità 1.1.4

### Connessione più stabile
- **Niente più entità «non disponibili» per pochi secondi**: se la centrale smette di rispondere per un attimo, le entità mantengono l'ultimo stato per 30 secondi. Passato quel tempo la caduta viene segnalata come prima.
- **Riconnessione più rapida**: dopo una caduta l'integrazione riprova ogni secondo invece che ogni 5. Se la centrale non torna entro 30 secondi, i tentativi rallentano a uno ogni 5 secondi.
- **I comandi non vanno persi**: un comando dato mentre la centrale non è raggiungibile resta in attesa (fino a 15 secondi) e parte appena torna la connessione.
- **Doppio tocco ignorato**: se ripeti lo stesso comando mentre il primo è ancora in attesa, il secondo viene scartato. Un cancello non riceve due impulsi.
- **Cadute periodiche gestite**: la centrale chiude le connessioni locali per circa 11 secondi a intervalli fissi di ~71,6 minuti (2³² microsecondi), quando riavvia le proprie connessioni di rete. L'integrazione le assorbe senza effetti visibili.

### Sensori di connessione
- **Nuovi attributi diagnostici** su «Connessione Native» e «Connessione PrimeLAN»: `ultima_caduta` e `durata_ultima_caduta`.
- **Meno scritture nello storico**: l'attributo `ultimo_ok` si aggiorna al massimo una volta al minuto.

## Novità 1.1.3

### Pannello allarme
- **Stati puliti:** niente più rimbalzi tra «In attivazione», «Disattivo» e «In disattivazione» durante i comandi. Un comando che sta ancora terminando non interferisce più con quello successivo.
- **Disinserimento più rapido:** nuova voce **«➜ Tutte le aree disinserite»** per il comando Disattivato. Passa dal protocollo Native invece che da PrimeLAN (su una centrale di prova circa 2 secondi contro 4,5–6). È la scelta consigliata.
- **Inserimento più rapido:** la conferma arriva dalle aree, senza aspettare la rilettura dello scenario (su una centrale di prova da 6–8 a circa 5 secondi).
- Durante un comando il polling si sospende, così la conferma non resta in coda.
- Se la centrale rifiuta un inserimento (es. zona aperta), il pannello smette di mostrare «In attivazione» dopo 15 secondi.

### Avvio
- **Avvio e ricarica più rapidi:** i nomi delle uscite PrimeLAN vengono salvati e riletti in sottofondo (su una centrale di prova da circa 19 a 10 secondi).
- **Prima installazione:** la connessione aperta dal modulo di configurazione viene riusata, senza connettersi due volte di seguito.
- La schermata **Tapparelle** delle opzioni si apre subito anche dopo un riavvio.

### Configurazione
- **Riconfigura** chiede solo modalità e connessione e conserva tutte le altre opzioni (prima si potevano perdere PIN, webhook e tapparelle).
- Dopo una nuova installazione il **Registro eventi** viene creato correttamente.
- Log di debug con i tempi di connessione, avvio e comandi allarme.

## Novità 1.1.2

### Più reattiva
- **Disinserimento più rapido:** il pannello torna a «disinserito» subito, confermando dallo stato delle aree invece di aspettare qualche secondo.
- **Reload senza errore rosso:** alla ricarica dell'integrazione la connessione ritenta per ~30s prima di segnalare un problema (la centrale libera la connessione nativa con un po' di ritardo), così non compare più l'errore temporaneo.

## Novità 1.1.1

### Allarme
- Nuovo **pannello allarme con PIN** opzionale: una seconda entità che chiede il PIN **solo per disinserire** (l'inserimento resta libero), comoda per un tablet a parete. Quella originale, senza PIN, resta per il telefono.
- Testi della schermata allarme più chiari e nota sulle **zone autoescludibili** (con PrimeLAN lo scenario non parte se una zona autoescludibile è aperta → usa le aree).

### Push in tempo reale (nuovo, opzionale)
- La centrale può inviare gli eventi a Home Assistant via **webhook locale** (PrimeLAN → «Gestione Api Http in uscita»): le entità si aggiornano subito. Interruttore **«Accetta richieste non locali»** per i setup dietro reverse proxy.

## Novità 1.1.0

### Pannello allarme
- Pannello ad aree con la modalità Native: per ogni comando scegli la modalità di ciascuna area (Totale / Parziale / Istantaneo).
- Pannello ibrido con Native + PrimeLAN: ogni comando può usare uno scenario della centrale oppure aree personalizzate (es. Vacanza ad aree, gli altri a scenario).
- Attivazione uscite: un comando ad aree può anche attivare una o più uscite (es. chiusura persiane).
- Gli scenari si scelgono per nome, non più per numero.

### Opzioni ridisegnate
- Menù con sezioni separate: Parametri generali, Intervalli di scansione, Pannello allarme, Tapparelle (solo se la centrale ha moduli tapparella).
- Pannello allarme in una sola schermata: un gruppo per comando, con gli stessi nomi e ordine della card di Home Assistant.
- Un unico «Salva ed esci»: nulla viene scritto finché non salvi.
- Il primo setup chiede solo la connessione; il resto si regola dalle Opzioni.
- «Backend» ora si chiama «Modalità di integrazione» (si cambia da Riconfigura).

### Prestazioni
- Avvio molto più rapido: connessioni in parallelo e letture non essenziali spostate in background (su una centrale di prova da ~28 s a ~13 s).
- La schermata Tapparelle si apre subito (nomi dei moduli in memoria).

---
⭐ Se l'integrazione ti è utile, lascia una stella al [repository](https://github.com/Skacco/inim-prime): aiuta altri a trovarla.
