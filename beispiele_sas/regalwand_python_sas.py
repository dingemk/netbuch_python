from sas import *
from sasio import Textfield


class Grundelement:
    PIXEL_PRO_RASTER_BREITE = 40
    PIXEL_PRO_RASTER_HOEHE = 48
    SOCKELHOEHE = 10

    def __init__(self, raster_breite, raster_hoehe, farbe):
        self.raster_breite = raster_breite
        self.raster_hoehe = raster_hoehe
        self.farbe = farbe
        self.grafik = Sprite()

        sockel = self.rechteck_mit_rand(
            raster_breite * self.PIXEL_PRO_RASTER_BREITE,
            self.SOCKELHOEHE,
            0,
            farbe,
        )
        korpus = self.rechteck_mit_rand(
            raster_breite * self.PIXEL_PRO_RASTER_BREITE,
            raster_hoehe * self.PIXEL_PRO_RASTER_HOEHE + 1,
            4,
            farbe,
        )
        sockel.move(0, raster_hoehe * self.PIXEL_PRO_RASTER_HOEHE)
        self.grafik.add(sockel)
        self.grafik.add(korpus)

    def rechteck_mit_rand(self, breite, hoehe, rand, farbe):
        element = Sprite()
        element.add(Rectangle(0, 0, breite, hoehe, "black"))
        element.add(Rectangle(1, 1, breite - 2, hoehe - 2, farbe))

        # Bei sehr flachen Bauteilen, zum Beispiel einem 4 Pixel hohen
        # Regalbrett, ist kein weiterer Innenrahmen möglich. Rechtecke mit
        # negativer Breite oder Höhe würden nur kleine Endstücke zeichnen.
        if breite <= 2 * rand + 2 or hoehe <= 2 * rand + 2:
            return element

        element.add(Rectangle(rand, rand, breite - 2 * rand, hoehe - 2 * rand, "black"))
        element.add(
            Rectangle(
                rand + 1,
                rand + 1,
                breite - 2 * rand - 2,
                hoehe - 2 * rand - 2,
                farbe,
            )
        )
        return element

    def gib_grafik(self):
        return self.grafik

    def hoehe_in_pixel(self):
        return self.SOCKELHOEHE + self.PIXEL_PRO_RASTER_HOEHE * self.raster_hoehe

    def breite_in_pixel(self):
        return self.PIXEL_PRO_RASTER_BREITE * self.raster_breite

    def setze_position(self, x, y):
        self.grafik.moveTo(x, y)


class Regal(Grundelement):
    def __init__(self, x, y, breite, hoehe, farbe):
        super().__init__(breite, hoehe, farbe)
        for i in range(hoehe - 1):
            brett = self.rechteck_mit_rand(self.breite_in_pixel() - 8, 4, 4, farbe)
            brett.moveTo(4, self.PIXEL_PRO_RASTER_HOEHE * (i + 1))
            self.gib_grafik().add(brett)
        self.setze_position(x, y)


class Schrank(Grundelement):
    def __init__(self, x, y, breite, hoehe, farbe):
        super().__init__(breite, hoehe, farbe)
        tuer_breite = self.breite_in_pixel() / 2 - 4
        tuer_hoehe = self.hoehe_in_pixel() - self.SOCKELHOEHE - 7

        tuer_links = self.rechteck_mit_rand(tuer_breite, tuer_hoehe, 0, farbe)
        tuer_links.add(Circle(tuer_breite * 0.8, hoehe * self.PIXEL_PRO_RASTER_HOEHE / 2 - 2, 2, "black"))
        tuer_links.moveTo(4, 4)
        self.gib_grafik().add(tuer_links)

        tuer_rechts = self.rechteck_mit_rand(tuer_breite, tuer_hoehe, 0, farbe)
        tuer_rechts.add(Circle(tuer_breite * 0.2, hoehe * self.PIXEL_PRO_RASTER_HOEHE / 2 - 2, 2, "black"))
        tuer_rechts.moveTo(self.breite_in_pixel() / 2, 4)
        self.gib_grafik().add(tuer_rechts)
        self.setze_position(x, y)


class Regalstring:
    def __init__(self, text):
        self.text = text

    def ist_regalstring(self):
        return (
            len(self.text) == 4
            and self.text[0] in "124"
            and self.text[1] in "124"
            and self.text[2] in "sr"
            and self.text[3] in "gwr"
        )

    def gib_breite(self):
        return Tools.stringToInt(self.text[0])

    def gib_hoehe(self):
        return Tools.stringToInt(self.text[1])

    def gib_element(self):
        return self.text[2]

    def gib_farbe(self):
        return {"w": "white", "r": "red", "g": "yellow"}[self.text[3]]


class Regalwand:
    WANDHOEHE = 250

    def __init__(self):
        self.view = View(800, 300, "Schrankwand")
        Rectangle(0, 0, 800, self.WANDHOEHE, "rgb(200,200,200)")
        self.elemente = []
        self.raster_breite = 0
        self.x_naechstes = 0
        self.textfeld = Textfield(5, 260, 50, 20, "24sr", self.view)

    def neues_element(self, breite, hoehe, typ, farbe):
        y = self.WANDHOEHE - hoehe * Grundelement.PIXEL_PRO_RASTER_HOEHE - Grundelement.SOCKELHOEHE
        if typ == "r":
            element = Regal(self.x_naechstes, y, breite, hoehe, farbe)
        else:
            element = Schrank(self.x_naechstes, y, breite, hoehe, farbe)
        self.elemente.append(element)
        self.raster_breite += breite
        self.x_naechstes += breite * Grundelement.PIXEL_PRO_RASTER_BREITE

    def main(self):
        self.textfeld.setActivated(True)
        while self.raster_breite < 20:
            if self.textfeld.enterPressed():
                regalstring = Regalstring(self.textfeld.getText())
                if regalstring.ist_regalstring():
                    self.neues_element(
                        regalstring.gib_breite(),
                        regalstring.gib_hoehe(),
                        regalstring.gib_element(),
                        regalstring.gib_farbe(),
                    )
                self.textfeld.deleteText()
                self.textfeld.setActivated(True)
            self.view.wait(50)


Regalwand().main()
