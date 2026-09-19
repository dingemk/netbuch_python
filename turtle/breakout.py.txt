from sas import *


class Breakout:
    def __init__(self):
        self.view = View(600, 400, "Breakout")

        self.ball = Circle(295, 195, 10, "blue")
        self.ball.setDirection(Tools.randomNumber(1, 44))

        self.bande_links = Rectangle(0, 0, 10, 400, "black")
        self.bande_rechts = Rectangle(590, 0, 10, 400, "black")
        self.bande_oben = Rectangle(0, 0, 600, 10, "black")
        self.bande_unten = Rectangle(0, 390, 600, 10, "red")

        self.schlaeger = Rectangle(200, 355, 50, 5, "green")

        self.hindernisse = []
        for i in range(25):
            hindernis = Rectangle(40 + i * 20, 100, 10, 10, "orange")
            self.hindernisse.append(hindernis)

    def aendere_richtung(self, richtung):
        if richtung == 1 or richtung == 3:
            self.ball.setDirection(360 - self.ball.getDirection())
        elif richtung == 0:
            self.ball.setDirection(180 - self.ball.getDirection())
        elif richtung == 2:
            self.ball.setDirection(
                180
                - self.ball.getDirection()
                + Tools.randomNumber(1, 5)
            )

    def gib_hindernis_index(self):
        index = -1
        for i in range(len(self.hindernisse)):
            if self.ball.intersects(self.hindernisse[i]):
                index = i
        return index

    def main(self):
        while not self.ball.intersects(self.bande_unten):
            if self.view.keyLeftPressed():
                self.schlaeger.move(-10)

            if self.view.keyRightPressed():
                self.schlaeger.move(10)

            if self.ball.intersects(self.bande_oben):
                self.aendere_richtung(0)

            if self.ball.intersects(self.bande_links):
                self.aendere_richtung(1)

            if self.ball.intersects(self.bande_rechts):
                self.aendere_richtung(3)

            if self.ball.intersects(self.schlaeger):
                self.aendere_richtung(2)

            index = self.gib_hindernis_index()
            if index != -1:
                self.aendere_richtung(2)
                self.hindernisse[index].setHidden(True)

            self.ball.move(5)
            self.view.wait(20)


Breakout().main()
