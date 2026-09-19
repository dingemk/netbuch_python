from sas import *


class BaelleKlicken:
    ANZAHL_BAELLE = 10
    BREITE = 800
    HOEHE = 600
    GESCHWINDIGKEIT = 3
    RADIUS_MAX = 25
    RADIUS_MIN = 10

    def __init__(self):
        self.view = View(self.BREITE, self.HOEHE, "Bälle klicken")
        self.baelle = []
        self.anzahl_getroffen = 0

        for _ in range(self.ANZAHL_BAELLE):
            radius = Tools.randomNumber(self.RADIUS_MIN, self.RADIUS_MAX)
            x_position = Tools.randomNumber(0, self.BREITE - 2 * radius)
            y_position = Tools.randomNumber(-2 * radius, -self.HOEHE)
            self.baelle.append(
                Circle(x_position, y_position, radius, "red")
            )

        self.zeit = Text(10, 50, "", "black")
        self.zeit.setFontSansSerif(True, 24)
        self.zeit.setHidden(True)

    def alle_gefangen(self):
        return self.anzahl_getroffen == self.ANZAHL_BAELLE

    def main(self):
        start = Tools.getStartTime()

        while not self.alle_gefangen():
            for ball in self.baelle:
                if ball.getHidden():
                    continue

                if ball.getShapeY() > self.HOEHE:
                    ball.moveTo(
                        ball.getShapeX(),
                        ball.getShapeY() - self.HOEHE,
                    )

                ball.move(0, self.GESCHWINDIGKEIT)

                if ball.mousePressed():
                    ball.setHidden(True)
                    self.anzahl_getroffen += 1

            self.view.wait(20)

        vergangene_zeit = Tools.getElapsedTimeString(start)
        self.zeit.setText("Zeit: " + vergangene_zeit)
        self.zeit.setHidden(False)


BaelleKlicken().main()
