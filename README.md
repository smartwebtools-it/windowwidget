# Window Widget

Riporta i widget sul desktop di Windows: meteo, orologio, fusi orari, calendario, sole e luna, note, promemoria, timer, accadde oggi, contatori di caffè e acqua, stress, cornice di foto, musica, mixer volume, app rapide, appunti, batterie dei dispositivi, CPU, CPU e RAM, rete, dischi e batteria.
Un progetto di [Smart Web Tools](https://smartwebtools.dev).

**[Scarica WindowWidget.exe](../../releases/latest/download/WindowWidget.exe)** (Windows 10 e 11, 64 bit)

Apri il file scaricato e premi **Installa**: il programma va nella cartella dei programmi (`%LOCALAPPDATA%\Programs\Window Widget`), si apre da solo e parte con Windows.
Poi puoi cancellare il file scaricato: i widget continuano a funzionare.

- **Aggiungi**: nella galleria premi «Aggiungi al desktop» sotto il widget che ti piace.
- **Widget Store**: altri widget da scaricare solo se ti servono (Pacchi in arrivo, Animaletti, Pianta, Finestra sul mondo, Agenda, La tua squadra, Ultime notizie, Convertitore, Occhi, Sta funzionando?, Tempo al PC, Gmail, Cartella, Monitor PC). Sono nel repository [windowwidget-store](https://github.com/smartwebtools-it/windowwidget-store).
- **Sposta**: trascina il widget con il mouse.
- **Personalizza**: clic destro sul widget, poi «Impostazioni widget».
- **Aggiornamenti automatici**: se li attivi nelle impostazioni, a ogni accensione del PC si aggiornano il programma e i widget dello Store.
- **Lingue**: italiano, inglese, francese, spagnolo e tedesco, da «Language» in alto a destra.

Il programma non è firmato, quindi Windows può mostrare un avviso alla prima apertura.

## Disinstallare
Da Windows: Impostazioni, App, App installate, Window Widget, Disinstalla. Oppure dalle impostazioni del programma.

## Privacy
Le impostazioni restano sul PC, in `%APPDATA%\WindowWidget`. Il programma si collega a internet solo per queste cose:
l'elenco e i widget del Widget Store su GitHub, il meteo e la ricerca delle città (il nome cercato e le coordinate vanno a [Open-Meteo](https://open-meteo.com)), i fatti di «Accadde oggi» da Wikipedia e il controllo degli aggiornamenti su GitHub.
I widget dello Store si collegano solo se li scarichi e li metti sul desktop: Gmail e Pacchi in arrivo direttamente a Google (la password per le app resta sul PC, cifrata da Windows), Agenda al tuo calendario (anche il suo indirizzo resta cifrato sul PC), La tua squadra a ESPN, Ultime notizie al sito del giornale, Convertitore a frankfurter.dev, Finestra sul mondo alle webcam di enti pubblici, «Sta funzionando?» ai servizi che controlla.
Stress e Occhi guardano solo la posizione del cursore, sul momento: non la salvano e non la mandano a nessuno.
Note, promemoria, foto, musica e volumi non escono mai dal PC. Se lo attivi tu, dopo un promemoria in priorità il microfono ascolta per 8 secondi la parola «rimanda»: il riconoscimento avviene sul PC. Gli appunti copiati restano solo in memoria: spariscono chiudendo il programma.

## Creare l'exe
Scheda **Actions**, poi **Crea WindowWidget.exe**, poi **Run workflow**. Il programma viene provato; con la casella «Pubblica» attiva, se tutto va bene, compare nelle Release.
Le immagini dell'ultima prova sono nel ramo `prove`.

Realizzato con Python, [Qt for Python](https://doc.qt.io/qtforpython-6/) (LGPL), psutil, pycaw e PyWinRT.
Dati meteo di Open-Meteo.com (CC BY 4.0). Testi di «Accadde oggi» da Wikipedia (CC BY-SA 4.0).
