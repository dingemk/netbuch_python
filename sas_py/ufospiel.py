from sas import *


class Ufo:
    def __init__(self, view):
        self.view = view
        self.cockpit = Ellipse(380, 410, 60, 40, "blue")
        self.rumpf = Rectangle(370, 430, 80, 30, "red")

        self.fluegel1 = Polygon(370, 430, "green")
        self.fluegel1.add(-30, 15)
        self.fluegel1.add(0, 30)

        self.fluegel2 = self.fluegel1.clone()
        self.fluegel2.turn(180)
        self.fluegel2.moveTo(450, 430)

        self.ufo = Sprite(self.rumpf)
        self.ufo.add(self.cockpit)
        self.ufo.add(self.fluegel1)
        self.ufo.add(self.fluegel2)

    def bewege_links(self):
        self.ufo.move(-10, 0)

    def bewege_rechts(self):
        self.ufo.move(10, 0)

    def explodiere(self):
        winkel = Tools.randomNumber(-45, 70)
        self.rumpf.turnTo(winkel)
        self.cockpit.turnTo(winkel + 25)
        self.fluegel1.turnTo(winkel + 90)
        self.fluegel2.turnTo(winkel - 70)

        for _ in range(2000):
            self.rumpf.move(2)
            self.cockpit.move(2)
            self.fluegel1.move(2)
            self.fluegel2.move(1)
            self.view.wait(10)


class Asteroid:
    def __init__(self, ufo):
        self.ufo = ufo
        self.asteroid = Ellipse(-100, -100, 30, Tools.randomNumber(15, 30), "black")
        self.asteroid.loadTexture("Krater.jpg")
        self.zuruecksetzen()

    def bewege_dich(self):
        self.asteroid.move(0, 5)
        self.asteroid.turn(30)
        if self.asteroid.getShapeY() > 600:
            self.zuruecksetzen()
        if self.asteroid.intersects(self.ufo.ufo):
            self.ufo.explodiere()

    def zuruecksetzen(self):
        x = Tools.randomNumber(0, 800)
        y = Tools.randomNumber(-100, -500)
        self.asteroid.moveTo(x, y)


class Ufospiel:
    def __init__(self):
        self.view = View(800, 600, "Ufospiel")
        Picture(0, 0, 800, 600, "Sterne.jpg")
        self.ufo = Ufo(self.view)
        self.asteroiden = [Asteroid(self.ufo) for _ in range(3)]

    def main(self):
        while not self.view.keyPressed("e"):
            if self.view.keyLeftPressed():
                self.ufo.bewege_links()
            if self.view.keyRightPressed():
                self.ufo.bewege_rechts()

            for asteroid in self.asteroiden:
                asteroid.bewege_dich()

            self.view.wait(20)


Ufospiel().main()
