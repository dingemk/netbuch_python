from sas import *


class Uhrzeit:
    def __init__(self, verschiebung):
        self.verschiebung = verschiebung

    def gib_stunde(self):
        return Tools.getHour() + self.verschiebung

    def gib_minute(self):
        return Tools.getMinute()

    def gib_sekunde(self):
        return Tools.getSecond()


class Analoganzeige:
    def __init__(self, uhrzeit, x, y, ort, farbe):
        self.mittelpunkt_x = x + 100
        self.mittelpunkt_y = y + 100
        Rectangle(x, y, 200, 240, farbe)
        self._zeichne_ziffernblatt(x, y)
        self.uhrzeit = uhrzeit

        ort_text = Text(x + 10, y + 200, ort)
        ort_text.setFontColor("white")
        ort_text.setFontMonospaced(True, 36)
        breite = ort_text.getShapeWidth()
        ort_text.moveTo(x + (200 - breite) / 2, y + 200)

    def _zeichne_ziffernblatt(self, x, y):
        Circle(x + 10, y + 10, 90, "black")
        Circle(x + 15, y + 15, 85, "white")

        strich = Rectangle(self.mittelpunkt_x - 2, y + 15, 5, 15, "black")
        for _ in range(3):
            strich = strich.clone()
            strich.turn(self.mittelpunkt_x, self.mittelpunkt_y, 90)

        kleiner_strich = Rectangle(self.mittelpunkt_x - 1, y + 15, 3, 10, "black")
        kleiner_strich.turn(self.mittelpunkt_x, self.mittelpunkt_y, 30)
        for _ in range(11):
            kleiner_strich = kleiner_strich.clone()
            kleiner_strich.turn(self.mittelpunkt_x, self.mittelpunkt_y, 30)

        self.minutenzeiger = Rectangle(
            self.mittelpunkt_x - 1, self.mittelpunkt_y - 75, 3, 75, "black"
        )
        self.sekundenzeiger = Rectangle(
            self.mittelpunkt_x, self.mittelpunkt_y - 75, 1, 75, "black"
        )
        self.stundenzeiger = Rectangle(
            self.mittelpunkt_x - 1, self.mittelpunkt_y - 55, 3, 55, "black"
        )

    def setze_zeit(self, uhrzeit):
        self.uhrzeit = uhrzeit
        stunde = self.uhrzeit.gib_stunde() % 12
        minute = self.uhrzeit.gib_minute()
        sekunde = self.uhrzeit.gib_sekunde()

        self.stundenzeiger.reset()
        self.minutenzeiger.reset()
        self.sekundenzeiger.reset()
        self.stundenzeiger.turn(
            self.mittelpunkt_x, self.mittelpunkt_y, stunde * 30 + minute * 0.5
        )
        self.minutenzeiger.turn(self.mittelpunkt_x, self.mittelpunkt_y, minute * 6)
        self.sekundenzeiger.turn(self.mittelpunkt_x, self.mittelpunkt_y, sekunde * 6)


class Analoguhr:
    def __init__(self):
        self.view = View(500, 300, "Analoguhr")
        self.ortszeit = Uhrzeit(0)
        self.zeit_new_york = Uhrzeit(-6)
        self.anzeige_ortszeit = Analoganzeige(
            self.ortszeit, 25, 25, "Münster", "red"
        )
        self.anzeige_new_york = Analoganzeige(
            self.zeit_new_york, 250, 25, "New York", "blue"
        )

    def main(self):
        while not self.view.keyPressed("q"):
            self.anzeige_ortszeit.setze_zeit(self.ortszeit)
            self.anzeige_new_york.setze_zeit(self.zeit_new_york)
            self.view.wait(1000)


Analoguhr().main()
