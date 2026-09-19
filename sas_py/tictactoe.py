from sas import *

class Spielfeld:
    def __init__(self):
        self.felder = [[0 for _ in range(3)] for _ in range(3)]
        self.kacheln = [[Rectangle(x * 130 + 2, y * 130 + 2, 126, 126, "white") for y in range(3)] for x in range(3)]
    def freiesFeld(self, x, y): return self.felder[x][y] == 0
    def setze(self, x, y, spieler):
        self.felder[x][y] = spieler
        cx, cy = x * 130 + 65, y * 130 + 65
        if spieler == 1:
            a = Rectangle(cx - 45, cy - 5, 90, 10, "red"); a.turn(cx, cy, 45)
            b = Rectangle(cx - 45, cy - 5, 90, 10, "red"); b.turn(cx, cy, -45)
        else:
            Circle(cx - 42, cy - 42, 42, "blue")
            Circle(cx - 32, cy - 32, 32, "white")
    def gewonnen(self, s):
        linien = [[(x, y) for x in range(3)] for y in range(3)] + [[(x, y) for y in range(3)] for x in range(3)]
        linien += [[(i, i) for i in range(3)], [(i, 2-i) for i in range(3)]]
        return any(all(self.felder[x][y] == s for x, y in linie) for linie in linien)
    def voll(self): return all(self.felder[x][y] for x in range(3) for y in range(3))

class TicTacToe:
    def __init__(self):
        self.view = View(400, 440, "TicTacToe")
        self.view.setBackgroundColor("gray")
        self.feld = Spielfeld()
        self.info = Text(10, 410, "Kreuz beginnt")
    def spielen(self):
        spieler = 1
        while True:
            if self.view.mouseClicked():
                x, y = self.view.getMouseX() // 130, self.view.getMouseY() // 130
                if 0 <= x < 3 and 0 <= y < 3 and self.feld.freiesFeld(x, y):
                    self.feld.setze(x, y, spieler)
                    if self.feld.gewonnen(spieler):
                        self.info.setText(("Kreuz" if spieler == 1 else "Kreis") + " gewinnt")
                        return
                    if self.feld.voll(): self.info.setText("Unentschieden"); return
                    spieler = 3 - spieler
                    self.info.setText(("Kreuz" if spieler == 1 else "Kreis") + " ist am Zug")
            self.view.wait(20)

TicTacToe().spielen()
