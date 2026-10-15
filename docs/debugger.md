# Python-Debugger

Der Debug-Button neben dem Start-Button startet das aktuelle Programm im
Debugmodus. Die gelbe Zeile wird als Naechstes ausgefuehrt. Ihre Wirkung ist
erst am naechsten Halt in der Variablenanzeige und auf der Turtle-Leinwand
sichtbar.

## Bedienung

- Pfeil nach rechts: naechste Zeile, Funktionsaufrufe komplett ausfuehren.
- Pfeil nach rechts unten: in eigene Funktionen hineingehen.
- Pfeil nach rechts oben: aktuelle Funktion bis zum Ruecksprung ausfuehren.
- Startsymbol: bis zum naechsten Haltepunkt oder Programmende fortsetzen.
- Stoppsymbol: den aktuellen Debuglauf beenden.
- Kreis-Pfeil: nach Programmende erneut mit frischen Variablen starten.
- Klick auf die Zeilennummer oder den linken Rand: Haltepunkt setzen/entfernen.

Die Variablenanzeige zeigt den aktuellen Funktionsaufruf oder globale Werte.
Neue und veraenderte Werte sind gruen markiert. Im Aufrufstack lassen sich
die lokalen Variablen der aufrufenden Funktionen auswaehlen. Listen und
Dictionaries werden als begrenzte Vorschau dargestellt. Die Anzeige ruft
keine benutzerdefinierten `__repr__`-Methoden auf.

`input()` verwendet ein Eingabefeld im Debugfenster. Der Editor ist waehrend
des Laufs schreibgeschuetzt. Eine nachtraegliche Aenderung des Programms
entfernt vorhandene Haltepunkte. Beim Schliessen endet der Debuglauf; die
normale Programmausfuehrung bleibt verfuegbar.

## Voraussetzungen und Umfang

Die Python-Hilfsdateien werden als `lib/python-debugger.py.txt` und
`lib/python-syntax.py.txt` statisch ausgeliefert. Die Endung `.txt` ist
absichtlich erforderlich: Manche Webhoster behandeln `.py` als CGI-Skript
und liefern dann HTTP 500 statt des Quelltexts. Beide Dateien gehoeren
unveraendert mit auf den Server; dort wird kein Python ausgefuehrt.

Der Debugger unterstuetzt normale Python-Programme, die vorhandenen
`turtle`-/`jturtle`-Befehle, SaS (`sas`, `sasio`), Pygame und Matplotlib.
Eigene Funktionen im aktuellen Editorprogramm
lassen sich schrittweise untersuchen. Importierte Bibliotheken werden
ausgefuehrt, ihre internen Zeilen werden nicht im Editor angezeigt.
Calliope und andere Hardwaremodule sind noch nicht integriert.

SaS verwendet seine vorhandene Grafik- und Eingabebruecke. `View.wait()`
funktioniert ohne Umschreiben des Programms und bleibt stoppbar.
Matplotlib zeichnet mit dem echten Agg-Backend; Diagramme werden nach
Plot-Aenderungen vor dem naechsten Halt und bei `plt.show()` angezeigt.
`plt.pause()` bleibt stoppbar. Die IDE zeigt jeweils die zuletzt aktive
Figure, waehrend `savefig()` weiterhin Dateien erzeugen kann.

