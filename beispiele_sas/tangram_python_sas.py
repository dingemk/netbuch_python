from sas import *


class Tangram:
    def __init__(self):
        self.view = View(350, 500, "Tangram")
        self.view.setBackgroundColor("black")

        Rectangle(200, 100, 120, 120, "white")

        anleitung = Text(130, 450, "Mit Mausklick drehen.", "red")
        anleitung.setFontSansSerif(True, 12)

        anleitung2 = Text(
            130,
            470,
            "Mit 'u' Parallelogramm umdrehen",
            "red",
        )
        anleitung2.setFontSansSerif(True, 12)

        self.grundfiguren = [
            self.dreieck_gross(10, 80, "magenta"),
            self.dreieck_gross(10, 160, "red"),
            self.dreieck_mittel(10, 240, "green"),
            self.dreieck_klein(10, 290, "blue"),
            self.dreieck_klein(10, 340, "deepskyblue"),
            self.raute(10, 390, "lightgray"),
            self.parallelogramm(10, 470, "yellow"),
        ]

    def dreieck_gross(self, x, y, farbe):
        figur = Polygon(x, y, farbe)
        figur.add(120, 0)
        figur.add(60, -60)
        return figur

    def dreieck_mittel(self, x, y, farbe):
        figur = Polygon(x, y, farbe)
        figur.add(60, 0)
        figur.add(60, -60)
        return figur

    def dreieck_klein(self, x, y, farbe):
        figur = Polygon(x, y, farbe)
        figur.add(60, 0)
        figur.add(30, -30)
        return figur

    def raute(self, x, y, farbe):
        figur = Polygon(x, y, farbe)
        figur.add(30, -30)
        figur.add(60, 0)
        figur.add(30, 30)
        return figur

    def parallelogramm(self, x, y, farbe):
        figur = Polygon(x, y, farbe)
        figur.add(60, 0)
        figur.add(90, -30)
        figur.add(30, -30)
        return figur

    def angeklickte_figur(self):
        for index, figur in enumerate(self.grundfiguren):
            if figur.mouseClicked():
                return index
        return None

    def gedrueckte_figur(self):
        for index, figur in enumerate(self.grundfiguren):
            if figur.mousePressed():
                return index
        return None

    def main(self):
        gezogene_figur = None
        abstand_x = 0
        abstand_y = 0

        while True:
            if self.view.keyPressed("q"):
                self.view.remove()
                return

            if self.view.keyPressed("u"):
                self.grundfiguren[6].flipHorizontal()
                self.view.keyBufferDelete()

            index = self.angeklickte_figur()
            if index is not None:
                self.grundfiguren[index].turn(45)

            if gezogene_figur is None:
                index = self.gedrueckte_figur()
                if index is not None:
                    gezogene_figur = index
                    figur = self.grundfiguren[index]
                    abstand_x = figur.getMouseX() - figur.getShapeX()
                    abstand_y = figur.getMouseY() - figur.getShapeY()

            if gezogene_figur is not None:
                figur = self.grundfiguren[gezogene_figur]

                if self.view.mouseDragged():
                    figur.moveTo(
                        figur.getMouseX() - abstand_x,
                        figur.getMouseY() - abstand_y,
                    )

                if self.view.mouseReleased():
                    gezogene_figur = None

            self.view.wait(10)


Tangram().main()
