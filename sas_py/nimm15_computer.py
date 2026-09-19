from sas import *
from sasio import Button, Label

class NimSpiel:
    def __init__(self): self.neuesSpiel()
    def neuesSpiel(self): self.anzahl = 15
    def ziehen(self, n):
        if 1 <= n <= min(3, self.anzahl): self.anzahl -= n
    def computerZug(self):
        weg = self.anzahl % 4
        if weg != 1: weg = (weg + 3) % 4
        weg = max(1, min(weg, self.anzahl))
        Tools.message("Computer nimmt " + str(weg), "Computerzug"); self.ziehen(weg)

view = View(200, 300, "Nimm 15 gegen Computer"); view.setBackgroundColor("lightgray")
spiel = NimSpiel()
anzahl = Label(10, 10, 180, 30, "Steinanzahl: 15", "lightgray", view=view)
ausgabe = Label(20, 170, 160, 30, "Du bist am Zug", "lightgray", view=view)
buttons = [Button(50, 50+i*40, 100, 25, f"Nimm {i+1}", "yellow", view) for i in range(3)]
neu = Button(20, 240, 160, 20, "Neues Spiel", "red", view)
ende = Button(20, 270, 160, 20, "Programm beenden", "red", view)

def anzeigen(text="Du bist am Zug"):
    anzahl.setText("Steinanzahl: " + str(spiel.anzahl)); ausgabe.setText(text)

while True:
    for i, button in enumerate(buttons):
        if button.clicked() and spiel.anzahl:
            spiel.ziehen(i+1)
            if spiel.anzahl == 0: anzeigen("Du hast verloren")
            else:
                spiel.computerZug(); anzeigen("Du hast gewonnen" if spiel.anzahl == 0 else "Du bist am Zug")
    if neu.clicked(): spiel.neuesSpiel(); anzeigen()
    if ende.clicked(): break
    view.wait(10)
