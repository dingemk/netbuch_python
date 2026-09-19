from sas import *
from sasio import Button, Label, Textfield, StringFileTools

class Ratewort:
    def __init__(self): self.woerter = StringFileTools.loadFileInStringArray("woerter.txt")
    def gibWort(self, laenge):
        zeile = self.woerter[laenge-3] if 3 <= laenge <= 10 else self.woerter[4]
        auswahl = zeile.split()
        return auswahl[Tools.randomNumber(0, len(auswahl)-1)]

class WortRaten:
    BUCHSTABEN = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ"
    def __init__(self):
        self.view = View(890, 220, "Wörter raten"); self.view.setBackgroundColor("lightgray")
        self.buttons = [Button(10+i*30, 180, 26, 25, b, "yellow", self.view) for i, b in enumerate(self.BUCHSTABEN)]
        self.neu = Button(20, 15, 100, 30, "Neues Wort", "red", self.view)
        self.versuche_label = Label(740, 15, 140, 30, "Versuche: 0", "lightgray", view=self.view)
        Label(300, 130, 80, 30, "Lösung:", "lightgray", view=self.view)
        self.loesung = Textfield(380, 130, 160, 30, "", self.view)
        self.ratewort = ""; self.felder = []; self.versuche = 0
    def neuesWort(self):
        for feld in self.felder: feld.setHidden(True)
        try: laenge = int(Tools.inputDialog("Anzahl der Buchstaben (mindestens 3)") or "0")
        except ValueError: laenge = 0
        if laenge < 3: return False
        self.ratewort = Ratewort().gibWort(laenge).upper(); self.versuche = 8
        self.felder = [Label((890-40*laenge)/2+i*40, 65, 30, 30, "", "white", view=self.view) for i in range(laenge)]
        self.loesung.deleteText(); self.versuche_label.setText("Versuche: 8"); return True
    def spielen(self):
        if not self.neuesWort(): return
        while True:
            if self.neu.clicked() and not self.neuesWort(): return
            for i, button in enumerate(self.buttons):
                if button.clicked() and self.versuche:
                    buchstabe = self.BUCHSTABEN[i]; self.versuche -= 1
                    for j, zeichen in enumerate(self.ratewort):
                        if zeichen == buchstabe: self.felder[j].setText(zeichen)
                    self.versuche_label.setText("Versuche: " + str(self.versuche))
            erraten = all(self.felder[i].getText() == z for i, z in enumerate(self.ratewort)) or self.loesung.getText().upper() == self.ratewort
            if erraten: Tools.message("Wort erraten", "Glückwunsch"); self.neuesWort()
            elif self.versuche == 0: Tools.message("Lösung: " + self.ratewort, "Leider verloren"); self.neuesWort()
            self.view.wait(20)

WortRaten().spielen()
