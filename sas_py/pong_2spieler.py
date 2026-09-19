from sas import *

class Schlaeger:
    def __init__(self, x, y):
        self.grafik = Rectangle(x, y, 10, 60, "white")
    def bewegeAuf(self, distanz):
        if self.grafik.getShapeY() >= 20:
            self.grafik.move(0, -distanz)
    def bewegeAb(self, distanz):
        if self.grafik.getShapeY() <= 520:
            self.grafik.move(0, distanz)
    def schlagen(self, ball):
        if self.grafik.intersects(ball.grafik):
            ball.richtungUmkehren()

class Ball:
    def __init__(self):
        self.grafik = Rectangle(394, 294, 12, 12, "white")
        self.neuerBall(bool(Tools.randomNumber(0, 1)))
    def neuerBall(self, rechts):
        self.grafik.moveTo(394, 294)
        winkel = Tools.randomNumber(36, 126)
        self.grafik.setDirection(winkel if rechts else 360 - winkel)
    def richtungUmkehren(self):
        self.grafik.setDirection(360 - self.grafik.getDirection())

class Pong:
    def __init__(self):
        self.view = View(800, 600, "Pong")
        Rectangle(0, 0, 800, 600, "black")
        self.oben = Rectangle(0, 0, 800, 20, "white")
        self.unten = Rectangle(0, 580, 800, 20, "white")
        for y in range(20, 590, 20): Rectangle(395, y, 10, 10, "white")
        self.ball = Ball()
        self.links, self.rechts = Schlaeger(50, 280), Schlaeger(740, 280)
        self.punkte_links = self.punkte_rechts = 0
        self.anzeige = Text(300, 40, "0 : 0", "white")
        self.anzeige.setFontSansSerif(True, 36)
    def spielen(self):
        while self.punkte_links < 9 and self.punkte_rechts < 9:
            self.ball.grafik.move(5)
            if self.ball.grafik.intersects(self.oben) or self.ball.grafik.intersects(self.unten):
                self.ball.grafik.setDirection(180 - self.ball.grafik.getDirection())
            self.links.schlagen(self.ball); self.rechts.schlagen(self.ball)
            if self.view.keyUpPressed(): self.rechts.bewegeAuf(10)
            if self.view.keyDownPressed(): self.rechts.bewegeAb(10)
            if self.view.keyPressed("q"): self.links.bewegeAuf(10)
            if self.view.keyPressed("a"): self.links.bewegeAb(10)
            if self.ball.grafik.getShapeX() > 800:
                self.punkte_links += 1; self.ball.neuerBall(True)
            elif self.ball.grafik.getShapeX() < -12:
                self.punkte_rechts += 1; self.ball.neuerBall(False)
            self.anzeige.setText(f"{self.punkte_links} : {self.punkte_rechts}")
            self.view.wait(15)

Pong().spielen()
