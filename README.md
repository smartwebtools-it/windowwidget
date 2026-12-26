# Window Widget

Riporta i widget sul desktop di Windows: meteo, orologio, calendario, note, timer, cornice di foto, musica, mixer volume, app rapide, appunti, batterie dei dispositivi, CPU, CPU e RAM, rete, dischi e batteria.
Un progetto di [Smart Web Tools](https://smartwebtools.dev).

**[Scarica WindowWidget.exe](../../releases/latest/download/WindowWidget.exe)** (Windows 10 e 11, 64 bit)

Apri il file scaricato e premi **Installa**: il programma va nella cartella dei programmi (`%LOCALAPPDATA%\Programs\Window Widget`), si apre da solo e parte con Windows.
Poi puoi cancellare il file scaricato: i widget continuano a funzionare.

- **Aggiungi**: nella galleria premi «Aggiungi al desktop» sotto il widget che ti piace.
- **Sposta**: trascina il widget con il mouse.
- **Personalizza**: clic destro sul widget, poi «Impostazioni widget».
- **Lingue**: italiano, inglese, francese, spagnolo e tedesco, da «Language» in alto a destra.

Il programma non è firmato, quindi Windows può mostrare un avviso alla prima apertura.

## Disinstallare
Da Windows: Impostazioni, App, App installate, Window Widget, Disinstalla. Oppure dalle impostazioni del programma.

## Privacy
Le impostazioni restano sul PC, in `%APPDATA%\WindowWidget`. Il programma si collega a internet solo per due cose:
il meteo (la città cercata e le sue coordinate vanno a [Open-Meteo](https://open-meteo.com)) e il controllo degli aggiornamenti su GitHub, una volta al giorno.
Note, foto, musica e volumi non escono mai dal PC. Gli appunti copiati restano solo in memoria: spariscono chiudendo il programma.

## Creare l'exe
Scheda **Actions**, poi **Crea WindowWidget.exe**, poi **Run workflow**. Il programma viene provato e, se tutto va bene, compare nelle Release.
Le immagini dell'ultima prova sono nel ramo `prove`.

Realizzato con Python, [Qt for Python](https://doc.qt.io/qtforpython-6/) (LGPL), psutil, pycaw e PyWinRT.
Dati meteo di Open-Meteo.com (CC BY 4.0).
