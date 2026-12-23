"""Window Widget - traduzioni. La chiave e' il testo italiano; seguono inglese, francese, spagnolo, tedesco."""
LANGS = [("it", "Italiano"), ("en", "English"), ("fr", "Français"), ("es", "Español"), ("de", "Deutsch")]
_now = "it"

DAYS = {
    "it": "lunedì martedì mercoledì giovedì venerdì sabato domenica",
    "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
    "fr": "lundi mardi mercredi jeudi vendredi samedi dimanche",
    "es": "lunes martes miércoles jueves viernes sábado domingo",
    "de": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag"}
MONTHS = {
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
    "en": "January February March April May June July August September October November December",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember"}

TEXTS = {
    # widget
    "Meteo": ("Weather", "Météo", "Tiempo", "Wetter"),
    "Batteria": ("Battery", "Batterie", "Batería", "Akku"),
    "CPU": ("CPU", "CPU", "CPU", "CPU"),
    "CPU e RAM": ("CPU and RAM", "CPU et RAM", "CPU y RAM", "CPU und RAM"),
    "Orologio": ("Clock", "Horloge", "Reloj", "Uhr"),
    "Calendario": ("Calendar", "Calendrier", "Calendario", "Kalender"),
    "Temperatura, vento, umidità e previsioni della tua città.": (
        "Temperature, wind, humidity and forecast for your city.",
        "Température, vent, humidité et prévisions pour votre ville.",
        "Temperatura, viento, humedad y previsión de tu ciudad.",
        "Temperatur, Wind, Feuchte und Vorhersage für deine Stadt."),
    "Carica del portatile, con una faccina che cambia umore.": (
        "Laptop charge, with a little face that changes mood.",
        "Charge du portable, avec un visage qui change d’humeur.",
        "Carga del portátil, con una carita que cambia de humor.",
        "Ladestand des Laptops, mit einem Gesicht je nach Laune."),
    "Quanto lavora il processore, con il grafico dell'ultimo minuto.": (
        "How hard the processor works, with a last-minute graph.",
        "Activité du processeur, avec le graphique de la dernière minute.",
        "Cuánto trabaja el procesador, con el gráfico del último minuto.",
        "Auslastung des Prozessors, mit Verlauf der letzten Minute."),
    "Processore e memoria uno accanto all'altra, in due anelli.": (
        "Processor and memory side by side, in two rings.",
        "Processeur et mémoire côte à côte, en deux anneaux.",
        "Procesador y memoria juntos, en dos anillos.",
        "Prozessor und Speicher nebeneinander, in zwei Ringen."),
    "L'ora esatta, digitale o con le lancette.": (
        "The exact time, digital or with hands.",
        "L’heure exacte, numérique ou à aiguilles.",
        "La hora exacta, digital o con agujas.",
        "Die genaue Uhrzeit, digital oder mit Zeigern."),
    "Il mese intero con il giorno di oggi in evidenza.": (
        "The whole month, with today highlighted.",
        "Le mois entier, avec le jour actuel en évidence.",
        "El mes entero, con el día de hoy destacado.",
        "Der ganze Monat, der heutige Tag hervorgehoben."),
    # parole di ricerca
    "tempo temperatura previsioni pioggia sole neve gradi città vento umidità": (
        "temperature forecast rain sun snow degrees city wind humidity",
        "temps température prévisions pluie soleil neige degrés ville vent humidité",
        "temperatura clima previsión lluvia sol nieve grados ciudad viento humedad",
        "temperatur vorhersage regen sonne schnee grad stadt wind feuchte"),
    "carica percentuale portatile alimentazione corrente faccina": (
        "charge percent laptop power face", "charge pourcentage portable alimentation visage",
        "carga porcentaje portátil corriente carita", "ladung prozent laptop strom gesicht"),
    "processore prestazioni uso grafico velocità": (
        "processor performance usage graph speed", "processeur performances utilisation graphique vitesse",
        "procesador rendimiento uso gráfico velocidad", "prozessor leistung auslastung grafik tempo"),
    "processore memoria prestazioni uso anelli gigabyte": (
        "processor memory performance usage rings gigabyte", "processeur mémoire performances utilisation anneaux",
        "procesador memoria rendimiento uso anillos", "prozessor speicher leistung auslastung ringe"),
    "ora ore minuti secondi tempo analogico digitale lancette data": (
        "time hour minutes seconds analog digital hands date", "heure minutes secondes analogique numérique aiguilles date",
        "hora minutos segundos analógico digital agujas fecha", "zeit stunde minuten sekunden analog digital zeiger datum"),
    "mese giorno data settimana oggi anno": (
        "month day date week today year", "mois jour date semaine aujourd'hui année",
        "mes día fecha semana hoy año", "monat tag datum woche heute jahr"),
    # opzioni
    "Temperatura": ("Temperature", "Température", "Temperatura", "Temperatur"),
    "Mostra i prossimi giorni": ("Show the next days", "Afficher les prochains jours", "Mostrar los próximos días", "Nächste Tage anzeigen"),
    "Mostra la faccina": ("Show the face", "Afficher le visage", "Mostrar la carita", "Gesicht anzeigen"),
    "Mostra il tempo rimasto": ("Show time left", "Afficher le temps restant", "Mostrar el tiempo restante", "Restzeit anzeigen"),
    "Mostra il grafico": ("Show the graph", "Afficher le graphique", "Mostrar el gráfico", "Verlauf anzeigen"),
    "Mostra i GB di RAM usati": ("Show used RAM in GB", "Afficher la RAM utilisée en Go", "Mostrar los GB de RAM usados", "Belegten RAM in GB anzeigen"),
    "Aspetto": ("Look", "Apparence", "Aspecto", "Aussehen"),
    "Digitale": ("Digital", "Numérique", "Digital", "Digital"),
    "Lancette": ("Hands", "Aiguilles", "Agujas", "Zeiger"),
    "Mostra i secondi": ("Show seconds", "Afficher les secondes", "Mostrar los segundos", "Sekunden anzeigen"),
    "Formato 24 ore": ("24-hour format", "Format 24 heures", "Formato de 24 horas", "24-Stunden-Format"),
    "Mostra la data": ("Show the date", "Afficher la date", "Mostrar la fecha", "Datum anzeigen"),
    "La settimana inizia di": ("Week starts on", "La semaine commence le", "La semana empieza en", "Woche beginnt am"),
    "Lunedì": ("Monday", "Lundi", "Lunes", "Montag"),
    "Domenica": ("Sunday", "Dimanche", "Domingo", "Sonntag"),
    "Dimensione": ("Size", "Taille", "Tamaño", "Größe"),
    "Piccolo": ("Small", "Petit", "Pequeño", "Klein"),
    "Medio": ("Medium", "Moyen", "Mediano", "Mittel"),
    "Grande": ("Large", "Grand", "Grande", "Groß"),
    "Colore": ("Color", "Couleur", "Color", "Farbe"),
    "Opacità dello sfondo": ("Background opacity", "Opacité du fond", "Opacidad del fondo", "Deckkraft des Hintergrunds"),
    # testi dentro i widget
    "La tua città": ("Your city", "Votre ville", "Tu ciudad", "Deine Stadt"),
    "Nessuna connessione, riprovo tra poco": ("No connection, retrying soon", "Pas de connexion, nouvel essai bientôt", "Sin conexión, reintento en breve", "Keine Verbindung, neuer Versuch folgt"),
    "Carico il meteo…": ("Loading weather…", "Chargement de la météo…", "Cargando el tiempo…", "Wetter wird geladen…"),
    "Dati delle": ("Data from", "Données de", "Datos de las", "Daten von"),
    "vento": ("wind", "vent", "viento", "Wind"),
    "umidità": ("humidity", "humidité", "humedad", "Feuchte"),
    "Sereno": ("Clear", "Dégagé", "Despejado", "Klar"),
    "Quasi sereno": ("Mostly clear", "Plutôt dégagé", "Casi despejado", "Meist klar"),
    "Poco nuvoloso": ("Partly cloudy", "Peu nuageux", "Algo nublado", "Leicht bewölkt"),
    "Coperto": ("Overcast", "Couvert", "Cubierto", "Bedeckt"),
    "Nebbia": ("Fog", "Brouillard", "Niebla", "Nebel"),
    "Pioggia gelata": ("Freezing rain", "Pluie verglaçante", "Lluvia helada", "Eisregen"),
    "Pioviggine": ("Drizzle", "Bruine", "Llovizna", "Nieselregen"),
    "Pioggia debole": ("Light rain", "Pluie faible", "Lluvia débil", "Leichter Regen"),
    "Pioggia": ("Rain", "Pluie", "Lluvia", "Regen"),
    "Pioggia forte": ("Heavy rain", "Forte pluie", "Lluvia fuerte", "Starkregen"),
    "Neve": ("Snow", "Neige", "Nieve", "Schnee"),
    "Temporale": ("Thunderstorm", "Orage", "Tormenta", "Gewitter"),
    "Nuvoloso": ("Cloudy", "Nuageux", "Nublado", "Bewölkt"),
    "Nessuna batteria": ("No battery", "Pas de batterie", "Sin batería", "Kein Akku"),
    "PC fisso": ("Desktop PC", "PC fixe", "PC de sobremesa", "Desktop-PC"),
    "In carica": ("Charging", "En charge", "Cargando", "Wird geladen"),
    "Carica completa": ("Fully charged", "Chargée", "Carga completa", "Voll geladen"),
    "Collega il caricatore": ("Plug in the charger", "Branchez le chargeur", "Conecta el cargador", "Ladegerät anschließen"),
    "A batteria": ("On battery", "Sur batterie", "Con batería", "Akkubetrieb"),
    "Restano": ("Left:", "Reste", "Quedan", "Noch"),
    "processore": ("processor", "processeur", "procesador", "Prozessor"),
    "di": ("of", "sur", "de", "von"),
    # benvenuto
    "Benvenuto su Window Widget": ("Welcome to Window Widget", "Bienvenue sur Window Widget", "Bienvenido a Window Widget", "Willkommen bei Window Widget"),
    "Riporta i widget sul desktop di Windows: piccoli riquadri sempre aggiornati, da mettere dove vuoi.": (
        "Brings widgets back to the Windows desktop: small tiles, always up to date, placed wherever you like.",
        "Ramène les widgets sur le bureau Windows : de petites tuiles toujours à jour, à placer où vous voulez.",
        "Devuelve los widgets al escritorio de Windows: pequeños recuadros siempre al día, donde tú quieras.",
        "Bringt Widgets zurück auf den Windows-Desktop: kleine Kacheln, immer aktuell, platziert wo du willst."),
    "I widget disponibili": ("Available widgets", "Les widgets disponibles", "Widgets disponibles", "Verfügbare Widgets"),
    "Come funziona": ("How it works", "Comment ça marche", "Cómo funciona", "So funktioniert es"),
    "Aggiungi": ("Add", "Ajouter", "Añadir", "Hinzufügen"),
    "Nella galleria premi «Aggiungi al desktop» sotto il widget che ti piace.": (
        "In the gallery, press “Add to desktop” under the widget you like.",
        "Dans la galerie, appuyez sur « Ajouter au bureau » sous le widget choisi.",
        "En la galería, pulsa «Añadir al escritorio» debajo del widget que te guste.",
        "Drücke in der Galerie unter dem Widget auf „Zum Desktop hinzufügen“."),
    "Sposta": ("Move", "Déplacer", "Mover", "Verschieben"),
    "Trascinalo con il mouse: resta dove lo lasci, anche dopo un riavvio.": (
        "Drag it with the mouse: it stays where you leave it, even after a restart.",
        "Faites-le glisser : il reste où vous le laissez, même après un redémarrage.",
        "Arrástralo con el ratón: se queda donde lo dejes, incluso al reiniciar.",
        "Zieh es mit der Maus: Es bleibt, wo du es ablegst, auch nach einem Neustart."),
    "Modifica": ("Edit", "Modifier", "Editar", "Bearbeiten"),
    "Clic destro sul widget, oppure sull'icona vicino all'orologio, e scegli «Modifica».": (
        "Right-click the widget, or the icon near the clock, and choose “Edit”.",
        "Clic droit sur le widget, ou sur l’icône près de l’horloge, puis « Modifier ».",
        "Clic derecho en el widget, o en el icono junto al reloj, y elige «Editar».",
        "Rechtsklick auf das Widget oder das Symbol neben der Uhr, dann „Bearbeiten“."),
    "Sempre attivo": ("Always on", "Toujours actif", "Siempre activo", "Immer aktiv"),
    "Parte da solo con Windows. Puoi disattivarlo nelle impostazioni.": (
        "Starts with Windows by itself. You can turn this off in settings.",
        "Démarre tout seul avec Windows. Désactivable dans les paramètres.",
        "Se inicia solo con Windows. Puedes desactivarlo en los ajustes.",
        "Startet von selbst mit Windows. In den Einstellungen abschaltbar."),
    "Continua": ("Continue", "Continuer", "Continuar", "Weiter"),
    # finestra
    "Galleria": ("Gallery", "Galerie", "Galería", "Galerie"),
    "I miei widget": ("My widgets", "Mes widgets", "Mis widgets", "Meine Widgets"),
    "Impostazioni": ("Settings", "Paramètres", "Ajustes", "Einstellungen"),
    "Cerca un widget": ("Search widgets", "Rechercher un widget", "Buscar un widget", "Widget suchen"),
    "Nessun widget trovato": ("No widgets found", "Aucun widget trouvé", "No se encontraron widgets", "Keine Widgets gefunden"),
    "Aggiungi al desktop": ("Add to desktop", "Ajouter au bureau", "Añadir al escritorio", "Zum Desktop hinzufügen"),
    "Aggiunto": ("Added", "Ajouté", "Añadido", "Hinzugefügt"),
    "Non hai ancora widget sul desktop": ("No widgets on your desktop yet", "Aucun widget sur le bureau", "Aún no tienes widgets en el escritorio", "Noch keine Widgets auf dem Desktop"),
    "Apri la galleria": ("Open the gallery", "Ouvrir la galerie", "Abrir la galería", "Galerie öffnen"),
    "Rimuovi": ("Remove", "Supprimer", "Quitar", "Entfernen"),
    "Avvia con Windows": ("Start with Windows", "Démarrer avec Windows", "Iniciar con Windows", "Mit Windows starten"),
    "I widget tornano da soli quando accendi il PC.": (
        "Widgets come back on their own when you turn on the PC.", "Les widgets reviennent seuls à l’allumage du PC.",
        "Los widgets vuelven solos al encender el PC.", "Widgets erscheinen beim Einschalten des PCs von selbst."),
    "Blocca le posizioni": ("Lock positions", "Verrouiller les positions", "Bloquear las posiciones", "Positionen sperren"),
    "Evita di spostare un widget per sbaglio.": (
        "Avoids moving a widget by mistake.", "Évite de déplacer un widget par erreur.",
        "Evita mover un widget sin querer.", "Verhindert versehentliches Verschieben."),
    "Schermata di benvenuto": ("Welcome screen", "Écran de bienvenue", "Pantalla de bienvenida", "Willkommensbildschirm"),
    "Rivedi la spiegazione iniziale.": ("See the introduction again.", "Revoir la présentation.", "Vuelve a ver la introducción.", "Die Einführung erneut ansehen."),
    "Apri": ("Open", "Ouvrir", "Abrir", "Öffnen"),
    "Dati meteo di Open-Meteo.com": ("Weather data by Open-Meteo.com", "Données météo par Open-Meteo.com", "Datos meteorológicos de Open-Meteo.com", "Wetterdaten von Open-Meteo.com"),
    # citta' e modifica
    "In quale città sei?": ("Which city are you in?", "Dans quelle ville êtes-vous ?", "¿En qué ciudad estás?", "In welcher Stadt bist du?"),
    "Scrivi il nome della città": ("Type the city name", "Saisissez le nom de la ville", "Escribe el nombre de la ciudad", "Name der Stadt eingeben"),
    "Città": ("City", "Ville", "Ciudad", "Stadt"),
    "Cerco…": ("Searching…", "Recherche…", "Buscando…", "Suche…"),
    "Nessuna città con questo nome": ("No city with this name", "Aucune ville de ce nom", "Ninguna ciudad con ese nombre", "Keine Stadt mit diesem Namen"),
    "Connessione assente. Controlla internet e riprova.": (
        "No connection. Check your internet and try again.", "Pas de connexion. Vérifiez internet et réessayez.",
        "Sin conexión. Revisa internet e inténtalo de nuevo.", "Keine Verbindung. Prüfe das Internet und versuche es erneut."),
    "Annulla": ("Cancel", "Annuler", "Cancelar", "Abbrechen"),
    "Fatto": ("Done", "Terminé", "Listo", "Fertig"),
    # menu
    "Apri Window Widget": ("Open Window Widget", "Ouvrir Window Widget", "Abrir Window Widget", "Window Widget öffnen"),
    "Modifica widget": ("Edit widget", "Modifier un widget", "Editar widget", "Widget bearbeiten"),
    "Nessun widget": ("No widgets", "Aucun widget", "Ningún widget", "Keine Widgets"),
    "Esci": ("Quit", "Quitter", "Salir", "Beenden"),
    "Window Widget resta attivo qui, vicino all'orologio.": (
        "Window Widget keeps running here, near the clock.", "Window Widget reste actif ici, près de l’horloge.",
        "Window Widget sigue activo aquí, junto al reloj.", "Window Widget läuft hier neben der Uhr weiter."),
}


def set_lang(code):
    global _now
    _now = code if code in dict(LANGS) else "it"


def lang():
    return _now


def T(s):
    i = [c for c, _ in LANGS].index(_now)
    return s if i == 0 else TEXTS[s][i - 1] if s in TEXTS else s


def day(i): return DAYS[_now].split()[i]
def month(i): return MONTHS[_now].split()[i]
