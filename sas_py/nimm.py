from sas import *
from sasio import Textfield

class Schale:
    def __init__(self, x, y, breite):
        self.x, self.y, self.breite = x, y, breite
        Rectangle(x, y, breite, breite, "black")
        self.chips = []
    def hinzu(self, chip):
        n = len(self.chips); self.chips.append(chip)
        chip.moveTo(self.x + 10 + (n % 4)*20, self.y + 10 + (n // 4)*20)
    def entferne(self, n):
        for chip in self.chips[-n:]: chip.setHidden(True)
        del self.chips[-n:]

class Spielfeld:
    def __init__(self, view):
        self.view = view; self.schalen = []; self.felder = []
        Text(350, 40, "NIM", "red").setFontSerif(True, 32)
        for i in range(5):
            Text(55+i*150, 120, "Schale " + str(i+1))
            self.schalen.append(Schale(50+i*150, 150, 100))
            self.felder.append(Textfield(85+i*150, 270, 35, 25, "", view))
        Text(50, 310, "Eingabefeld klicken, Anzahl eingeben und Enter drücken")
        for _ in range(40):
            frei = [s for s in self.schalen if len(s.chips) < 15]
            frei[Tools.randomNumber(0, len(frei)-1)].hinzu(Circle(0, 0, 8, "red"))
    def spielBeendet(self): return sum(len(s.chips) for s in self.schalen) == 0
    def ziehen(self):
        while True:
            for i, feld in enumerate(self.felder):
                if feld.enterPressed():
                    try: n = int(feld.getText())
                    except ValueError: n = 0
                    feld.deleteText()
                    if 0 < n <= len(self.schalen[i].chips): self.schalen[i].entferne(n); return
                    Tools.message("Kein korrekter Zug", "Fehler")
            self.view.wait(20)

class Computer:
    def __init__(self, feld): self.feld = feld
    def computerZug(self):
        mengen = [len(s.chips) for s in self.feld.schalen]; nim_summe = 0
        for n in mengen: nim_summe ^= n
        zug = None
        for i, n in enumerate(mengen):
            ziel = n ^ nim_summe
            if ziel < n: zug = (i, n-ziel); break
        if zug is None:
            i = next(i for i, n in enumerate(mengen) if n); zug = (i, 1)
        Tools.message(f"Der Computer nimmt {zug[1]} Chips aus Schale {zug[0]+1}", "Computerzug")
        self.feld.schalen[zug[0]].entferne(zug[1])

class NIM:
    def __init__(self):
        self.view = View(800, 400, "NIM"); self.feld = Spielfeld(self.view); self.computer = Computer(self.feld)
    def spielen(self):
        while True:
            self.feld.ziehen()
            if self.feld.spielBeendet(): Tools.message("Du hast gewonnen", "Gewinner"); return
            self.computer.computerZug()
            if self.feld.spielBeendet(): Tools.message("Der Computer hat gewonnen", "Gewinner"); return

NIM().spielen()
