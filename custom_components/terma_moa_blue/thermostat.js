// Terma MOA Blue • native HA module, no external scripts or network requests.
const tag = "terma-moa-thermostat";
const idsOf = c => [...new Set((Array.isArray(c.heaters) ? c.heaters : []).filter(id => typeof id === "string" && id.startsWith("climate.")))];
const clamp = (n, low, high) => Math.min(high, Math.max(low, n));
// Keep the card self-contained so a dashboard works without extra resource URLs.
const messages = {
  "en": {
    "title": "Thermostat",
    "description": "Control one or more Terma MOA Blue heating elements with a single thermostat.",
    "name": "Card name",
    "first": "Add a heater in the Terma MOA Blue integration first.",
    "noSensor": "No sensor · manual only",
    "editorHint": "Turn control off before changing heaters or removing the card. Saving the card does not start heating.",
    "empty": "Select heaters and an optional room sensor in the card editor.",
    "settings": "Settings",
    "element": "Element temperature",
    "lower": "Lower temperature",
    "raise": "Raise temperature",
    "stop": "Off",
    "auto": "Auto",
    "manualHint": "Manual mode maintains element temperature independently of the room sensor. Turn off heating before removing the card.",
    "room": "Room {value}",
    "legend": "Room target · Elements {value}",
    "threshold": "Auto starts below {on} °C and stops at {off} °C.",
    "updating": "Updating",
    "partial": "Partial",
    "unknown": "Unknown",
    "ready": "Ready",
    "check": "Command unconfirmed. Check heaters.",
    "stopped": "Control stopped due to a heater error.",
    "stale": "Sensor missing or reading over 30 minutes old. Enable Auto again after recovery.",
    "external": "Switched on outside the thermostat.",
    "unconfirmed": "Unconfirmed",
    "offline": "Offline",
    "failed": "Command failed.",
    "heaters": "Heating elements",
    "sensor": "Room sensor",
    "hysteresis": "Hysteresis",
    "target": "Element target",
    "on": "On",
    "off": "Off",
    "manual": "Manual",
    "error_invalid_request": "Check the thermostat settings and temperature limits.",
    "error_invalid_temperature": "Invalid temperature.",
    "error_access_denied": "You do not have permission to control these heaters or read the sensor.",
    "error_starting": "Home Assistant is starting. Try again shortly.",
    "error_group_conflict": "Another group is active. Turn off the original group first.",
    "error_active_settings": "Use the active thermostat to adjust settings.",
    "error_check_group": "Check the active group and its sensor.",
    "error_full_group": "Turn off the entire original group.",
    "error_select_elements": "Select Terma element temperature entities.",
    "error_unavailable": "A heater is unavailable.",
    "error_wait_off": "Wait for power-off confirmation.",
    "error_select_sensor": "Select an available temperature sensor.",
    "error_changed": "A heater changed during setup. Check your selection.",
    "entities": {
      "room_climate": "Room Temperature",
      "element_climate": "Element Temperature",
      "current_room_temperature": "Current Room Temperature",
      "target_room_temperature": "Target Room Temperature",
      "current_element_temperature": "Current Element Temperature",
      "target_element_temperature": "Target Element Temperature",
      "operating_mode": "Operating Mode"
    },
    "heaterName": "Heater name (optional)"
  },
  "cs": {
    "title": "Termostat",
    "description": "Ovládejte jednu nebo více topných tyčí Terma MOA Blue jedním termostatem.",
    "name": "Název karty",
    "first": "Nejprve přidejte tyč přes integraci Terma MOA Blue.",
    "noSensor": "Bez čidla · jen ruční ovládání",
    "editorHint": "Před změnou tyčí nebo odebráním karty vypněte regulaci. Uložení karty topení nespouští.",
    "empty": "V editoru karty vyberte topné tyče a případně čidlo místnosti.",
    "settings": "Nastavení",
    "element": "Teplota tyčí",
    "lower": "Snížit teplotu",
    "raise": "Zvýšit teplotu",
    "stop": "Vypnout",
    "auto": "Auto",
    "manualHint": "Ruční režim udržuje teplotu tyčí nezávisle na čidle místnosti. Před odebráním karty vypněte topení.",
    "room": "V místnosti {value}",
    "legend": "Cíl místnosti · Tyče {value}",
    "threshold": "Auto zapne pod {on} °C a vypne při {off} °C.",
    "updating": "Odesílám",
    "partial": "Část zapnuta",
    "unknown": "Neznámý stav",
    "ready": "Připraveno",
    "check": "Povel nebyl potvrzen. Zkontrolujte tyče.",
    "stopped": "Regulace se zastavila kvůli chybě tyče.",
    "stale": "Čidlo chybí nebo je údaj starší než 30 minut. Po obnovení znovu zapněte Auto.",
    "external": "Zapnuto mimo termostat.",
    "unconfirmed": "Nepotvrzeno",
    "offline": "Nedostupná",
    "failed": "Povel se nezdařil.",
    "heaters": "Topné tyče",
    "sensor": "Pokojové čidlo",
    "hysteresis": "Hystereze",
    "target": "Cílová teplota tyčí",
    "on": "Zapnuto",
    "off": "Vypnuto",
    "manual": "Ručně",
    "error_invalid_request": "Zkontrolujte nastavení termostatu a rozsah teplot.",
    "error_invalid_temperature": "Neplatná teplota.",
    "error_access_denied": "Nemáte oprávnění ovládat tyče nebo číst údaje čidla.",
    "error_starting": "Home Assistant se spouští. Zkuste to za chvíli.",
    "error_group_conflict": "Je aktivní jiná skupina. Nejprve vypněte původní skupinu.",
    "error_active_settings": "Nastavení změňte v aktivním termostatu.",
    "error_check_group": "Zkontrolujte aktivní skupinu a její čidlo.",
    "error_full_group": "Vypněte celou původní skupinu.",
    "error_select_elements": "Vyberte entity teploty topných tyčí Terma.",
    "error_unavailable": "Některá tyč není dostupná.",
    "error_wait_off": "Počkejte na potvrzení vypnutí.",
    "error_select_sensor": "Vyberte dostupné čidlo teploty.",
    "error_changed": "Během nastavení se změnila tyč. Zkontrolujte výběr.",
    "entities": {
      "room_climate": "Pokojová teplota",
      "element_climate": "Teplota topné tyče",
      "current_room_temperature": "Aktuální pokojová teplota",
      "target_room_temperature": "Cílová pokojová teplota",
      "current_element_temperature": "Aktuální teplota topné tyče",
      "target_element_temperature": "Cílová teplota topné tyče",
      "operating_mode": "Provozní režim"
    },
    "heaterName": "Název tyče (volitelné)"
  },
  "sk": {
    "title": "Termostat",
    "description": "Ovládajte jednu alebo viac vykurovacích tyčí Terma MOA Blue jedným termostatom.",
    "name": "Názov karty",
    "first": "Najprv pridajte tyč cez integráciu Terma MOA Blue.",
    "noSensor": "Bez snímača · iba ručné ovládanie",
    "editorHint": "Pred zmenou tyčí alebo odstránením karty vypnite reguláciu. Uloženie karty nespustí kúrenie.",
    "empty": "V editore karty vyberte vykurovacie tyče a prípadne izbový snímač.",
    "settings": "Nastavenia",
    "element": "Teplota tyčí",
    "lower": "Znížiť teplotu",
    "raise": "Zvýšiť teplotu",
    "stop": "Vypnúť",
    "auto": "Auto",
    "manualHint": "Ručný režim udržuje teplotu tyčí nezávisle od izbového snímača. Pred odstránením karty vypnite kúrenie.",
    "room": "V miestnosti {value}",
    "legend": "Cieľ miestnosti · Tyče {value}",
    "threshold": "Auto zapne pod {on} °C a vypne pri {off} °C.",
    "updating": "Odosielam",
    "partial": "Časť zapnutá",
    "unknown": "Neznámy stav",
    "ready": "Pripravené",
    "check": "Povel nebol potvrdený. Skontrolujte tyče.",
    "stopped": "Regulácia sa zastavila pre chybu tyče.",
    "stale": "Snímač chýba alebo je údaj starší ako 30 minút. Po obnovení znova zapnite Auto.",
    "external": "Zapnuté mimo termostatu.",
    "unconfirmed": "Nepotvrdené",
    "offline": "Nedostupná",
    "failed": "Povel zlyhal.",
    "heaters": "Vykurovacie tyče",
    "sensor": "Izbový snímač",
    "hysteresis": "Hysterézia",
    "target": "Cieľová teplota tyčí",
    "on": "Zapnuté",
    "off": "Vypnuté",
    "manual": "Ručne",
    "error_invalid_request": "Skontrolujte nastavenia termostatu a rozsah teplôt.",
    "error_invalid_temperature": "Neplatná teplota.",
    "error_access_denied": "Nemáte oprávnenie ovládať tyče alebo čítať údaje snímača.",
    "error_starting": "Home Assistant sa spúšťa. Skúste to o chvíľu.",
    "error_group_conflict": "Je aktívna iná skupina. Najprv vypnite pôvodnú skupinu.",
    "error_active_settings": "Nastavenia zmeňte v aktívnom termostate.",
    "error_check_group": "Skontrolujte aktívnu skupinu a jej snímač.",
    "error_full_group": "Vypnite celú pôvodnú skupinu.",
    "error_select_elements": "Vyberte entity teploty vykurovacích tyčí Terma.",
    "error_unavailable": "Niektorá tyč nie je dostupná.",
    "error_wait_off": "Počkajte na potvrdenie vypnutia.",
    "error_select_sensor": "Vyberte dostupný snímač teploty.",
    "error_changed": "Počas nastavovania sa zmenila tyč. Skontrolujte výber.",
    "entities": {
      "room_climate": "Izbová teplota",
      "element_climate": "Teplota vykurovacej tyče",
      "current_room_temperature": "Aktuálna izbová teplota",
      "target_room_temperature": "Cieľová izbová teplota",
      "current_element_temperature": "Aktuálna teplota vykurovacej tyče",
      "target_element_temperature": "Cieľová teplota vykurovacej tyče",
      "operating_mode": "Prevádzkový režim"
    },
    "heaterName": "Názov tyče (voliteľné)"
  },
  "pl": {
    "title": "Termostat",
    "description": "Steruj jedną lub kilkoma grzałkami Terma MOA Blue za pomocą jednego termostatu.",
    "name": "Nazwa karty",
    "first": "Najpierw dodaj grzałkę w integracji Terma MOA Blue.",
    "noSensor": "Bez czujnika · tylko ręcznie",
    "editorHint": "Przed zmianą grzałek lub usunięciem karty wyłącz regulację. Zapisanie karty nie uruchamia ogrzewania.",
    "empty": "W edytorze karty wybierz grzałki i opcjonalnie czujnik pokojowy.",
    "settings": "Ustawienia",
    "element": "Temperatura grzałek",
    "lower": "Obniż temperaturę",
    "raise": "Podnieś temperaturę",
    "stop": "Wyłącz",
    "auto": "Auto",
    "manualHint": "Tryb ręczny utrzymuje temperaturę grzałek niezależnie od czujnika pokojowego. Wyłącz ogrzewanie przed usunięciem karty.",
    "room": "W pokoju {value}",
    "legend": "Cel w pokoju · Grzałki {value}",
    "threshold": "Auto włącza ogrzewanie poniżej {on} °C i wyłącza przy {off} °C.",
    "updating": "Wysyłanie",
    "partial": "Częściowo",
    "unknown": "Stan nieznany",
    "ready": "Gotowy",
    "check": "Brak potwierdzenia polecenia. Sprawdź grzałki.",
    "stopped": "Regulacja zatrzymana z powodu błędu grzałki.",
    "stale": "Brak czujnika lub odczyt ma ponad 30 minut. Po przywróceniu odczytów ponownie włącz tryb Auto.",
    "external": "Włączono poza termostatem.",
    "unconfirmed": "Niepotwierdzone",
    "offline": "Niedostępna",
    "failed": "Polecenie nie powiodło się.",
    "heaters": "Grzałki",
    "sensor": "Czujnik pokojowy",
    "hysteresis": "Histereza",
    "target": "Docelowa temperatura grzałek",
    "on": "Włączona",
    "off": "Wyłączona",
    "manual": "Ręczny",
    "error_invalid_request": "Sprawdź ustawienia termostatu i zakres temperatur.",
    "error_invalid_temperature": "Nieprawidłowa temperatura.",
    "error_access_denied": "Brak uprawnień do sterowania grzałkami lub odczytu czujnika.",
    "error_starting": "Home Assistant uruchamia się. Spróbuj za chwilę.",
    "error_group_conflict": "Aktywna jest inna grupa. Najpierw wyłącz pierwotną grupę.",
    "error_active_settings": "Zmień ustawienia na aktywnym termostacie.",
    "error_check_group": "Sprawdź aktywną grupę i jej czujnik.",
    "error_full_group": "Wyłącz całą pierwotną grupę.",
    "error_select_elements": "Wybierz encje temperatury grzałek Terma.",
    "error_unavailable": "Jedna z grzałek jest niedostępna.",
    "error_wait_off": "Poczekaj na potwierdzenie wyłączenia.",
    "error_select_sensor": "Wybierz dostępny czujnik temperatury.",
    "error_changed": "Podczas konfiguracji zmieniła się grzałka. Sprawdź wybór.",
    "entities": {
      "room_climate": "Temperatura pomieszczenia",
      "element_climate": "Temperatura grzałki",
      "current_room_temperature": "Aktualna temperatura pomieszczenia",
      "target_room_temperature": "Docelowa temperatura pomieszczenia",
      "current_element_temperature": "Aktualna temperatura grzałki",
      "target_element_temperature": "Docelowa temperatura grzałki",
      "operating_mode": "Tryb pracy"
    },
    "heaterName": "Nazwa grzałki (opcjonalnie)"
  },
  "de": {
    "title": "Thermostat",
    "description": "Steuere einen oder mehrere Terma MOA Blue Heizstäbe mit einem Thermostat.",
    "name": "Kartenname",
    "first": "Füge zuerst einen Heizstab über die Integration Terma MOA Blue hinzu.",
    "noSensor": "Ohne Sensor · nur manuell",
    "editorHint": "Schalte die Regelung aus, bevor du Heizstäbe änderst oder die Karte entfernst. Beim Speichern startet die Heizung nicht.",
    "empty": "Wähle im Karteneditor die Heizstäbe und bei Bedarf einen Raumsensor aus.",
    "settings": "Einstellungen",
    "element": "Heizstabtemperatur",
    "lower": "Temperatur senken",
    "raise": "Temperatur erhöhen",
    "stop": "Aus",
    "auto": "Auto",
    "manualHint": "Im manuellen Modus wird die Heizstabtemperatur unabhängig vom Raumsensor gehalten. Schalte die Heizung aus, bevor du die Karte entfernst.",
    "room": "Raum {value}",
    "legend": "Raumsollwert · Heizstäbe {value}",
    "threshold": "Auto schaltet unter {on} °C ein und bei {off} °C aus.",
    "updating": "Sende",
    "partial": "Teilweise ein",
    "unknown": "Unbekannt",
    "ready": "Bereit",
    "check": "Befehl nicht bestätigt. Prüfe die Heizstäbe.",
    "stopped": "Regelung wegen eines Heizstabfehlers gestoppt.",
    "stale": "Sensor fehlt oder Messwert älter als 30 Minuten. Aktiviere Auto erneut, sobald aktuelle Werte vorliegen.",
    "external": "Außerhalb des Thermostats eingeschaltet.",
    "unconfirmed": "Unbestätigt",
    "offline": "Nicht erreichbar",
    "failed": "Befehl fehlgeschlagen.",
    "heaters": "Heizstäbe",
    "sensor": "Raumsensor",
    "hysteresis": "Hysterese",
    "target": "Solltemperatur der Heizstäbe",
    "on": "Ein",
    "off": "Aus",
    "manual": "Manuell",
    "error_invalid_request": "Prüfe die Thermostateinstellungen und Temperaturgrenzen.",
    "error_invalid_temperature": "Ungültige Temperatur.",
    "error_access_denied": "Keine Berechtigung zur Steuerung der Heizstäbe oder zum Auslesen des Sensors.",
    "error_starting": "Home Assistant startet gerade. Versuche es gleich erneut.",
    "error_group_conflict": "Eine andere Gruppe ist aktiv. Schalte zuerst die ursprüngliche Gruppe aus.",
    "error_active_settings": "Ändere die Einstellungen am aktiven Thermostat.",
    "error_check_group": "Prüfe die aktive Gruppe und ihren Sensor.",
    "error_full_group": "Schalte die gesamte ursprüngliche Gruppe aus.",
    "error_select_elements": "Wähle die Entitäten für die Temperatur der Terma-Heizstäbe.",
    "error_unavailable": "Ein Heizstab ist nicht erreichbar.",
    "error_wait_off": "Warte auf die Bestätigung der Abschaltung.",
    "error_select_sensor": "Wähle einen verfügbaren Temperatursensor.",
    "error_changed": "Während der Einrichtung hat sich ein Heizstab geändert. Prüfe die Auswahl.",
    "entities": {
      "room_climate": "Raumtemperatur",
      "element_climate": "Heizstabtemperatur",
      "current_room_temperature": "Aktuelle Raumtemperatur",
      "target_room_temperature": "Raumsolltemperatur",
      "current_element_temperature": "Aktuelle Heizstabtemperatur",
      "target_element_temperature": "Solltemperatur des Heizstabs",
      "operating_mode": "Betriebsart"
    },
    "heaterName": "Name des Heizstabs (optional)"
  },
  "fr": {
    "title": "Thermostat",
    "description": "Pilotez une ou plusieurs résistances Terma MOA Blue avec un seul thermostat.",
    "name": "Nom de la carte",
    "first": "Ajoutez d’abord une résistance dans l’intégration Terma MOA Blue.",
    "noSensor": "Sans sonde · mode manuel uniquement",
    "editorHint": "Désactivez la régulation avant de modifier les résistances ou de retirer la carte. L’enregistrement de la carte ne déclenche pas le chauffage.",
    "empty": "Sélectionnez les résistances et, si nécessaire, une sonde d’ambiance dans l’éditeur de carte.",
    "settings": "Réglages",
    "element": "Temp. des résistances",
    "lower": "Baisser la température",
    "raise": "Augmenter la température",
    "stop": "Arrêter",
    "auto": "Auto",
    "manualHint": "Le mode manuel maintient la température des résistances indépendamment de la sonde d’ambiance. Coupez le chauffage avant de retirer la carte.",
    "room": "Pièce {value}",
    "legend": "Consigne ambiante · Résistances {value}",
    "threshold": "Le mode Auto démarre sous {on} °C et s’arrête à {off} °C.",
    "updating": "Envoi",
    "partial": "Marche partielle",
    "unknown": "État inconnu",
    "ready": "Prêt",
    "check": "Commande non confirmée. Vérifiez les résistances.",
    "stopped": "Régulation arrêtée à cause d’une erreur de résistance.",
    "stale": "Sonde absente ou mesure de plus de 30 minutes. Réactivez le mode Auto dès que la mesure est à jour.",
    "external": "Mise en marche hors thermostat.",
    "unconfirmed": "Non confirmé",
    "offline": "Indisponible",
    "failed": "Échec de la commande.",
    "heaters": "Résistances",
    "sensor": "Sonde d’ambiance",
    "hysteresis": "Hystérésis",
    "target": "Consigne des résistances",
    "on": "Marche",
    "off": "Arrêt",
    "manual": "Manuel",
    "error_invalid_request": "Vérifiez les réglages du thermostat et les limites de température.",
    "error_invalid_temperature": "Température incorrecte.",
    "error_access_denied": "Vous n’avez pas accès aux commandes des résistances ou à la sonde.",
    "error_starting": "Home Assistant démarre. Réessayez dans un instant.",
    "error_group_conflict": "Un autre groupe est actif. Désactivez d’abord le groupe initial.",
    "error_active_settings": "Modifiez les réglages sur le thermostat actif.",
    "error_check_group": "Vérifiez le groupe actif et sa sonde.",
    "error_full_group": "Désactivez tout le groupe initial.",
    "error_select_elements": "Sélectionnez les entités de température des résistances Terma.",
    "error_unavailable": "Une résistance est indisponible.",
    "error_wait_off": "Attendez la confirmation de l’arrêt.",
    "error_select_sensor": "Sélectionnez une sonde de température disponible.",
    "error_changed": "Une résistance a changé pendant la configuration. Vérifiez la sélection.",
    "entities": {
      "room_climate": "Température ambiante",
      "element_climate": "Température de la résistance",
      "current_room_temperature": "Température ambiante actuelle",
      "target_room_temperature": "Température ambiante de consigne",
      "current_element_temperature": "Température actuelle de la résistance",
      "target_element_temperature": "Température de consigne de la résistance",
      "operating_mode": "Mode de fonctionnement"
    },
    "heaterName": "Nom de la résistance (facultatif)"
  },
  "it": {
    "title": "Termostato",
    "description": "Controlla una o più resistenze Terma MOA Blue con un unico termostato.",
    "name": "Nome della scheda",
    "first": "Aggiungi prima una resistenza nell’integrazione Terma MOA Blue.",
    "noSensor": "Senza sensore · solo manuale",
    "editorHint": "Disattiva la regolazione prima di cambiare le resistenze o rimuovere la scheda. Salvare la scheda non avvia il riscaldamento.",
    "empty": "Nell’editor della scheda seleziona le resistenze e, se necessario, un sensore ambiente.",
    "settings": "Impostazioni",
    "element": "Temp. resistenze",
    "lower": "Abbassa la temperatura",
    "raise": "Alza la temperatura",
    "stop": "Spegni",
    "auto": "Auto",
    "manualHint": "La modalità manuale mantiene la temperatura delle resistenze indipendentemente dal sensore ambiente. Spegni il riscaldamento prima di rimuovere la scheda.",
    "room": "Ambiente {value}",
    "legend": "Obiettivo ambiente · Resistenze {value}",
    "threshold": "Auto si attiva sotto {on} °C e si spegne a {off} °C.",
    "updating": "Invio",
    "partial": "Parziale",
    "unknown": "Stato ignoto",
    "ready": "Pronto",
    "check": "Comando non confermato. Controlla le resistenze.",
    "stopped": "Regolazione interrotta per un errore della resistenza.",
    "stale": "Sensore assente o lettura più vecchia di 30 minuti. Riattiva Auto quando i dati tornano disponibili.",
    "external": "Accensione esterna al termostato.",
    "unconfirmed": "Non confermato",
    "offline": "Non disponibile",
    "failed": "Comando non riuscito.",
    "heaters": "Resistenze",
    "sensor": "Sensore ambiente",
    "hysteresis": "Isteresi",
    "target": "Temperatura desiderata delle resistenze",
    "on": "Accesa",
    "off": "Spenta",
    "manual": "Manuale",
    "error_invalid_request": "Controlla le impostazioni del termostato e i limiti di temperatura.",
    "error_invalid_temperature": "Temperatura non valida.",
    "error_access_denied": "Non hai i permessi per controllare le resistenze o leggere il sensore.",
    "error_starting": "Home Assistant si sta avviando. Riprova tra poco.",
    "error_group_conflict": "È attivo un altro gruppo. Spegni prima il gruppo originale.",
    "error_active_settings": "Modifica le impostazioni sul termostato attivo.",
    "error_check_group": "Controlla il gruppo attivo e il relativo sensore.",
    "error_full_group": "Spegni l’intero gruppo originale.",
    "error_select_elements": "Seleziona le entità della temperatura delle resistenze Terma.",
    "error_unavailable": "Una resistenza non è disponibile.",
    "error_wait_off": "Attendi la conferma dello spegnimento.",
    "error_select_sensor": "Seleziona un sensore di temperatura disponibile.",
    "error_changed": "Una resistenza è cambiata durante la configurazione. Controlla la selezione.",
    "entities": {
      "room_climate": "Temperatura ambiente",
      "element_climate": "Temperatura della resistenza",
      "current_room_temperature": "Temperatura ambiente attuale",
      "target_room_temperature": "Temperatura ambiente desiderata",
      "current_element_temperature": "Temperatura attuale della resistenza",
      "target_element_temperature": "Temperatura desiderata della resistenza",
      "operating_mode": "Modalità operativa"
    },
    "heaterName": "Nome della resistenza (facoltativo)"
  },
  "es": {
    "title": "Termostato",
    "description": "Controla una o varias resistencias Terma MOA Blue con un solo termostato.",
    "name": "Nombre de la tarjeta",
    "first": "Primero añade una resistencia en la integración Terma MOA Blue.",
    "noSensor": "Sin sensor · solo manual",
    "editorHint": "Desactiva la regulación antes de cambiar las resistencias o eliminar la tarjeta. Guardar la tarjeta no enciende la calefacción.",
    "empty": "Selecciona las resistencias y, si lo deseas, un sensor de ambiente en el editor de la tarjeta.",
    "settings": "Ajustes",
    "element": "Temp. de resistencias",
    "lower": "Bajar la temperatura",
    "raise": "Subir la temperatura",
    "stop": "Apagar",
    "auto": "Auto",
    "manualHint": "El modo manual mantiene la temperatura de las resistencias independientemente del sensor de ambiente. Apaga la calefacción antes de eliminar la tarjeta.",
    "room": "Ambiente {value}",
    "legend": "Objetivo ambiente · Resistencias {value}",
    "threshold": "Auto se activa por debajo de {on} °C y se apaga a {off} °C.",
    "updating": "Enviando",
    "partial": "Parcial",
    "unknown": "Desconocido",
    "ready": "Listo",
    "check": "Orden sin confirmar. Comprueba las resistencias.",
    "stopped": "Regulación detenida por un error de la resistencia.",
    "stale": "Falta el sensor o la lectura tiene más de 30 minutos. Reactiva Auto cuando se recupere la lectura.",
    "external": "Encendido fuera del termostato.",
    "unconfirmed": "Sin confirmar",
    "offline": "No disponible",
    "failed": "Error al enviar la orden.",
    "heaters": "Resistencias",
    "sensor": "Sensor de ambiente",
    "hysteresis": "Histéresis",
    "target": "Temperatura objetivo de las resistencias",
    "on": "Encendida",
    "off": "Apagada",
    "manual": "Manual",
    "error_invalid_request": "Comprueba los ajustes del termostato y los límites de temperatura.",
    "error_invalid_temperature": "Temperatura no válida.",
    "error_access_denied": "No tienes permiso para controlar las resistencias o leer el sensor.",
    "error_starting": "Home Assistant se está iniciando. Inténtalo en un momento.",
    "error_group_conflict": "Hay otro grupo activo. Apaga primero el grupo original.",
    "error_active_settings": "Cambia los ajustes en el termostato activo.",
    "error_check_group": "Comprueba el grupo activo y su sensor.",
    "error_full_group": "Apaga todo el grupo original.",
    "error_select_elements": "Selecciona las entidades de temperatura de las resistencias Terma.",
    "error_unavailable": "Una resistencia no está disponible.",
    "error_wait_off": "Espera la confirmación del apagado.",
    "error_select_sensor": "Selecciona un sensor de temperatura disponible.",
    "error_changed": "Una resistencia ha cambiado durante la configuración. Comprueba la selección.",
    "entities": {
      "room_climate": "Temperatura ambiente",
      "element_climate": "Temperatura de la resistencia",
      "current_room_temperature": "Temperatura ambiente actual",
      "target_room_temperature": "Temperatura ambiente objetivo",
      "current_element_temperature": "Temperatura actual de la resistencia",
      "target_element_temperature": "Temperatura objetivo de la resistencia",
      "operating_mode": "Modo de funcionamiento"
    },
    "heaterName": "Nombre de la resistencia (opcional)"
  }
};
// Treat regional variants as the same language. HA may still be starting
// when the card picker first asks for metadata, before the server config arrives.
const baseLanguage = value => value?.trim().toLowerCase().split(/[-_]/)[0];
function language(h) {
  const server=baseLanguage(h?.config?.language);
  const profile=baseLanguage(h?.locale?.language || h?.language);
  if (server && profile && server!==profile) return "en";
  const code=profile || server || baseLanguage(document.documentElement.lang || navigator.language);
  return Object.hasOwn(messages,code) ? code : "en";
}
function translate(code,key,params={}) {
  const template=messages[code]?.[key] ?? messages.en[key] ?? key;
  return template.replace(/\{(\w+)\}/g, (_,name)=>params[name]);
}
function number(h,value,minimumFractionDigits=0) {
  const format=h?.locale?.number_format;
  const locale=({comma_decimal:"en-US",decimal_comma:"de-DE",space_comma:"fr-FR",
    none:"en-US",quote_decimal:"de-CH",system:navigator.language})[format] || language(h);
  return value.toLocaleString(locale,{minimumFractionDigits,maximumFractionDigits:1,useGrouping:false});
}
function entityName(h,s) {
  if (!s) return undefined;
  const name=h.formatEntityName?.(s) || s.attributes.friendly_name;
  const entry=h.entities?.[s.entity_id];
  if (!name || entry?.platform!=="terma_moa_blue" || !entry.has_entity_name || !h.config?.language) return name;
  // HA generates original entity names in the server language. Only substitute
  // a known default label, leaving device names and user overrides untouched.
  const key=entry.translation_key;
  const original=messages[baseLanguage(h.config.language)]?.entities?.[key];
  if (typeof original!=="string" || entry.name!==original || !(name===original || name.endsWith(" "+original))) return name;
  return name.slice(0,-original.length)+messages[language(h)].entities[key];
}

