from sas import *


class ZahlenTreffen:
    def __init__(self):
        self.view = View(600, 400, "Zahlen treffen")
        self.view.setBackgroundColor("white")

        Rectangle(50, 150, 500, 20, "green")

        self.zielscheibe = Sprite(Circle(280, 140, 20, "red"))
        self.zielscheibe.add(Circle(290, 150, 10, "white"))
        self.zielscheibe.add(Circle(297, 157, 3, "red"))

        null = Text(35, 150, "0", "black")
        null.setFontSansSerif(True, 16)

        hundert = Text(555, 150, "100", "black")
        hundert.setFontSansSerif(True, 16)

        self.zielzahl = Tools.randomNumber(0, 100)

        self.anleitung = Text(
            100,
            55,
            "Bewege die Zielscheibe zur Zahl " + str(self.zielzahl),
            "black",
        )
        self.anleitung.setFontSansSerif(True, 18)

        self.ergebnis = Text(100, 250, "", "blue")
        self.ergebnis.setFontSansSerif(True, 18)
        self.ergebnis.setHidden(True)

        Text(
            100,
            350,
            "n: neue Zahl    e: Spiel beenden",
            "black",
        )

    def zeigeNeuesZiel(self):
        self.zielzahl = Tools.randomNumber(0, 100)
        self.anleitung.setText(
            "Bewege die Zielscheibe zur Zahl " + str(self.zielzahl)
        )
        self.ergebnis.setHidden(True)

    def gibZiel(self):
        position = self.zielscheibe.getCenterX() - 50
        return round(position / 500 * 100)

    def zeigeErgebnis(self):
        getroffene_zahl = self.gibZiel()
        self.ergebnis.setText(
            "Du hast die Zahl " + str(getroffene_zahl) + " getroffen"
        )

    def main(self):
        wurde_gezogen = False

        while True:
            if self.zielscheibe.mouseDragged():
                wurde_gezogen = True
                self.ergebnis.setHidden(True)

                neue_mitte = self.zielscheibe.getMouseX()
                neue_mitte = max(50, min(550, neue_mitte))

                self.zielscheibe.moveTo(
                    neue_mitte - self.zielscheibe.getShapeWidth() / 2,
                    self.zielscheibe.getShapeY(),
                )

            if wurde_gezogen and self.zielscheibe.mouseReleased():
                self.zeigeErgebnis()
                self.ergebnis.setHidden(False)
                wurde_gezogen = False

            if self.view.keyPressed("n"):
                self.zeigeNeuesZiel()

            if self.view.keyPressed("e"):
                self.view.remove()
                break

            self.view.wait(10)


ZahlenTreffen().main()
