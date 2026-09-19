from sas import *
from sasio import Button


HELLBRAUN = "rgb(255,127,36)"
HELLBLAU = "rgb(99,184,255)"
BRAUN = "rgb(139,69,19)"
SPIELFARBEN = ["green", "red", "blue", "yellow", HELLBLAU, "magenta"]


class Spielfeld:
    def __init__(self):
        self.view = View(270, 700, "Mastermind")
        Rectangle(0, 0, 270, 660, BRAUN)

        self.eingabecode = []
        for reihe in range(12):
            aktuelle_reihe = []
            for spalte in range(4):
                kreis = Circle(
                    110 + 50 * (spalte - 1),
                    610 - 50 * reihe,
                    20,
                    HELLBRAUN,
                )
                aktuelle_reihe.append(kreis)
            self.eingabecode.append(aktuelle_reihe)

        self.code = []
        for spalte in range(4):
            self.code.append(
                Circle(110 + 50 * (spalte - 1), 10, 20, HELLBRAUN)
            )

        self.sichtblende = Rectangle(0, 0, 270, 50, "red")

        self.ergebnisse = []
        for reihe in range(12):
            y = 610 - 50 * (reihe - 1)
            self.ergebnisse.append(
                [
                    Circle(10, y - 26, 6, HELLBRAUN),
                    Circle(30, y - 26, 6, HELLBRAUN),
                    Circle(10, y - 46, 6, HELLBRAUN),
                    Circle(30, y - 46, 6, HELLBRAUN),
                ]
            )

        self.pruefen = Button(90, 670, 90, 20, "prüfen", "green", self.view)
        self.reihennummer = Text(5, 665, "1", "black")
        self.reihennummer.setFontSansSerif(True, 30)

    def naechste_farbe(self, aktuelle_farbe):
        if aktuelle_farbe == HELLBRAUN:
            return SPIELFARBEN[0]
        if aktuelle_farbe in SPIELFARBEN:
            index = SPIELFARBEN.index(aktuelle_farbe)
            return SPIELFARBEN[(index + 1) % len(SPIELFARBEN)]
        return SPIELFARBEN[0]

    def farben_waehlen(self, reihe):
        self.reihennummer.setText(str(reihe + 1))
        while True:
            for kreis in self.eingabecode[reihe]:
                if kreis.mouseClicked():
                    kreis.setColor(self.naechste_farbe(kreis.getColor()))

            if self.pruefen.clicked():
                return

            self.view.wait(10)

    def erzeuge_code(self):
        for kreis in self.code:
            kreis.setColor(SPIELFARBEN[Tools.randomNumber(0, 5)])

    def anzahl_position_und_farbe_richtig(self, reihe):
        return sum(
            self.eingabecode[reihe][index].getColor() == self.code[index].getColor()
            for index in range(4)
        )

    def anzahl_nur_farbe_richtig(self, reihe):
        code_haeufigkeit = [0] * len(SPIELFARBEN)
        eingabe_haeufigkeit = [0] * len(SPIELFARBEN)

        for index in range(4):
            code_farbe = self.code[index].getColor()
            eingabe_farbe = self.eingabecode[reihe][index].getColor()
            if code_farbe == eingabe_farbe:
                continue
            if code_farbe in SPIELFARBEN:
                code_haeufigkeit[SPIELFARBEN.index(code_farbe)] += 1
            if eingabe_farbe in SPIELFARBEN:
                eingabe_haeufigkeit[SPIELFARBEN.index(eingabe_farbe)] += 1

        return sum(
            min(code_haeufigkeit[index], eingabe_haeufigkeit[index])
            for index in range(len(SPIELFARBEN))
        )

    def zeige_ergebnis(self, reihe, schwarz, weiss):
        for index in range(schwarz):
            self.ergebnisse[reihe][index].setColor("black")
        for index in range(schwarz, schwarz + weiss):
            self.ergebnisse[reihe][index].setColor("white")

    def zeige_loesung(self):
        self.sichtblende.setHidden(True)


class Mastermind:
    def __init__(self):
        self.spielfeld = Spielfeld()

    def main(self):
        self.spielfeld.erzeuge_code()
        erraten = False

        for reihe in range(12):
            self.spielfeld.farben_waehlen(reihe)
            schwarz = self.spielfeld.anzahl_position_und_farbe_richtig(reihe)
            weiss = self.spielfeld.anzahl_nur_farbe_richtig(reihe)
            self.spielfeld.zeige_ergebnis(reihe, schwarz, weiss)
            if schwarz == 4:
                erraten = True
                break

        if erraten:
            Tools.message("Aufgabe gelöst", "Herzlichen Glückwunsch")
        else:
            Tools.message("Leider nicht gelöst", "Mastermind")
        self.spielfeld.zeige_loesung()


Mastermind().main()
