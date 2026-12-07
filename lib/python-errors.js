(function (root) {
  "use strict";

  const titles = {
    SyntaxError: "Syntaxfehler", IndentationError: "Einr\u00fcckungsfehler", TabError: "Uneinheitliche Einr\u00fcckung",
    NameError: "Name nicht definiert", UnboundLocalError: "Lokale Variable noch nicht gesetzt",
    TypeError: "Typfehler", ValueError: "Ung\u00fcltiger Wert", IndexError: "Index au\u00dferhalb des Bereichs",
    KeyError: "Unbekannter Schl\u00fcssel", ZeroDivisionError: "Division durch 0", ModuleNotFoundError: "Modul nicht gefunden",
    ImportError: "Import-Fehler", AttributeError: "Attribut/Funktion nicht vorhanden", RuntimeError: "Laufzeitfehler",
    FileNotFoundError: "Datei nicht gefunden", PermissionError: "Zugriff nicht erlaubt", EOFError: "Keine Eingabe verf\u00fcgbar",
    RecursionError: "Zu viele verschachtelte Aufrufe", OverflowError: "Zahl zu gro\u00df", AssertionError: "Pr\u00fcfung fehlgeschlagen",
    KeyboardInterrupt: "Programm unterbrochen", "pygame.error": "Pygame-Fehler",
    JsException: "Fehler beim Bibliotheksaufruf",
    "pyodide.ffi.JsException": "Fehler beim Bibliotheksaufruf",
  };
  const defaults = {
    SyntaxError: "Die Schreibweise dieser Anweisung ist nicht korrekt. Pr\u00fcfe Doppelpunkte, Klammern und Anf\u00fchrungszeichen.",
    IndentationError: "Die Einr\u00fcckung passt nicht zum umgebenden Programmblock.",
    TabError: "Tabs und Leerzeichen wurden bei der Einr\u00fcckung gemischt. Verwende einheitlich Leerzeichen.",
    NameError: "Eine Variable oder Funktion wurde noch nicht definiert.",
    UnboundLocalError: "Der lokalen Variable muss vor dem Lesen ein Wert zugewiesen werden.",
    TypeError: "Die verwendeten Datentypen oder Funktionsargumente passen nicht zusammen.",
    ValueError: "Der \u00fcbergebene Wert ist f\u00fcr diese Funktion nicht geeignet.",
    IndexError: "An dieser Position gibt es kein Element. Pr\u00fcfe den Index und die L\u00e4nge der Folge.",
    KeyError: "Dieser Schl\u00fcssel ist im W\u00f6rterbuch nicht vorhanden.",
    ZeroDivisionError: "Eine Division durch 0 ist nicht erlaubt. Pr\u00fcfe den Nenner.",
    ModuleNotFoundError: "Das angeforderte Python-Modul wurde nicht gefunden.",
    ImportError: "Das Modul oder der angeforderte Name konnte nicht importiert werden.",
    AttributeError: "Dieses Objekt besitzt das angeforderte Attribut oder die Funktion nicht.",
    RuntimeError: "Bei der Programmausf\u00fchrung ist ein Laufzeitfehler aufgetreten.",
    FileNotFoundError: "Die angeforderte Datei wurde nicht gefunden. Pr\u00fcfe den Dateinamen und lade die Datei hoch.",
    PermissionError: "Auf diese Datei oder Ressource darf nicht zugegriffen werden.",
    EOFError: "Das Programm erwartet eine Eingabe, es sind aber keine weiteren Eingabedaten verf\u00fcgbar.",
    RecursionError: "Eine Funktion wurde zu oft ineinander aufgerufen. Pr\u00fcfe die Abbruchbedingung.",
    OverflowError: "Die Zahl ist f\u00fcr diese Berechnung zu gro\u00df.",
    AssertionError: "Eine mit assert gepr\u00fcfte Bedingung ist nicht erf\u00fcllt.",
    KeyboardInterrupt: "Die Programmausf\u00fchrung wurde unterbrochen.",
    "pygame.error": "Bei einer Pygame-Funktion ist ein Fehler aufgetreten.",
  };

  function translate(type, message = "") {
    const text = String(message);
    let match;
    let translated;
    if (["JsException", "pyodide.ffi.JsException", "TypeError", "RangeError", "Error"].includes(type)
      && (match = text.match(/^(?:(?:TypeError|RangeError|Error): )?(Turtle-Koordinaten: .+)$/))) return match[1];
    if (["SyntaxError", "IndentationError", "TabError"].includes(type)) {
      if (/expected ':'/.test(text)) translated = "Am Ende der Anweisung fehlt ein Doppelpunkt (:).";
      else if ((match = text.match(/^['"](.+)['"] was never closed/))) translated = `Die Klammer ${match[1]} wurde nicht geschlossen.`;
      else if (/unterminated (?:triple-quoted )?string literal|EOL while scanning string literal/.test(text)) translated = "Eine Zeichenkette wurde nicht geschlossen. Am Ende fehlt ein passendes Anf\u00fchrungszeichen.";
      else if (/expected an indented block/.test(text)) translated = "Hier fehlt ein einger\u00fcckter Programmblock. R\u00fccke die folgenden Anweisungen ein, zum Beispiel um vier Leerzeichen.";
      else if (/unexpected indent/.test(text)) translated = "Diese Zeile ist unerwartet einger\u00fcckt.";
      else if (/unindent does not match/.test(text)) translated = "Die Einr\u00fcckung passt zu keiner vorherigen Einr\u00fcckungsebene.";
      else if (/unexpected EOF|incomplete input/.test(text)) translated = "Das Programm endet zu fr\u00fch. Eine Anweisung oder ein Ausdruck ist noch unvollst\u00e4ndig.";
      else if (/cannot assign to/.test(text)) translated = "An dieser Stelle kann kein Wert zugewiesen werden. Pr\u00fcfe die linke Seite des Gleichheitszeichens.";
      else if ((match = text.match(/['"](.+)['"] outside (?:a )?(?:function|loop)/))) translated = `Die Anweisung ${match[1]} steht au\u00dferhalb der daf\u00fcr ben\u00f6tigten Funktion oder Schleife.`;
    } else if (type === "NameError" && (match = text.match(/name ['"]([^'"]+)['"] is not defined/))) {
      translated = `Der Name \u201e${match[1]}\u201c ist nicht definiert. Pr\u00fcfe die Schreibweise oder definiere ihn vor der Verwendung.`;
    } else if (type === "UnboundLocalError" && (match = text.match(/(?:local )?variable ['"]([^'"]+)['"]/))) {
      translated = `Die lokale Variable \u201e${match[1]}\u201c hat an dieser Stelle noch keinen Wert.`;
    } else if (type === "ModuleNotFoundError" && (match = text.match(/No module named ['"]([^'"]+)['"]/))) {
      translated = `Das Modul \u201e${match[1]}\u201c wurde nicht gefunden. Pr\u00fcfe den Namen und ob es in dieser Umgebung verf\u00fcgbar ist.`;
    } else if (type === "AttributeError" && (match = text.match(/(?:object|module ['"][^'"]+['"]) has no attribute ['"]([^'"]+)['"]/))) {
      translated = `Dieses Objekt oder Modul besitzt kein Attribut und keine Funktion namens \u201e${match[1]}\u201c.`;
    } else if (type === "IndexError" && /(?:list|tuple|string) index out of range/.test(text)) {
      translated = "Der Index liegt au\u00dferhalb der Folge. Der erste Index ist 0, der letzte ist die L\u00e4nge minus 1.";
    } else if (type === "KeyError" && text) {
      translated = `Der Schl\u00fcssel ${text} ist im W\u00f6rterbuch nicht vorhanden.`;
    } else if (type === "TypeError") {
      if ((match = text.match(/unsupported operand type\(s\) for (.+): ['"]([^'"]+)['"] and ['"]([^'"]+)['"]/))) translated = `Der Operator ${match[1]} kann die Datentypen ${match[2]} und ${match[3]} nicht miteinander verkn\u00fcpfen.`;
      else if (/cannot be interpreted as an integer/.test(text)) translated = "Hier wird eine ganze Zahl (int) erwartet, zum Beispiel f\u00fcr range().";
      else if (/not callable/.test(text)) translated = "Dieses Objekt ist keine aufrufbare Funktion. Pr\u00fcfe den Namen vor den runden Klammern.";
      else if (/not iterable/.test(text)) translated = "\u00dcber dieses Objekt kann nicht mit einer Schleife iteriert werden. Verwende zum Beispiel eine Liste oder range().";
      else if (/not subscriptable/.test(text)) translated = "Bei diesem Objekt kann nicht mit eckigen Klammern auf Elemente zugegriffen werden.";
      else if (/missing .* required .*argument/.test(text)) translated = "Beim Funktionsaufruf fehlen ben\u00f6tigte Argumente. Vergleiche den Aufruf mit der Funktionsdefinition.";
      else if (/can only concatenate str/.test(text)) translated = "Text kann mit + nur mit weiterem Text verbunden werden. Wandle eine Zahl bei Bedarf mit str() in Text um.";
    } else if (type === "ValueError") {
      if (/invalid literal for int\(/.test(text)) translated = "Dieser Wert kann nicht mit int() in eine ganze Zahl umgewandelt werden.";
      else if (/could not convert string to float/.test(text)) translated = "Dieser Text kann nicht in eine Kommazahl umgewandelt werden. Verwende einen Punkt als Dezimaltrennzeichen.";
      else if (/not enough values to unpack/.test(text)) translated = "Zum Entpacken sind weniger Werte vorhanden als Variablen auf der linken Seite.";
      else if (/too many values to unpack/.test(text)) translated = "Zum Entpacken sind mehr Werte vorhanden als Variablen auf der linken Seite.";
      else if (/math domain error/.test(text)) translated = "Der Wert liegt au\u00dferhalb des erlaubten Bereichs dieser mathematischen Funktion.";
    } else if (type === "FileNotFoundError") {
      match = text.match(/['"]([^'"]+)['"]\s*$/);
      if (match) translated = `Die Datei \u201e${match[1]}\u201c wurde nicht gefunden. Pr\u00fcfe den Dateinamen und lade die Datei hoch.`;
    } else if (type === "ImportError" && (match = text.match(/cannot import name ['"]([^'"]+)['"] from ['"]([^'"]+)['"]/))) {
      translated = `Der Name \u201e${match[1]}\u201c konnte nicht aus dem Modul \u201e${match[2]}\u201c importiert werden.`;
    } else if (type === "pygame.error") {
      if (/video system not initialized/.test(text)) translated = "Das Pygame-Fenster ist nicht initialisiert oder wurde bereits geschlossen.";
      else if (/display Surface quit|Surface is not initialized/.test(text)) translated = "Die Pygame-Zeichenfl\u00e4che wurde geschlossen oder noch nicht erstellt.";
      else if ((match = text.match(/No file ['"]([^'"]+)['"] found/))) translated = `Die Bilddatei \u201e${match[1]}\u201c wurde nicht gefunden. Lade sie vor dem Start hoch.`;
    }
    const suggestion = text.match(/Did you mean:\s*(['"])(.+?)\1\?/);
    if (suggestion && translated) translated += ` Meintest du \u201e${suggestion[2]}\u201c?`;
    return translated || defaults[type] || "Bei der Ausf\u00fchrung ist ein Fehler aufgetreten. Weitere Angaben stehen im Original-Fehler.";
  }

  function format(type, message) {
    return `${titles[type] || "Python-Fehler"} (${type}): ${translate(type, message)}`;
  }
  function formatText(text) {
    const match = String(text).trim().match(/^([\w.]+):\s*([\s\S]*)$/);
    return match && Object.hasOwn(titles, match[1]) ? format(match[1], match[2]) : String(text);
  }
  const api = { titles, translate, format, formatText };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.NetbuchPythonErrors = api;
})(globalThis);
