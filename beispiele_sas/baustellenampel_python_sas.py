from sas import *
from math import sqrt


class Position:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class Weg:
    def __init__(self, x, y):
        self.punkte = [Position(x, y)]
        self.aktuelle_position = 0

    def wegpunkt_hinzufuegen(self, x, y):
        if len(self.punkte) < 6:
            self.punkte.append(Position(x, y))

    def gib_naechsten_wegpunkt(self):
        punkt = self.punkte[self.aktuelle_position]
        self.aktuelle_position += 1
        return punkt

    def ist_letzter_wegpunkt(self):
        return self.aktuelle_position == len(self.punkte)


class Auto:
    def __init__(self, farbe, nordrichtung, view):
        self.nordrichtung = nordrichtung
        self.view = view
        datei = f"auto{farbe}.png"
        self.bild = Picture(0, 0, 160, 80, datei)
        self.bild.turnTo(0 if nordrichtung else 180)

    def positioniere(self, position):
        dx = position.x - self.bild.getCenterX()
        dy = position.y - self.bild.getCenterY()
        richtung = Tools.getDirection(
            self.bild.getCenterX(), self.bild.getCenterY(),
            position.x, position.y,
        )
        abstand = sqrt(dx * dx + dy * dy)
        self.bild.turnTo(richtung)
        self.bild.move(abstand)
        self.bild.turnTo(0 if self.nordrichtung else 180)

    def bewege_auf_position(self, position):
        dx = position.x - self.bild.getCenterX()
        dy = position.y - self.bild.getCenterY()
        richtung = Tools.getDirection(
            self.bild.getCenterX(), self.bild.getCenterY(),
            position.x, position.y,
        )
        abstand = sqrt(dx * dx + dy * dy)
        self.bild.turnTo(richtung)
        for _ in range(100):
            self.bild.move(abstand / 100)
            self.view.wait(20)
        self.bild.turnTo(0 if self.nordrichtung else 180)


class Ampelanzeige:
    def __init__(self, x, y):
        gehaeuse = Rectangle(x, y, 24, 64, "black")
        self.rotes_licht = Circle(x + 4, y + 4, 8, "red")
        self.gelbes_licht = Circle(x + 4, y + 24, 8, "white")
        self.gruenes_licht = Circle(x + 4, y + 44, 8, "white")
        self.ampelbild = Sprite(gehaeuse)
        self.ampelbild.add(self.rotes_licht)
        self.ampelbild.add(self.gelbes_licht)
        self.ampelbild.add(self.gruenes_licht)

    def rot(self):
        self.rotes_licht.setColor("red")
        self.gelbes_licht.setColor("white")
        self.gruenes_licht.setColor("white")

    def gelb(self):
        self.rotes_licht.setColor("white")
        self.gelbes_licht.setColor("yellow")
        self.gruenes_licht.setColor("white")

    def gruen(self):
        self.rotes_licht.setColor("white")
        self.gelbes_licht.setColor("white")
        self.gruenes_licht.setColor("green")

    def rotgelb(self):
        self.rotes_licht.setColor("red")
        self.gelbes_licht.setColor("yellow")
        self.gruenes_licht.setColor("white")

    def drehe(self):
        self.ampelbild.turn(180)


class Ampel:
    def __init__(self, x, y, rot_oben, view):
        self.view = view
        self.anzeige = Ampelanzeige(x, y)
        if not rot_oben:
            self.anzeige.drehe()

    def schalte_rot(self):
        self.anzeige.gelb()
        self.view.wait(1000)
        self.anzeige.rot()
        self.view.wait(1000)

    def schalte_gruen(self):
        self.anzeige.rotgelb()
        self.view.wait(1000)
        self.anzeige.gruen()
        self.view.wait(1000)


class Baustellenampel:
    ALLEROT = 5000

    def __init__(self):
        self.view = View(450, 680, "Baustellenampel")
        self.view.setBackgroundColor("green")

        Rectangle(100, 0, 200, 680, "rgb(80,80,80)")
        Rectangle(100, 190, 80, 160, "rgb(190,5,0)")
        for i in range(7):
            Rectangle(196, 10 + 100 * i, 8, 50, "white")
        Rectangle(210, 450, 90, 8, "white")
        Rectangle(100, 130, 90, 8, "white")

        self.ampel1 = Ampel(285, 370, True, self.view)
        self.ampel2 = Ampel(95, 190, False, self.view)
        self.auto1 = Auto("rot", True, self.view)
        self.auto2 = Auto("gelb", False, self.view)

        self.weg1 = Weg(250, 545)
        for punkt in [(250, 420), (250, 295), (250, 170), (250, 45), (250, -80)]:
            self.weg1.wegpunkt_hinzufuegen(*punkt)

        self.weg2 = Weg(150, 45)
        for punkt in [(250, 170), (250, 295), (150, 420), (150, 545), (150, 670)]:
            self.weg2.wegpunkt_hinzufuegen(*punkt)

        self.auto1.positioniere(self.weg1.gib_naechsten_wegpunkt())
        self.auto2.positioniere(self.weg2.gib_naechsten_wegpunkt())

    def main(self):
        self.view.wait(self.ALLEROT)
        self.ampel1.schalte_gruen()
        while True:
            self.auto1.bewege_auf_position(self.weg1.gib_naechsten_wegpunkt())
            if self.weg1.ist_letzter_wegpunkt():
                break

        self.ampel1.schalte_rot()
        self.view.wait(self.ALLEROT)
        self.ampel2.schalte_gruen()
        while True:
            self.auto2.bewege_auf_position(self.weg2.gib_naechsten_wegpunkt())
            if self.weg2.ist_letzter_wegpunkt():
                break

        self.ampel2.schalte_rot()
        self.view.wait(5000)


Baustellenampel().main()
