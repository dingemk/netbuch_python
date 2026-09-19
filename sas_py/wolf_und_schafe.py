from sas import *

class Position:
    def __init__(self, x, y): self.x, self.y = x, y

class Spielstein:
    def __init__(self, feld, x, y, farbe):
        self.feld, self.position = feld, Position(x, y)
        self.grafik = Circle(x * 50 + 4, y * 50 + 4, 21, farbe)
    def setze(self, pos):
        self.position = pos; self.grafik.moveTo(pos.x * 50 + 4, pos.y * 50 + 4)

class Spielfeld:
    def __init__(self):
        for x in range(8):
            for y in range(8): Rectangle(x * 50 + 1, y * 50 + 1, 48, 48, "white" if (x+y)%2 == 0 else "black")
        self.wolf = Spielstein(self, 4, 7, "red")
        self.schafe = [Spielstein(self, x, 0, "yellow") for x in (1, 3, 5, 7)]
    def belegt(self, p): return any(p.x == s.position.x and p.y == s.position.y for s in [self.wolf] + self.schafe)
    def erlaubt(self, stein, p):
        if not (0 <= p.x < 8 and 0 <= p.y < 8) or self.belegt(p): return False
        if abs(p.x-stein.position.x) != 1 or abs(p.y-stein.position.y) != 1: return False
        return stein is self.wolf or p.y > stein.position.y
    def wolfBlockiert(self):
        w = self.wolf.position
        return not any(self.erlaubt(self.wolf, Position(w.x+dx, w.y+dy)) for dx in (-1,1) for dy in (-1,1))

class WolfUndSchafe:
    def __init__(self):
        self.view = View(400, 450, "Wolf und Schafe")
        self.feld = Spielfeld(); self.wolf_am_zug = True
        self.info = Text(5, 415, "Wolf ist am Zug")
    def spielen(self):
        ausgewaehlt = None
        while True:
            kandidaten = [self.feld.wolf] if self.wolf_am_zug else self.feld.schafe
            if ausgewaehlt is None:
                for stein in kandidaten:
                    if stein.mouseDragged() if hasattr(stein, "mouseDragged") else stein.grafik.mouseDragged():
                        ausgewaehlt = stein; break
            if ausgewaehlt is not None and ausgewaehlt.grafik.mouseReleased():
                ziel = Position(int(ausgewaehlt.grafik.getCenterX() // 50), int(ausgewaehlt.grafik.getCenterY() // 50))
                alt = ausgewaehlt.position
                if self.feld.erlaubt(ausgewaehlt, ziel):
                    ausgewaehlt.setze(ziel); self.wolf_am_zug = not self.wolf_am_zug
                else: ausgewaehlt.setze(alt)
                if self.feld.wolf.position.y == 0: self.info.setText("Wolf hat gewonnen"); return
                if self.feld.wolfBlockiert(): self.info.setText("Schafe haben gewonnen"); return
                self.info.setText("Wolf ist am Zug" if self.wolf_am_zug else "Schafe sind am Zug")
                ausgewaehlt = None
            self.view.wait(20)

WolfUndSchafe().spielen()