const temp = (v, unit) => {
  const n = Number(v);
  if (v == null || v === "" || !Number.isFinite(n)) return null;
  return unit === "°F" ? (n - 32) / 1.8 : unit === "°C" ? n : null;
};
function el(name, text) {
  const node = document.createElement(name);
  if (text !== undefined) node.textContent = text;
  return node;
}
class TermaEditor extends HTMLElement {
  constructor() {
    super();
    const root=this.attachShadow({mode:"open"});
    // Outside the shadow root HA sees the editor instead of the text input.
    for (const type of ["keydown","keypress","keyup"]) {
      root.addEventListener(type,e=>{
        if (e.target.matches('input[type="text"]') && e.key!=="Escape") e.stopPropagation();
      });
    }
    root.addEventListener("focusout",e=>{
      if (this.pendingDraw && !root.contains(e.relatedTarget)) {
        queueMicrotask(()=>{if (this.pendingDraw && !root.activeElement) this.draw();});
      }
    });
  }
  setConfig(config) {
    this.config=config;
    this.draw();
  }
  set hass(hass) {
    const changed = this.lang !== language(hass) || this.serverLanguage !== hass.config?.language ||
      this.h?.entities !== hass.entities;
    this.serverLanguage = hass.config?.language;
    this.lang = language(hass);
    this.h = hass;
    if (changed) this.draw();
  }
  change(fields) {
    this.config = {...this.config, ...fields};
    this.dispatchEvent(new CustomEvent("config-changed", {
      bubbles:true, composed:true, detail:{config:this.config}
    }));
  }
  draw() {
    if (!this.h || !this.config) return;
    const c = this.config, ids = idsOf(c), root = this.shadowRoot;
    // Config echoes and registry refreshes must not replace the field mid-keystroke.
    if (root.activeElement?.matches('input[type="text"]')) {
      this.pendingDraw=true;
      return;
    }
    this.pendingDraw=false;
    const states = Object.entries(this.h.states);
    const text = key => translate(this.lang,key);
    const name = el("input");
    name.type="text";
    name.placeholder = "Terma MOA Blue";
    name.value = c.name || "";
    name.maxLength = 72;
    name.onchange = () => this.change({name:name.value.trim()});
    const title = el("label",text("name"));
    title.append(name);
    root.replaceChildren(el("style",`
      :host{display:grid;gap:15px;padding:8px 0;font:inherit}
      label,legend{font-weight:500} input:not([type=checkbox]),select{font:inherit;color:inherit;display:block;width:100%;margin-top:7px;
      padding:11px 9px;border-radius:9px;box-sizing:border-box;border:1px solid var(--divider-color,#999);background:var(--card-background-color,#fff)}
      fieldset{margin:0;border:1px solid var(--divider-color,#999);border-radius:12px;min-width:0}
      fieldset label{display:flex;align-items:center;gap:10px;padding:10px 0;overflow-wrap:anywhere;cursor:pointer}
      fieldset label.heater-name{display:block;padding:0 0 12px 29px;font-size:13px}
      input[type=checkbox]{width:19px;height:19px;flex-shrink:0;accent-color:var(--primary-color,#008ccc)}
      small,p{display:block;color:var(--secondary-text-color);font-weight:400;margin:3px 0;line-height:1.45}
    `),title);
    const group = el("fieldset");
    group.append(el("legend",text("heaters")));
    const choices = new Set([...states.filter(([,s]) => s.attributes.terma_element).map(([id])=>id), ...ids]);
    if (!choices.size) group.append(el("p",text("first")));
    for (const id of choices) {
      const row = el("label"), box = el("input"), s = this.h.states[id];
      box.type="checkbox"; box.checked = ids.includes(id);
      box.onchange = () => {
        const list = idsOf(this.config);
        this.change({heaters:box.checked ? [...list,id] : list.filter(i=>i!==id)});
      };
      const label = el("span",entityName(this.h,s) || id);
      label.append(el("small",id));
      row.append(box,label); group.append(row);
      if (box.checked) {
        const caption=el("label",text("heaterName"));
        caption.className="heater-name";
        const input=el("input");
        input.type="text";
        input.maxLength=72;
        input.placeholder=entityName(this.h,s) || id;
        input.value=typeof c.heater_names?.[id]==="string" ? c.heater_names[id] : "";
        input.oninput=()=>{
          const names={...(this.config.heater_names || {})};
          if (input.value.trim()) names[id]=input.value;
          else delete names[id];
          this.change({heater_names:names});
        };
        caption.append(input); group.append(caption);
      }
    }
    const label = el("label",text("sensor")), select = el("select");
    select.add(new Option(text("noSensor"),""));
    for (const [id,s] of states.filter(([id,s])=>id.startsWith("sensor.") && ["°C","°F"].includes(s.attributes.unit_of_measurement)).sort(([a],[b])=>a.localeCompare(b))) {
      select.add(new Option((entityName(this.h,s) || id)+" · "+id,id));
    }
    if (c.sensor && ![...select.options].some(o=>o.value===c.sensor)) select.add(new Option(c.sensor,c.sensor));
    select.value=c.sensor || ""; select.onchange=()=>this.change({sensor:select.value});
    label.append(select);
    root.append(group,label,el("p",text("editorHint")));
  }
}

