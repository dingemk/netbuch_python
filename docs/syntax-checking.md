# Syntaxpruefung im Editor

Nach einer Tipp-Pause von 350 ms wird das aktuelle Programm auf Python-
Syntaxfehler geprueft. Der erste gefundene Fehler wird im Monaco-Editor
und im iPad-Editor CodeMirror rot markiert. Die Meldung mit Zeilennummer
steht zusaetzlich unter dem Editor und ist damit auch ohne Maus-Hover lesbar.
Nach einer Korrektur verschwinden veraltete Markierungen automatisch.

Die Pruefung verwendet `compile()` mit `PyCF_ALLOW_TOP_LEVEL_AWAIT` in der
bereits vorhandenen Python-Worker-Instanz. Der Programmtext wird dabei
weder ausgefuehrt noch importiert. Fehlende Variablen, nicht installierte
Bibliotheken oder andere Laufzeitfehler sind keine Syntaxfehler und werden
erst bei der Ausfuehrung gemeldet. `repeat` wird vor der Pruefung erweitert,
aber fehlende Doppelpunkte bei `repeat`-Bloecken werden dabei nicht wie in
der bisherigen Programmausfuehrung automatisch ergaenzt. So meldet bereits
`repeat 12` vor einem eingerueckten Block den fehlenden Doppelpunkt.
Die einzeilige Form `repeat 3 print('ok')` bleibt erlaubt, und die normale
Programmausfuehrung bleibt fuer vorhandene Beispiele kompatibel.
Markierungen zeigen weiterhin auf den
Originaltext. Unicode-Spalten werden in Editorpositionen umgerechnet.

Auch Laufzeitfehler werden nach dem Ausfuehren oder Debuggen im Editor
markiert, etwa `NameError` bei einem unbekannten Variablennamen. Die
Fehlermeldung steht ebenfalls unter dem Editor. Beim Bearbeiten oder
Neustarten wird diese Markierung entfernt. Spaeter eintreffende
Syntaxpruefungen loeschen sie nicht. Traceback-Zeilen werden um den
internen Startcode versetzt; interne Frames, Zeilen ausserhalb des
Programms und Fehler zu inzwischen geaendertem Quelltext werden nicht
markiert.

Eine neue Python-Instanz oder eine Service-Worker-Verbindung ist nicht
erforderlich. Ohne Python-Worker verwendet die Pruefung einen eigenen
Namensraum im vorhandenen Hauptinterpreter, aber nur, wenn dieser nicht
gerade ein Programm oder einen Debuglauf ausfuehrt.
Auch wenn ein alter Worker aus dem Browsercache die Pruefanfrage noch nicht
kennt, wird dieser Hauptinterpreter-Fallback verwendet. Worker und die
gekoppelten Editor-Module besitzen deshalb versionierte URLs; alle
CodeMirror-Imports verwenden dabei dieselbe Bundle-URL.

CodeMirror verwendet die bereits im lokalen Bundle enthaltene Lint-
Erweiterung ueber den zusaetzlich exportierten `setDiagnostics`-Einstieg.
Der Export steht auch im zugehoerigen `cm6-entry.js` fuer spaetere Builds.

## Tests

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
node tests/syntax-editor.cjs
```

Der Browsertest benoetigt den lokalen Server auf Port 8765 sowie Playwright
mit Chromium und WebKit. Er prueft Fehlermarkierungen, Korrekturen,
Einrueckungen, Unicode, `repeat`, veraltete asynchrone Ergebnisse,
den Hauptinterpreter-Fallback und anschliessende Debug-/Programmlaeufe.
