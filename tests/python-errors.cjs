const assert = require("node:assert/strict");
const errors = require("../lib/python-errors.js");

const cases = [
  ["SyntaxError", "expected ':'", /Doppelpunkt/],
  ["SyntaxError", "'(' was never closed", /Klammer \(.*nicht geschlossen/],
  ["SyntaxError", "unterminated string literal (detected at line 2)", /Zeichenkette.*nicht geschlossen/],
  ["IndentationError", "expected an indented block after 'if' statement on line 1", /Programmblock/],
  ["IndentationError", "unexpected indent", /unerwartet/],
  ["TabError", "inconsistent use of tabs and spaces in indentation", /Tabs und Leerzeichen/],
  ["NameError", "name 'cken' is not defined. Did you mean: 'ecken'?", /cken.*nicht definiert.*Meintest du.*ecken/],
  ["UnboundLocalError", "cannot access local variable 'screen' where it is not associated with a value", /screen.*noch keinen Wert/],
  ["TypeError", "unsupported operand type(s) for +: 'int' and 'str'", /Operator \+.*int.*str/],
  ["TypeError", "'str' object cannot be interpreted as an integer", /ganze Zahl/],
  ["TypeError", "'int' object is not callable", /keine aufrufbare Funktion/],
  ["TypeError", "'int' object is not iterable", /Schleife iteriert/],
  ["TypeError", "'NoneType' object is not subscriptable", /eckigen Klammern/],
  ["TypeError", "draw() missing 1 required positional argument: 'screen'", /fehlen/],
  ["ValueError", "invalid literal for int() with base 10: 'abc'", /ganze Zahl/],
  ["ValueError", "could not convert string to float: '3,14'", /Dezimaltrennzeichen/],
  ["ValueError", "not enough values to unpack (expected 2, got 1)", /weniger Werte/],
  ["IndexError", "list index out of range", /erste Index ist 0/],
  ["KeyError", "'player'", /player.*nicht vorhanden/],
  ["ZeroDivisionError", "division by zero", /Division durch 0/],
  ["ModuleNotFoundError", "No module named 'missing'", /missing.*nicht gefunden/],
  ["ImportError", "cannot import name 'oops' from 'math'", /oops.*math.*importiert/],
  ["AttributeError", "module 'math' has no attribute 'oops'", /oops/],
  ["AttributeError", "'list' object has no attribute 'push'", /push/],
  ["FileNotFoundError", "[Errno 2] No such file or directory: 'pacman.png'", /pacman.png.*nicht gefunden/],
  ["pygame.error", "No file 'pacman.png' found in working directory '/home/pyodide'.", /Bilddatei.*pacman.png/],
  ["pygame.error", "video system not initialized", /nicht initialisiert/],
  ["RecursionError", "maximum recursion depth exceeded", /Abbruchbedingung/],
  ["UnknownError", "third-party error", /Original-Fehler/],
  ["JsException", "RangeError: Turtle-Koordinaten: goto() erwartet zwei endliche Zahlen.", /Turtle-Koordinaten: goto\(\) erwartet zwei endliche Zahlen/],
  ["pyodide.ffi.JsException", "TypeError: Turtle-Koordinaten: goto() erwartet ein Koordinatenpaar.", /Turtle-Koordinaten: goto\(\) erwartet ein Koordinatenpaar/],
];
for (const [type, raw, expected] of cases) assert.match(errors.translate(type, raw), expected, type);
assert.match(errors.format("NameError", "name 'x' is not defined"), /Name nicht definiert \(NameError\).*x/);
assert.equal(errors.formatText("Bereit"), "Bereit");
assert.equal(errors.formatText("print output: hello"), "print output: hello");
assert.match(errors.formatText("pygame.error: video system not initialized"), /Pygame-Fehler.*nicht initialisiert/);
console.log(`${cases.length} German Python error translations and message formatting: OK`);