class TermaCard extends HTMLElement {
  static getConfigElement() { return document.createElement(tag+"-editor"); }
  static getStubConfig() { return {heaters:[], name:"Terma MOA Blue"}; }
  getCardSize() { return 9 + (this.ids?.length || 0); }
  getGridOptions() { return {columns:12, rows:"auto",min_columns:6}; }
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.settings={room:24, element:45, hysteresis:1};
  }
  setConfig(config) {
    clearTimeout(this.timer);
    this.timer=null;
    this.pointer=null;
    this.editing=false;
    this.config=config;
    this.ids=idsOf(config);
    this.error="";
    this.build();
    this.update();
  }
  set hass(h) {
    const changed = this.lang !== language(h);
    const format = h.locale?.number_format;
    this.lang = language(h);
    const relevant = changed || this.numberFormat !== format || this.serverLanguage !== h.config?.language ||
      this.ids?.some(id=>this.h.states[id]!==h.states[id] || this.h.entities?.[id]!==h.entities?.[id])
      || this.h?.states[this.config?.sensor]!==h.states[this.config?.sensor];
    this.h=h;
    this.serverLanguage = h.config?.language;
    this.numberFormat = format;
    if (changed) {
      const open=this.$("panel")?.hidden===false;
      if (this.pointer!=null) {
        this.pointer=null;
        this.editing=false;
        this.settings.element=this.original;
      }
      this.build();
      if(open && this.$("panel")) {
        this.$("panel").hidden=false;
        this.$("settings").setAttribute("aria-expanded","true");
      }
    }
    if (relevant) this.update();
  }
  $(id) { return this.shadowRoot.getElementById(id); }
  t(key,params) { return translate(this.lang,key,params); }
  build() {
    if (!this.h || !this.config) return;
    const t=this.t.bind(this);
    const title = String(this.config.name ?? "").trim() || "Terma MOA Blue";
    const titleStyle = "#name{font-size:16px;font-weight:400;text-align:center;overflow-wrap:anywhere}";
    if (!this.ids.length) {
      const card=el("ha-card");
      card.style.cssText="display:block;padding:24px;line-height:1.5";
      const heading=el("div",title);
      heading.id="name";
      card.append(el("style",titleStyle),heading,el("p",t("empty")));
      this.shadowRoot.replaceChildren(card); return;
    }
    this.shadowRoot.innerHTML=`
      <style>
        :host{display:block;min-width:0;--accent:#ffad59;--text:#fafafa;--muted:#b3b6bc;--surface:#292c31}
        ha-card{display:block;padding:18px 18px 12px;color:var(--text);background:radial-gradient(ellipse at 50% 32%,#26292f,#181a1e 72%);border:1px solid #ffffff15;border-radius:24px;font:500 14px/1.35 var(--ha-font-family-body,system-ui,sans-serif);font-variant-numeric:tabular-nums}
        *{box-sizing:border-box} [hidden]{display:none!important}
        .row,.setting,.member{display:flex;align-items:center;justify-content:space-between;gap:9px}
        header{display:grid;grid-template-columns:42px minmax(0,1fr) 42px;align-items:center;gap:8px}
        ${titleStyle}
        #name{grid-column:2;color:var(--muted)}
        #glow{pointer-events:none;opacity:0;transition:opacity .5s ease-in-out}
        .lit #glow{opacity:1}
        @media (prefers-reduced-motion:reduce){#glow{transition:none}}
        button{font:inherit;cursor:pointer;border:none;color:inherit;background:var(--surface);border-radius:12px;min-height:42px;padding:0 12px;touch-action:manipulation}
        button:hover{filter:brightness(1.25)}button:active{transform:scale(.97)}button:disabled{opacity:.42;cursor:default}
        :focus-visible{outline:2px solid #ffbc7b;outline-offset:3px}
        .dial{position:relative;width:min(100%,302px);margin:0 auto}
        svg{display:block;width:100%;overflow:visible}
        #arc{touch-action:none;cursor:grab;outline:none;-webkit-tap-highlight-color:transparent;
          -webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
        #arc:active{cursor:grabbing}
        .dial:has(#arc:focus-visible) #handle circle{stroke:#ffad59;stroke-width:4}
        .center{position:absolute;inset:30% 16% auto;text-align:center;pointer-events:none}
        #status{font-size:11px;letter-spacing:1.3px;font-weight:650;text-transform:uppercase;color:var(--muted)}
        .lit #status,.hot{color:var(--accent)}
        #value{font-size:clamp(35px,12vw,50px);font-weight:500;line-height:1.24;letter-spacing:-1.8px}
        sup{font-size:19px;vertical-align:super;letter-spacing:0}
        #readout,#legend,.setting span,.member{font-size:13px;color:var(--muted)}
        .adjust{position:absolute;inset:auto 0 0;display:flex;justify-content:center;gap:12px;pointer-events:none}
        .adjust button{pointer-events:auto}
        .adjust button,#settings{width:42px;border-radius:100%;font-size:23px;padding:0}
        #settings{grid-column:3;display:grid;place-items:center}#settings svg{width:21px}
        #legend{text-align:center;margin:10px 0 14px}
        .row{background:#101216;border-radius:15px;padding:4px;gap:4px}
        .row button{flex:1;min-width:0;overflow-wrap:anywhere;background:transparent;color:var(--muted);padding:0 4px;font-size:13px}
        .row button[aria-pressed=true]{background:var(--accent);color:#281608;font-weight:650}
        #off[aria-pressed=true]{background:#363b43;color:white}
        #members{margin-top:12px}
        .member{padding:9px 2px;border-top:1px solid #ffffff14}
        .member span{overflow-wrap:anywhere}.member b{font-weight:550;white-space:nowrap;display:flex;gap:6px;align-items:center}
        .member b:before{content:"";width:7px;height:7px;background:currentColor;border-radius:50%}
        #message{margin:10px 0;font-size:13px;color:#ffca95;overflow-wrap:anywhere}
        #panel{margin:12px 0;border-top:1px solid #ffffff1a;padding-top:12px}
        .setting input{accent-color:var(--accent);width:38%;min-width:50px}
        .setting{margin:8px 0}.setting span{overflow-wrap:anywhere}.setting output{white-space:nowrap}
        #panel p{font-size:12px;color:var(--muted)}
        @container (max-width:285px){
          #value{font-size:clamp(24px,13cqw,35px)}.center{inset:26% 16% auto}
          #readout,#status{font-size:clamp(9px,4cqw,11px);letter-spacing:0}
          .member,.setting{flex-wrap:wrap;gap:4px}.member b{margin-left:auto}
          .setting span{width:100%}.setting input{flex:1}.row button{font-size:12px}
        }
        ha-card{container-type:inline-size}
      </style>
      <ha-card>
        <header><span id="name"></span><button id="settings" aria-expanded="false" aria-label="${t("settings")}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 7h5m5 0h8M3 17h9m5 0h4"/><circle cx="10.5" cy="7" r="2.5"/><circle cx="14.5" cy="17" r="2.5"/></svg></button></header>
        <section class="dial">
          <svg viewBox="0 0 300 274">
            <defs>
              <linearGradient id="warm"><stop stop-color="#f8d568"/><stop offset=".5" stop-color="#ffa44d"/><stop offset="1" stop-color="#f06349"/></linearGradient>
              <radialGradient id="heatGlow">
                <stop offset="0" stop-color="#ff9800" stop-opacity=".15"/>
                <stop offset="1" stop-color="#ff9800" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <circle id="glow" cx="150" cy="151" r="110" fill="url(#heatGlow)" aria-hidden="true"/>
            <path d="M 69.39 231.61 A 114 114 0 1 1 230.61 231.61" stroke="#42454b" stroke-width="17" stroke-linecap="round" fill="none"/>
            <path id="progress" d="M 69.39 231.61 A 114 114 0 1 1 230.61 231.61" pathLength="100" stroke="url(#warm)" stroke-width="17" stroke-linecap="round" fill="none"/>
            <g id="handle" pointer-events="none"><circle r="20" fill="#fff" stroke="#1b1d21" stroke-width="3"/><text id="handleText" text-anchor="middle" y="5" font-size="14" font-weight="650" fill="#202226"></text></g>
            <path id="arc" d="M 69.39 231.61 A 114 114 0 1 1 230.61 231.61" stroke="transparent" stroke-width="46" stroke-linecap="round" fill="none" tabindex="0" role="slider" aria-label="${t("element")}" aria-valuemin="30" aria-valuemax="60"/>
          </svg>
          <div class="center"><div id="status"></div><div><span id="value"></span><sup> °C</sup></div><div id="readout"></div></div>
          <div class="adjust"><button id="minus" aria-label="${t("lower")}">−</button><button id="plus" aria-label="${t("raise")}">+</button></div>
        </section>
        <div id="legend"></div>
        <div class="row">
          <button id="off">${t("stop")}</button>
          <button id="auto">${t("auto")}</button>
          <button id="manual">${t("manual")}</button>
        </div>
        <div id="panel" hidden>
          <label class="setting"><span>${t("element")}</span><input id="element" type="range" min="30" max="60" step="1"><output id="outElement"></output></label>
          <label class="setting" id="hrow"><span>${t("hysteresis")}</span><input id="hysteresis" type="range" min="0.1" max="5" step="0.1"><output id="outHyst"></output></label>
          <p id="threshold"></p>
          <p>${t("manualHint")}</p>
        </div>
        <div id="message" role="status"></div>
        <div id="members"></div>
      </ha-card>`;
    this.$("name").textContent=title;
    this.$("settings").onclick=()=>{
      const panel=this.$("panel"); panel.hidden=!panel.hidden;
      this.$("settings").setAttribute("aria-expanded",String(!panel.hidden));
    };
    for (const mode of ["off","auto","manual"]) this.$(mode).onclick=()=>this.send(mode);
    for (const key of ["element","hysteresis"]) {
      const input=this.$(key);
      input.oninput=()=>{this.editing=true;this.settings[key]=Number(input.value);this.visuals();};
      input.onchange=()=>this.commit();
      input.onblur=()=>{if(this.editing)this.commit();};
    }
    for (const [button,sign] of [["minus",-1],["plus",1]]) {
      this.$(button).onclick=()=>{
        if (this.roomView) this.settings.room=clamp(this.settings.room+sign*0.5,15,30);
        else this.settings.element=clamp(this.settings.element+sign,30,60);
        this.commit();
      };
    }
    const arc=this.$("arc");
    // Some mobile browsers pan the dashboard even with touch-action on an SVG path.
    // Cancel panning only for gestures that start on this slider.
    const holdTouch=e=>{
      if(this.conflict) return;
      if(e.cancelable) e.preventDefault();
      e.stopPropagation();
    };
    for (const type of ["touchstart","touchmove"]) {
      arc.addEventListener(type,holdTouch,{passive:false});
    }
    arc.oncontextmenu=e=>e.preventDefault();
    const drag=e=>{
      if (e.pointerId!==this.pointer) return;
      e.stopPropagation();
      const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(arc.getScreenCTM().inverse());
      const a=Math.atan2(p.x-150,151-p.y)*180/Math.PI;
      if (Math.abs(a)>135 && Math.sign(a)!==Math.sign(this.settings.element-45)) return;
      this.settings.element=clamp(Math.round(45+a/9),30,60);
      this.visuals();
    };
    arc.onpointerdown=e=>{
      if(this.conflict || e.button!==0 || this.pointer!=null || !e.isPrimary) return;
      e.preventDefault();
      e.stopPropagation();
      clearTimeout(this.timer);
      this.timer=null;
      this.pointer=e.pointerId; this.editing=true; this.original=this.settings.element;
      arc.setPointerCapture(e.pointerId); drag(e);
    };
    arc.onpointermove=drag;
    arc.onpointerup=e=>{
      if(e.pointerId!==this.pointer) return;
      e.stopPropagation();
      this.pointer=null;
      this.commit();
    };
    arc.onpointercancel=arc.onlostpointercapture=e=>{
      if(e.pointerId===this.pointer){this.pointer=null;this.settings.element=this.original;this.editing=false;this.update();}
    };
    arc.onkeydown=e=>{
      const delta={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1}[e.key];
      if(delta){e.preventDefault();this.settings.element=clamp(this.settings.element+delta,30,60);this.commit();}
    };
  }
  get roomView(){return !!this.config.sensor && this.mode!=="manual";}
  visuals() {
    const {room,element,hysteresis}=this.settings, angle=(element-45)*Math.PI/20;
    const t=this.t.bind(this), fmt=v=>number(this.h,v);
    this.$("handle").setAttribute("transform",`translate(${150+114*Math.sin(angle)},${151-114*Math.cos(angle)})`);
    this.$("handleText").textContent=element;
    this.$("progress").setAttribute("stroke-dasharray",((element-30)/0.3)+" 100");
    this.$("arc").setAttribute("aria-valuenow",element);
    this.$("arc").setAttribute("aria-valuetext",fmt(element)+" °C");
    this.$("hysteresis").setAttribute("aria-valuetext",fmt(hysteresis)+" °C");
    this.$("element").setAttribute("aria-valuetext",fmt(element)+" °C");
    this.$("value").textContent=fmt(this.roomView ? room : element);
    this.$("readout").textContent=this.config.sensor ? t("room",{value:this.current==null?"—":fmt(this.current)+" °C"}) : t("element");
    this.$("legend").textContent=this.roomView ? t("legend",{value:fmt(element)+" °C"}) : t("target");
    this.$("element").value=element; this.$("outElement").textContent=element+" °C";
    this.$("hysteresis").value=hysteresis; this.$("outHyst").textContent=fmt(hysteresis)+" °C";
    this.$("hrow").hidden=this.$("threshold").hidden=!this.config.sensor;
    this.$("threshold").textContent=t("threshold",{on:fmt(room-hysteresis),off:fmt(room)});
  }
  update(){
    if(!this.h || !this.ids?.length) return;
    const t=this.t.bind(this), states=this.h.states, sensor=states[this.config.sensor];
    this.current=temp(sensor?.state,sensor?.attributes.unit_of_measurement);
    const members=this.ids.map(id=>states[id]);
    const groups=members.map(s=>s?.attributes.terma_thermostat).filter(Boolean);
    const active=groups.find(g=>g.heaters);
    const saved=groups.flatMap(g=>g.presets || []).find(p=>p.members.length===this.ids.length &&
      this.ids.every(id=>p.members.includes(id)));
    const conflict=active && (active.heaters.length!==this.ids.length || this.ids.some(id=>!active.heaters.includes(id)));
    this.mode=conflict ? "off" : active?.mode || "off";
    const mismatch=active && (active.sensor || "")!==(this.config.sensor || "");
    const values=conflict ? saved : (active || saved);
    if (values && !this.editing && !this.sending && !this.timer) {
      this.settings={room:values.room, element:values.element, hysteresis:values.hysteresis};
    }
    const offline=members.some(s=>!s?.attributes.terma_element || !["heat","off"].includes(s.state));
    const on=members.filter(s=>s?.state==="heat").length;
    const busy=this.sending || active?.busy;
    this.shadowRoot.querySelector("ha-card").classList.toggle("lit",!!on);
    this.$("status").textContent=busy?t("updating"):on?(on===members.length?t("on"):t("partial")):offline?t("unknown"):this.mode==="auto"?t("ready"):t("off");
    this.$("auto").hidden=!this.config.sensor;
    this.$("manual").disabled=!!(offline || conflict || mismatch || this.sending || (active && active.mode==="off"));
    this.$("auto").disabled=this.$("manual").disabled || this.current==null;
    for(const id of ["off","auto","manual"]) this.$(id).setAttribute("aria-pressed",String(!conflict && this.mode===id && !(id==="off" && on)));
    this.conflict=!!(conflict || mismatch);
    for(const id of ["plus","minus","hysteresis","element"]) this.$(id).disabled=this.conflict;
    this.$("arc").style.pointerEvents=this.conflict?"none":"auto";
    this.$("arc").setAttribute("tabindex",this.conflict?"-1":"0");
    const issue=groups.find(g=>g.issue)?.issue;
    this.$("message").textContent=(this.error && t(this.error)) || (conflict || mismatch ? t("error_group_conflict") :
      active?.failed?.length ? t("check") :
      offline ? t("error_unavailable") :
      issue==="command" || issue==="offline" ? t("stopped") :
      issue==="sensor" || (this.config.sensor && this.current==null && this.mode!=="manual") ? t("stale") :
      this.mode==="off" && on && !busy ? t("external") : "");
    this.$("message").hidden=!this.$("message").textContent;
    this.$("members").replaceChildren(...members.map((s,i)=>{
      const row=el("div");row.className="member";
      const error=active?.failed?.includes(this.ids[i]);
      const enabled=s?.state==="heat";
      const current=temp(s?.attributes.current_temperature,s?.attributes.temperature_unit || this.h.config?.unit_system?.temperature || "°C");
      const badge=el("b",error?t("unconfirmed"):!s || !["heat","off"].includes(s.state)?t("offline") :
        (current===null?"":number(this.h,current,1)+" °C · ")+(enabled?t("on"):t("off")));
      if (enabled || error) badge.className="hot";
      const custom=typeof this.config.heater_names?.[this.ids[i]]==="string" ? this.config.heater_names[this.ids[i]].trim() : "";
      const name=entityName(this.h,s);
      const duplicate=members.some((other,j)=>i!==j && entityName(this.h,other)===name);
      row.append(el("span",custom || (duplicate || !name ? this.ids[i] : name)),badge);return row;
    }));
    this.visuals();
  }
  commit(){
    this.editing=false;
    this.visuals();
    clearTimeout(this.timer);
    this.timer=null;
    const mode=this.mode==="off" ? "preset" : "adjust";
    if(!this.conflict) this.timer=setTimeout(()=>{this.timer=null;this.send(mode);},400);
  }
  async send(mode){
    clearTimeout(this.timer);this.timer=null;
    if(mode==="adjust" && (this.mode==="off" || this.conflict))return;
    const data={heaters:this.ids, mode, ...this.settings};
    if (this.config.sensor && !["off","preset"].includes(mode))data.sensor=this.config.sensor;
    const token=this.sending={};
    this.error=""; this.update();
    try { await this.h.callService("terma_moa_blue","thermostat",data); }
    catch (e) {
      if (this.sending===token) {
        const key="error_"+e?.translation_key;
        this.error=(!e?.translation_domain || e.translation_domain==="terma_moa_blue") &&
          Object.hasOwn(messages.en,key) ? key : "failed";
      }
    }
    finally { if(this.sending===token){this.sending=null;this.update();} }
  }
  disconnectedCallback(){ clearTimeout(this.timer); this.timer=null; this.editing=false; this.pointer=null; }
}
if(!customElements.get(tag+"-editor"))customElements.define(tag+"-editor",TermaEditor);
if(!customElements.get(tag))customElements.define(tag,TermaCard);
window.customCards=window.customCards || [];
if(!window.customCards.some(card=>card.type===tag)){
  const pickerText=key=>translate(language(document.querySelector("home-assistant")?.hass),key);
  window.customCards.push({
    type:tag, preview:true,
    get name(){return "Terma MOA Blue · "+pickerText("title");},
    get description(){return pickerText("description");}
  });
}
