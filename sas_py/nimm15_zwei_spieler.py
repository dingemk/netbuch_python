from sas import *
from sasio import Button, Label

class NimSpiel:
    def __init__(self): self.neuesSpiel()
    def neuesSpiel(self): self.anzahl, self.spieler1 = 15, True
    def ziehen(self, n):
        if 1 <= n <= min(3, self.anzahl): self.anzahl -= n; self.spieler1 = not self.spieler1
    def sieger(self): return (1 if self.spieler1 else 2) if self.anzahl == 0 else 0

class NimGUI:
    def __init__(self):
        self.view = View(200, 300, "Nimm 15"); self.view.setBackgroundColor("lightgray")
        self.spiel = NimSpiel()
        self.anzahl = Label(10, 10, 180, 30, "Steinanzahl: 15", "lightgray", view=self.view)
        self.ausgabe = Label(20, 170, 160, 30, "Spieler 1 zieht", "lightgray", view=self.view)
        self.buttons = [Button(50, 50 + i*40, 100, 25, f"Nimm {i+1}", "yellow", self.view) for i in range(3)]
        self.neu = Button(20, 240, 160, 20, "Neues Spiel", "red", self.view)
        self.ende = Button(20, 270, 160, 20, "Programm beenden", "red", self.view)
    def anzeigen(self):
        self.anzahl.setText("Steinanzahl: " + str(self.spiel.anzahl))
        s = self.spiel.sieger()
        self.ausgabe.setText("Gewinner: Spieler " + str(s) if s else ("Spieler 1 zieht" if self.spiel.spieler1 else "Spieler 2 zieht"))
    def spielen(self):
        while True:
            for i, button in enumerate(self.buttons):
                if button.clicked(): self.spiel.ziehen(i+1); self.anzeigen()
            if self.neu.clicked(): self.spiel.neuesSpiel(); self.anzeigen()
            if self.ende.clicked(): return
            self.view.wait(10)

NimGUI().spielen()
