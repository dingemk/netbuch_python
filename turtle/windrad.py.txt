from sas import *

class Windrad:
    def __init__(self, x_pos, y_pos, mast_breite, mast_hoehe, farbe):
        self.drehpunkt_x = x_pos + mast_breite / 2
        self.drehpunkt_y = y_pos - mast_hoehe

        mast = self.erzeuge_mast(
            x_pos, y_pos, mast_breite, mast_hoehe, farbe
        )

        self.windrad = Sprite(mast)

        radius = mast_breite * 2 / 5
        generator = Circle(
            self.drehpunkt_x - radius,
            self.drehpunkt_y - radius,
            radius,
            "white"
        )
        self.windrad.add(generator)

        self.rotor_sprite = self.erzeuge_rotor(
            self.drehpunkt_x,
            self.drehpunkt_y,
            mast_hoehe / 2
        )
        self.windrad.add(self.rotor_sprite)

    def erzeuge_mast(self, x, y, breite, hoehe, farbe):
        mast = Polygon(x, y, farbe)
        mast.add(breite, 0)
        mast.add(0.9 * breite, -hoehe)
        mast.add(0.1 * breite, -hoehe)
        return mast

    def erzeuge_rotor(self, x, y, laenge):
        rotor = Sprite()

        for winkel in (0, 120, 240):
            fluegel = Ellipse(
                x,
                y - laenge / 20,
                laenge,
                laenge / 10,
                "white"
            )
            fluegel.turn(x, y, winkel)
            rotor.add(fluegel)

        return rotor

    def drehe_rotor(self, geschwindigkeit):
        self.rotor_sprite.turn(
            self.drehpunkt_x,
            self.drehpunkt_y,
            geschwindigkeit
        )


def main():
    view = View(600, 400, "Windpark")
    view.setBackgroundColor("green")

    windrad1 = Windrad(150, 390, 20, 250, "red")
    windrad2 = Windrad(360, 350, 18, 200, "magenta")
    windrad3 = Windrad(520, 300, 10, 130, "yellow")

    while not view.keyPressed():
        windrad1.drehe_rotor(1)
        windrad2.drehe_rotor(1)
        windrad3.drehe_rotor(1)
        view.wait(20)


main()