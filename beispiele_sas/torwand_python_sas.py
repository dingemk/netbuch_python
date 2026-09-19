from sas import *


class Torwand:
    def __init__(self):
        self.view = View(800, 600, "Torwand")

        Rectangle(0, 0, 800, 600, "green")
        self.torwand_oben = Rectangle(720, 0, 20, 100, "blue")
        self.torwand_mitte = Rectangle(720, 190, 20, 281, "blue")
        self.torwand_unten = Rectangle(720, 540, 20, 60, "blue")
        Rectangle(0, 560, 800, 40, "red")

        self.loch_oben = Rectangle(720, 100, 72, 90, "yellow")
        self.loch_unten = Rectangle(720, 470, 72, 70, "yellow")

        self.ball = Circle(60, 500, 30, "magenta")

        self.pfeil = Polygon(60, 527, "pink")
        self.pfeil.add(40, 0)
        self.pfeil.add(40, -6)
        self.pfeil.add(60, 3)
        self.pfeil.add(40, 12)
        self.pfeil.add(40, 6)
        self.pfeil.add(0, 6)

        self.ergebnis = Text(50, 10, "", "red")
        self.ergebnis.setFontSansSerif(True, 20)

    def richtung_einstellen(self):
        while True:
            if self.view.keyUpPressed():
                self.pfeil.turn(-0.1)
            elif self.view.keyDownPressed():
                self.pfeil.turn(0.1)
            elif self.view.keyRightPressed():
                self.view.keyBufferDelete()
                return

            self.view.wait(10)

    def daneben(self):
        return (
            self.ball.intersects(self.torwand_oben)
            or self.ball.intersects(self.torwand_mitte)
            or self.ball.intersects(self.torwand_unten)
        )

    def treffer(self):
        return (
            self.loch_oben.getShapeX() < self.ball.getShapeX()
            and self.loch_oben.intersects(self.ball)
        ) or self.loch_unten.contains(self.ball)

    def rueckmeldung(self, getroffen):
        if getroffen:
            self.ergebnis.setText("Treffer!  n: neues Spiel    e: Ende")
        else:
            self.ergebnis.setText("Leider daneben.  n: neues Spiel    e: Ende")
        self.ergebnis.setHidden(False)

    def warte_auf_entscheidung(self):
        while True:
            if self.view.keyPressed("n"):
                self.view.keyBufferDelete()
                return True
            if self.view.keyPressed("e"):
                return False
            self.view.wait(10)

    def main(self):
        while True:
            self.richtung_einstellen()

            if 48 <= self.pfeil.getDirection() <= 90:
                self.ball.turnTo(self.pfeil.getDirection())

                while not self.treffer() and not self.daneben():
                    self.ball.move(4)
                    self.view.wait(10)

                self.rueckmeldung(self.treffer())

                if not self.warte_auf_entscheidung():
                    self.view.remove()
                    return

                self.ergebnis.setHidden(True)
                self.ball.moveTo(60, 500)


Torwand().main()
