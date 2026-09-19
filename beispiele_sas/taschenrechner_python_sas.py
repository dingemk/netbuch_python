from sas import *
from sasio import Button, Label


class Taschenrechner:
    def __init__(self):
        self.gemerkte_zahl = 0.0
        self.gemerkter_operator = ""

    def berechne_unaer(self, zahl, operator):
        if operator == "VZ":
            return -zahl
        return zahl / 100

    def berechne(self, zahl1, zahl2, operator):
        if operator == "+":
            return zahl1 + zahl2
        if operator == "-":
            return zahl1 - zahl2
        if operator == "*":
            return zahl1 * zahl2
        if operator == "/":
            return zahl1 / zahl2
        return 0.0

    def bearbeite_eingabe(self, anzeige, rechenzeichen):
        if rechenzeichen == "VZ" or rechenzeichen == "%":
            self.gemerkte_zahl = self.berechne_unaer(anzeige, rechenzeichen)
        elif self.gemerkter_operator == "":
            self.gemerkte_zahl = anzeige
            if rechenzeichen != "=":
                self.gemerkter_operator = rechenzeichen
        else:
            self.gemerkte_zahl = self.berechne(
                self.gemerkte_zahl,
                anzeige,
                self.gemerkter_operator,
            )
            if rechenzeichen == "=":
                self.gemerkter_operator = ""
            else:
                self.gemerkter_operator = rechenzeichen
        return self.gemerkte_zahl

    def setze_zurueck(self):
        self.gemerkte_zahl = 0.0
        self.gemerkter_operator = ""


class TaschenrechnerGUI:
    def __init__(self):
        self.view = View(250, 350, "Taschenrechner")
        self.view.setBackgroundColor("blue")

        self.anzeige = Label(10, 10, 230, 30, "0", "white", True, self.view)

        self.tasten = {
            "AC": Button(10, 50, 50, 50, "AC", "white", self.view),
            "VZ": Button(70, 50, 50, 50, "±", "white", self.view),
            "%": Button(130, 50, 50, 50, "%", "white", self.view),
            "/": Button(190, 50, 50, 50, "/", "white", self.view),
            "7": Button(10, 110, 50, 50, "7", "white", self.view),
            "8": Button(70, 110, 50, 50, "8", "white", self.view),
            "9": Button(130, 110, 50, 50, "9", "white", self.view),
            "*": Button(190, 110, 50, 50, "*", "white", self.view),
            "4": Button(10, 170, 50, 50, "4", "white", self.view),
            "5": Button(70, 170, 50, 50, "5", "white", self.view),
            "6": Button(130, 170, 50, 50, "6", "white", self.view),
            "-": Button(190, 170, 50, 50, "-", "white", self.view),
            "1": Button(10, 230, 50, 50, "1", "white", self.view),
            "2": Button(70, 230, 50, 50, "2", "white", self.view),
            "3": Button(130, 230, 50, 50, "3", "white", self.view),
            "+": Button(190, 230, 50, 50, "+", "white", self.view),
            "0": Button(10, 290, 110, 50, "0", "white", self.view),
            ".": Button(130, 290, 50, 50, ".", "white", self.view),
            "=": Button(190, 290, 50, 50, "=", "white", self.view),
        }

        self.punkt_gesetzt = False
        self.neue_eingabe = True
        self.rechner = Taschenrechner()

    def zahl_aktion(self, ziffer):
        if self.neue_eingabe:
            self.anzeige.setText(ziffer)
            self.punkt_gesetzt = False
            self.neue_eingabe = False
        else:
            self.anzeige.setText(self.anzeige.getText() + ziffer)

    def punkt_aktion(self):
        if not self.punkt_gesetzt:
            if self.neue_eingabe:
                self.anzeige.setText("0.")
                self.neue_eingabe = False
            else:
                self.anzeige.setText(self.anzeige.getText() + ".")
            self.punkt_gesetzt = True

    def operation_aktion(self, operator):
        zahl = Tools.stringToFloat(self.anzeige.getText())
        ergebnis = self.rechner.bearbeite_eingabe(zahl, operator)
        self.anzeige.setText(str(ergebnis))
        self.neue_eingabe = operator not in ("VZ", "%")
        self.punkt_gesetzt = "." in self.anzeige.getText()

    def alles_loeschen(self):
        self.rechner.setze_zurueck()
        self.anzeige.setText("0")
        self.neue_eingabe = True
        self.punkt_gesetzt = False

    def main(self):
        while True:
            for ziffer in "0123456789":
                if self.tasten[ziffer].clicked():
                    self.zahl_aktion(ziffer)

            if self.tasten["."].clicked():
                self.punkt_aktion()

            for operator in ("VZ", "%", "/", "*", "-", "+", "="):
                if self.tasten[operator].clicked():
                    self.operation_aktion(operator)

            if self.tasten["AC"].clicked():
                self.alles_loeschen()

            self.view.wait(20)


TaschenrechnerGUI().main()
