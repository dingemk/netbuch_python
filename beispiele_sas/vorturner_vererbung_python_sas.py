from sas import *


class Turner:
    def __init__(self, x, y, winkel_arme, winkel_aenderung):
        self.x = x
        self.y = y
        self.winkel_arme = winkel_arme
        self.winkel_aenderung = winkel_aenderung

        rumpf = Rectangle(x - 3, y - 18, 6, 100, "red")
        self.figur = Sprite(rumpf)
        self.figur.add(Circle(x - 18, y - 54, 18, "red"))

        bein_links = Rectangle(x - 3, y + 82, 6, 110, "red")
        bein_rechts = bein_links.clone()
        bein_links.turn(x, y + 82, -10)
        bein_rechts.turn(x, y + 82, 10)
        self.figur.add(bein_rechts)
        self.figur.add(bein_links)

        self.arm_links = Rectangle(x - 3, y, 6, 90, "red")
        self.arm_rechts = self.arm_links.clone()
        self.arm_links.turn(x, y, -winkel_arme)
        self.arm_rechts.turn(x, y, winkel_arme)
        self.figur.add(self.arm_links)
        self.figur.add(self.arm_rechts)

    def bewege_arme(self, minimaler_winkel, maximaler_winkel):
        if self.winkel_arme > maximaler_winkel or self.winkel_arme < minimaler_winkel:
            self.winkel_aenderung = -self.winkel_aenderung
        self.arm_links.turn(self.x, self.y, -self.winkel_aenderung)
        self.arm_rechts.turn(self.x, self.y, self.winkel_aenderung)
        self.winkel_arme += self.winkel_aenderung


class TurnerMitBall(Turner):
    def __init__(self, x, y, winkel_arme, winkel_aenderung):
        super().__init__(x, y, winkel_arme, winkel_aenderung)
        mittelpunkt_x = self.arm_rechts.getCenterX()
        mittelpunkt_y = self.arm_rechts.getCenterY()
        self.ball = Circle(mittelpunkt_x - 15, mittelpunkt_y - 15, 15, "blue")
        self.ball.turnTo(-180 + self.winkel_arme)
        self.ball.move(45)

    def bewege_arme(self, minimaler_winkel, maximaler_winkel):
        super().bewege_arme(minimaler_winkel, maximaler_winkel)
        self.ball.move(0, -4 * self.winkel_aenderung)


class TurnerMitHantel(Turner):
    def __init__(self, x, y, winkel_arme, winkel_aenderung):
        super().__init__(x, y, winkel_arme, winkel_aenderung)
        mittelpunkt_x = self.arm_links.getCenterX()
        mittelpunkt_y = self.arm_links.getCenterY()

        self.hantel_links = Sprite()
        self.hantel_links.add(Rectangle(mittelpunkt_x - 10, mittelpunkt_y - 3, 20, 6, "green"))
        self.hantel_links.add(Circle(mittelpunkt_x - 12, mittelpunkt_y - 5, 5, "green"))
        self.hantel_links.add(Circle(mittelpunkt_x + 8, mittelpunkt_y - 5, 5, "green"))
        self.hantel_links.turn(-self.winkel_arme)
        self.hantel_links.setDirection(180 - self.winkel_arme)
        self.hantel_links.move(40)

        self.hantel_rechts = self.hantel_links.clone()
        self.hantel_rechts.flipHorizontal()
        self.hantel_rechts.move(2 * (x - self.hantel_links.getCenterX()), 0)

    def bewege_arme(self, minimaler_winkel, maximaler_winkel):
        super().bewege_arme(minimaler_winkel, maximaler_winkel)
        self.hantel_links.turn(self.x, self.y, -self.winkel_aenderung)
        self.hantel_rechts.turn(self.x, self.y, self.winkel_aenderung)


class Vorturner:
    def __init__(self):
        self.view = View(800, 450, "Turnverein")
        Rectangle(0, 400, 800, 50, "blue")
        self.figuren = [
            Turner(100, 210, 60, 2),
            TurnerMitHantel(300, 210, 90, 3),
            TurnerMitHantel(500, 210, 30, 4),
            TurnerMitBall(700, 210, 60, 3),
        ]

    def main(self):
        while not self.view.keyPressed("q"):
            self.figuren[0].bewege_arme(50, 135)
            self.figuren[1].bewege_arme(90, 120)
            self.figuren[2].bewege_arme(10, 135)
            self.figuren[3].bewege_arme(60, 120)
            self.view.wait(50)


Vorturner().main()
