from sas import *


class Sonnensystem:
    def __init__(self):
        self.view = View(1000, 1000, "Sonnensystem")
        self.view.setBackgroundColor("black")

        self.sonne = Circle(450, 450, 50, "yellow")
        self.erde = Circle(613, 485, 12, "blue")
        self.jupiter = Circle(240, 470, 30, "orange")
        self.saturn = Circle(790, 475, 25, "green")
        self.merkur = Circle(425, 490, 5, "lightgray")
        self.venus = Circle(580, 492, 14, "red")
        self.mars = Circle(660, 490, 10, "magenta")
        self.uranus = Circle(105, 475, 25, "pink")
        self.neptun = Circle(55, 480, 22, "cyan")

    def starte_simulation(self):
        while not self.view.keyPressed():
            sonne_x = self.sonne.getCenterX()
            sonne_y = self.sonne.getCenterY()

            self.erde.turn(sonne_x, sonne_y, 1)
            self.jupiter.turn(sonne_x, sonne_y, 2)
            self.saturn.turn(sonne_x, sonne_y, 3)
            self.merkur.turn(sonne_x, sonne_y, -1)
            self.venus.turn(sonne_x, sonne_y, 2)
            self.mars.turn(sonne_x, sonne_y, -2)
            self.uranus.turn(sonne_x, sonne_y, 2)
            self.neptun.turn(sonne_x, sonne_y, -3)

            self.view.wait(30)


sonnensystem = Sonnensystem()
sonnensystem.starte_simulation()
