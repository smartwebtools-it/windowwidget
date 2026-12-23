# Window Widget

Riporta i widget sul desktop di Windows: meteo, batteria, CPU, CPU e RAM, orologio e calendario.
Un progetto di [Smart Web Tools](https://smartwebtools.dev).

**[Scarica WindowWidget.exe](../../releases/latest/download/WindowWidget.exe)** (Windows 10 e 11, 64 bit)

- **Aggiungi**: nella galleria premi «Aggiungi al desktop» sotto il widget che ti piace.
- **Sposta**: trascina il widget con il mouse.
- **Modifica**: clic destro sul widget, oppure sull'icona vicino all'orologio.
- **Lingue**: italiano, inglese, francese, spagnolo e tedesco, da «Language» in alto a destra.

Il programma non è firmato, quindi Windows può mostrare un avviso alla prima apertura.

## Privacy
Le impostazioni restano sul PC, in `%APPDATA%\WindowWidget`. L'unico collegamento a internet è per il meteo:
il nome della città cercata e le sue coordinate vengono inviati a [Open-Meteo](https://open-meteo.com).

## Creare l'exe
Scheda **Actions**, poi **Crea WindowWidget.exe**, poi **Run workflow**. Il file compare nelle Release.

Realizzato con Python, [Qt for Python](https://doc.qt.io/qtforpython-6/) (LGPL) e psutil.
Dati meteo di Open-Meteo.com (CC BY 4.0).