Pygame und das aeltere `sas_pygame` verwenden auf Desktop den vorhandenen
SDL-Canvas mit einer eigenen Pyodide-Instanz in Version 314.0.7.
Pyodide 0.29.0 kann beim Beenden von Pygame nach Trace-Pausen mit einem
Wasm-Speicherfehler abstuerzen. Die neuere Laufzeit enthaelt
[Korrekturen fuer Trace-Callbacks beim Stackwechsel](https://pyodide.org/en/314.0.6/project/changelog.html#version-314-0-6).
Der reproduzierte Pygame-Fehler tritt damit im Regressionstest nicht mehr auf.
Die normale Ausfuehrung sowie
Turtle, SaS, Matplotlib und der iPad-Worker bleiben auf ihrer bisherigen
Laufzeit. Hochgeladene Dateien werden in die Pygame-Debugger-Instanz kopiert;
neue oder geaenderte Dateien werden wie beim iPad-Worker zurueck uebernommen.
Zeichnungen, Schriften, Bilder und SDL-Eingaben laufen ueber
die echte Pygame-Bibliothek. `pygame.time.wait()` und `delay()` sind
stoppbar. Der letzte Frame bleibt nach dem Debuglauf sichtbar.
`MAXWIDTH` und `MAXHEIGHT` werden wie im normalen Pygame-Modus aus der
verfuegbaren Zeichenflaeche bestimmt. Die Werte stehen im Programm und
waehrend des Debuglaufs auch in `builtins` bereit; vorherige Werte werden
danach wiederhergestellt. Der Quelltext wird dafuer nicht umgeschrieben.
Auf dem iPad sind SaS und Matplotlib verfuegbar, Pygame jedoch noch nicht:
Die aktuelle Pyodide-SDL-Anbindung benoetigt ein DOM-Canvas, das im
Debug-Worker nicht vorhanden ist. Der Start meldet diese Grenze explizit.

Auf Desktop verwendet der Debugger `pyodide.ffi.run_sync()` in Pyodide 0.29.0.
Fuer Pygame wird stattdessen die oben beschriebene isolierte Laufzeit benutzt.
Dafuer muss der Browser WebAssembly JavaScript Promise Integration (JSPI)
unterstuetzen. Die IDE prueft echtes Pausieren innerhalb eines Trace-Hooks,
bevor ein Debuglauf beginnt.

Auf dem iPad wird eine eigene Pyodide-Instanz in einem Web Worker gestartet.
Die Bibliothek `sync-message` verbindet ihn ueber einen Service Worker mit
der Oberflaeche. Ein Halt blockiert nur den Hintergrundprozess, nicht den
Editor. Dieser Weg benoetigt weder JSPI noch SharedArrayBuffer. Turtle-Befehle
werden an die vorhandene Canvas-Ausgabe uebergeben. Haltepunkte lassen sich
auch durch Antippen der Zeilennummer oder des linken Randes setzen.

Der iPad-Weg benoetigt eine HTTPS-Seite und verfuegbare Service Worker.
HTTP ueber eine lokale Netzwerkadresse und direkt geoeffnete HTML-Dateien
reichen nicht aus. `localhost` ist fuer lokale Browser-Tests eine Ausnahme.
Wenn die Verbindung nicht aufgebaut werden kann, bleibt die normale
Programmausfuehrung verfuegbar. Asynchrone Programme mit top-level `await`
werden im iPad-Debugger dieser Version noch nicht unterstuetzt.

Hochgeladene Dateien werden vor einem iPad-Debuglauf in den Worker kopiert.
Neue oder veraenderte Dateien werden nach dem Lauf in die IDE uebernommen.
Dateien, die waehrend eines Halts ueber die Upload-Oberflaeche veraendert
wurden, werden dabei nicht ueberschrieben.

Der Debugger verwendet Pythons `bdb` und unveraenderte Python-Frames. Beim
Fortsetzen gibt die Ablaufueberwachung regelmaessig an die Oberflaeche ab,
damit Python-Schleifen stoppbar bleiben. Lange native Bibliotheksaufrufe
lassen sich erst nach ihrer Rueckkehr unterbrechen. Turtle-Zeichenoperationen
werden vor jedem Halt abgearbeitet. Trace-Hook, Standardausgabe und
`input()` werden nach Beenden, Stoppen und Fehlern wiederhergestellt.

## Tests

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Der Browser-Test benoetigt Playwright mit Chromium sowie einen lokalen
HTTP-Server auf Port 8765:

```sh
python3 -m http.server 8765 --bind 127.0.0.1
node tests/debugger-browser.cjs
```

Optional: `DEBUG_URL`, `PLAYWRIGHT_MODULE` und `CHROME_PATH` ueberschreiben
Test-URL, Playwright-Installation und Browserpfad. Screenshots landen unter
`/tmp/netbuch-debugger-*.png`.

`?editor=codemirror6` waehlt fuer Tests den Touch-Editor auch auf Desktop aus.

Die WebKit-Pruefung des iPad-Ausfuehrungswegs verwendet Touch-Eingabe und
deaktiviert JSPI ausdruecklich:

```sh
node tests/debugger-ipad.cjs
node tests/debugger-graphics.cjs
node tests/debugger-pygame-dimensions.cjs
```

Sie prueft Variablen, Klassen, Touch-Haltepunkte, echte Turtle-Pixel,
Eingaben, Endlosschleifen, Dateiaustausch und den anschliessenden normalen
Programmlauf. Ein Test auf dem physischen iPad bleibt zusaetzlich sinnvoll.
Der Grafiktest prueft SaS-Bewegungen, abbrechbare Wartezeiten, echte
Matplotlib-Pixel und unveraenderte Quellzeilen auf Desktop und WebKit,
zusaetzlich Pygame-Pixel auf Desktop und die klare iPad-Einschraenkung.
