from sas import *
from sasio import StringFileTools

class Auto:
    def __init__(self): self.bild = Picture(0, 0, 50, 25, "autorot.png")
    def zumStart(self, x, y, winkel): self.bild.moveTo(x, y); self.bild.turnTo(winkel)
    def fahre(self, strecke): self.bild.move(strecke)
    def lenkeRechts(self): self.bild.turn(5)
    def lenkeLinks(self): self.bild.turn(-5)

class Rennstrecke:
    def __init__(self):
        self.bild = Picture(80, 0, "rennstrecke.png")
        self.ziellinie = Polygon(530, 92)
        self.ziellinie.add(2, 2); self.ziellinie.add(-42, 98); self.ziellinie.add(-44, 96)
        self.runde_zaehlen = False
    def aufStrecke(self, auto): return self.bild.intersects(auto.bild)
    def rundeGefahren(self, auto):
        if auto.bild.getShapeY() > 300: self.runde_zaehlen = True
        if auto.bild.intersects(self.ziellinie) and self.runde_zaehlen:
            self.runde_zaehlen = False; return True
        return False

class Autorennen:
    def __init__(self):
        self.view = View(800, 650, "Autorennen"); self.view.setBackgroundColor("green")
        self.strecke, self.auto = Rennstrecke(), Auto()
        self.auto.zumStart(440, 110, 114)
        self.runden = 3; self.anzeige = Text(600, 20, "Runden 3")
    def spielen(self):
        name = Tools.inputDialog("Geben Sie Ihren Namen an") or "Unbekannt"
        start = Tools.getStartTime()
        while not self.view.keyBackspacePressed() and self.runden > 0:
            if self.view.keyRightPressed(): self.auto.lenkeRechts()
            if self.view.keyLeftPressed(): self.auto.lenkeLinks()
            if self.view.keyUpPressed() and self.strecke.aufStrecke(self.auto): self.auto.fahre(5)
            if self.view.keyDownPressed(): self.auto.fahre(-5)
            if self.strecke.rundeGefahren(self.auto):
                self.runden -= 1; self.anzeige.setText("Runden " + str(self.runden))
            self.view.wait(20)
        zeit = Tools.getElapsedTimeString(start)
        Text(500, 550, "Gefahrene Zeit: " + zeit + " Sekunden")
        eintrag = name + "#" + zeit
        if StringFileTools.fileExists("highscoreAutorennen.txt"): StringFileTools.appendToDatei("highscoreAutorennen.txt", eintrag)
        else: StringFileTools.writeInFile("highscoreAutorennen.txt", eintrag)

Autorennen().spielen()
