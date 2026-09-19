from sas import *


class Uhrzeit:
    def __init__(self, verschiebung):
        self.verschiebung = verschiebung

    def gib_stunde(self):
        return (Tools.getHour() + self.verschiebung) % 24

    def gib_minute(self):
        return Tools.getMinute()

    def gib_sekunde(self):
        return Tools.getSecond()

    def gib_zeit_string(self):
        return f"{self.gib_stunde():02d}:{self.gib_minute():02d}:{self.gib_sekunde():02d}"


class Digitalanzeige:
    def __init__(self, uhrzeit, x, y, ort, farbe):
        self.uhrzeit = uhrzeit
        Rectangle(x, y, 200, 80, farbe)
        Rectangle(x + 6, y + 5, 188, 35, "white")

        self.zeit_text = Text(x + 10, y + 1, uhrzeit.gib_zeit_string())
        self.zeit_text.setFontMonospaced(True, 30)
        zeit_breite = self.zeit_text.getShapeWidth()
        zeit_hoehe = self.zeit_text.getShapeHeight()
        self.zeit_text.moveTo(
            x + 6 + (188 - zeit_breite) / 2,
            y + 5 + (35 - zeit_hoehe) / 2,
        )

        ort_text = Text(x + 10, y + 40, ort)
        ort_text.setFontMonospaced(True, 30)
        ort_text.setFontColor("white")
        ort_breite = ort_text.getShapeWidth()
        ort_hoehe = ort_text.getShapeHeight()
        ort_text.moveTo(
            x + (200 - ort_breite) / 2,
            y + 40 + (40 - ort_hoehe) / 2,
        )

    def setze_zeit(self, uhrzeit):
        self.uhrzeit = uhrzeit
        self.zeit_text.setText(self.uhrzeit.gib_zeit_string())


class Digitaluhr:
    def __init__(self):
        self.view = View(250, 250, "Digitaluhr")
        self.ortszeit = Uhrzeit(0)
        self.zeit_new_york = Uhrzeit(-6)
        self.anzeige_ortszeit = Digitalanzeige(
            self.ortszeit, 25, 25, "Münster", "red"
        )
        self.anzeige_new_york = Digitalanzeige(
            self.zeit_new_york, 25, 125, "New York", "blue"
        )

    def main(self):
        while not self.view.keyPressed("q"):
            self.anzeige_ortszeit.setze_zeit(self.ortszeit)
            self.anzeige_new_york.setze_zeit(self.zeit_new_york)
            self.view.wait(1000)


Digitaluhr().main()
