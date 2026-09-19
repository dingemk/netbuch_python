from sas import *
from sasio import StringFileTools

class Vogel:
    def __init__(self):
        self.bild = Picture(50, 278, 50, 44, "birdrotklein.png")
        self.bild.flipHorizontal()
    def bewegen(self, distanz): self.bild.move(0, distanz)
    def reset(self): self.bild.moveTo(50, 278)

class Hindernis:
    def __init__(self, x):
        oben = Tools.randomNumber(-400, -50)
        self.oben = Picture(x, oben, 50, 450, "rinde.png")
        self.unten = Picture(x, oben + 600, 50, 450, "rinde.png")
    def bewegen(self, dx): self.oben.move(dx, 0); self.unten.move(dx, 0)
    def kollision(self, vogel): return self.oben.intersects(vogel.bild) or self.unten.intersects(vogel.bild)

class SillyBird:
    def __init__(self):
        self.view = View(800, 600, "Vogel flieg")
        Picture(0, 0, 800, 600, "landschaft.png")
        self.vogel = Vogel()
        self.hindernisse = [Hindernis(300 + i * 220) for i in range(5)]
        self.punkte = 0
        self.anzeige = Text(5, 20, "Punkte: 0", "red")
    def spielen(self):
        while True:
            self.vogel.bewegen(7)
            if self.view.keyUpPressed(): self.vogel.bewegen(-12)
            for h in self.hindernisse:
                h.bewegen(-2)
                if h.oben.getShapeX() < -50:
                    h.oben.move(1100, 0); h.unten.move(1100, 0)
                    self.punkte += 1; self.anzeige.setText("Punkte: " + str(self.punkte))
                if h.kollision(self.vogel):
                    Tools.message("Punkte: " + str(self.punkte), "Spiel beendet")
                    return
            self.view.wait(30)

SillyBird().spielen()
