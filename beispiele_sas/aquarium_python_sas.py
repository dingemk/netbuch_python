from sas import *


class Fisch:
    def __init__(self):
        self.bild = Picture(200, 170, 76, 60, "fisch.png")

    def reset(self):
        self.bild.moveTo(200, 170)

    def bewege(self, distanz):
        self.bild.move(distanz)
        self._wende_am_rand(distanz)

    def drehe_nach(self, x, y):
        alte_richtung = self.bild.getDirection()
        neue_richtung = Tools.getDirection(
            self.bild.getCenterX(), self.bild.getCenterY(), x, y
        )
        self.bild.turnTo(neue_richtung)
        self._ausrichten(alte_richtung, neue_richtung)

    def _wende_am_rand(self, distanz):
        richtung = self.bild.getDirection()
        if self.bild.getShapeX() < 0 or self.bild.getShapeX() + self.bild.getShapeWidth() > 800:
            self.bild.turnTo(360 - richtung)
            self.bild.move(2 * distanz)
            self._ausrichten(richtung, self.bild.getDirection())
        elif self.bild.getShapeY() < 40 or self.bild.getShapeY() + self.bild.getShapeHeight() > 400:
            self.bild.turnTo(180 - richtung)
            self.bild.move(2 * distanz)
            self._ausrichten(richtung, self.bild.getDirection())

    def _ausrichten(self, alte_richtung, neue_richtung):
        if alte_richtung <= 180 and neue_richtung >= 180:
            self.bild.turn(270 - neue_richtung)
            self.bild.flipVertical()
            self.bild.turn(neue_richtung - 270)
        elif alte_richtung >= 180 and neue_richtung <= 180:
            self.bild.turn(90 - neue_richtung)
            self.bild.flipVertical()
            self.bild.turn(neue_richtung - 90)


class Hai:
    def __init__(self):
        self.bild = Picture(800, 150, 400, 200, "hai.png")
        self.bild.flipHorizontal()

    def reset(self):
        self.bild.moveTo(800, 150)

    def bewege(self, distanz):
        self.bild.move(-distanz, 0)
        if self.bild.getShapeX() + self.bild.getShapeWidth() < 0:
            self._zuruecksetzen()

    def _zuruecksetzen(self):
        self.bild.moveTo(800, Tools.randomNumber(50, 200))

    def frisst(self, fisch):
        return self.bild.intersects(fisch.bild)


class Plankton:
    def __init__(self, x, y, vorlage):
        self.bild = vorlage.clone()
        self.bild.moveTo(x, y)

    def bewege(self, distanz):
        self.bild.move(-distanz)
        if self.bild.getShapeX() < -20:
            self.bild.move(800, 0)

    def entferne(self):
        self.bild.setHidden(True)

    def wird_gefressen(self, fisch):
        return fisch.bild.contains(self.bild)


class Futter:
    def __init__(self, anzahl):
        self.maximale_anzahl = anzahl
        self.vorlage = Picture(200, -100, 20, 10, "plankton.png")
        self.plankton = []
        self.reset()

    def reset(self):
        for plankton in self.plankton:
            plankton.entferne()
        self.plankton = []
        for _ in range(self.maximale_anzahl):
            x = Tools.randomNumber(30, 770)
            y = Tools.randomNumber(60, 340)
            self.plankton.append(Plankton(x, y, self.vorlage))

    def entferne(self, index):
        self.plankton[index].entferne()
        del self.plankton[index]

    def bewege(self, distanz):
        for plankton in self.plankton:
            plankton.bewege(distanz)

    def suche_futter(self, fisch):
        for index, plankton in enumerate(self.plankton):
            if plankton.wird_gefressen(fisch):
                return index
        return -1


class Aquarium:
    def __init__(self):
        self.view = View(800, 400, "Aquarium")
        self.punktanzeige = Text(5, 10, "Punkte: 0", "blue")
        self.punktanzeige.setFontSansSerif(True, 30)
        self.spielfeld = Picture(0, 40, 800, 360, "aquarium.png")
        self.futter = Futter(50)
        self.fisch = Fisch()
        self.hai = Hai()
        self.punkte = 0

    def neues_spiel(self):
        self.futter.reset()
        self.fisch.reset()
        self.hai.reset()
        self.punkte = 0
        self.punktanzeige.setText("Punkte: 0")

    def spiele_runde(self):
        while not self.view.keyPressed("q") and self.punkte < 50:
            self.fisch.bewege(4)
            self.hai.bewege(2)
            self.futter.bewege(1)

            if self.spielfeld.mousePressed():
                self.fisch.drehe_nach(
                    self.spielfeld.getMouseX(),
                    self.spielfeld.getMouseY(),
                )

            if self.hai.frisst(self.fisch):
                Tools.message("Du hast das Spiel verloren", "Meldung")
                return False

            plankton_index = self.futter.suche_futter(self.fisch)
            if plankton_index >= 0:
                self.futter.entferne(plankton_index)
                self.punkte += 1
                self.punktanzeige.setText("Punkte: " + str(self.punkte))

            self.view.wait(10)

        if self.punkte == 50:
            Tools.message(
                "Herzlichen Glückwunsch, du hast das Spiel gewonnen",
                "Meldung",
            )
            return False
        return True

    def main(self):
        while True:
            mit_q_beendet = self.spiele_runde()
            if mit_q_beendet:
                return
            if not Tools.confirmDialog("Noch ein Spiel?", "Aquarium"):
                return
            self.neues_spiel()


Aquarium().main()
