from sas import *
from sasio import Button, StringFileTools


class Position:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class Kachel:
    def __init__(self, x, y, breite, hoehe, farbe):
        self.x = x
        self.y = y
        self.farbe = farbe
        self.hindernis = False
        self.rechteck = Rectangle(
            x * breite + 1,
            y * hoehe + 1,
            breite - 2,
            hoehe - 2,
            farbe,
        )

    def setze_farbe(self, farbe):
        self.rechteck.setColor(farbe)

    def setze_hindernis(self, farbe):
        self.hindernis = True
        self.rechteck.setColor(farbe)

    def entferne_hindernis(self):
        self.hindernis = False
        self.rechteck.setColor(self.farbe)

    def clicked(self):
        return self.rechteck.mousePressed()


class Rasterflaeche:
    def __init__(self, anzahl_x, anzahl_y, pixel_breite, pixel_hoehe, farbe):
        self.anzahl_x = anzahl_x
        self.anzahl_y = anzahl_y
        self.kachel_breite = int(pixel_breite) // anzahl_x
        self.kachel_hoehe = int(pixel_hoehe) // anzahl_y
        Rectangle(
            0,
            0,
            self.kachel_breite * anzahl_x,
            self.kachel_hoehe * anzahl_y,
            "rgb(200,200,200)",
        )
        self.kacheln = [
            [
                Kachel(x, y, self.kachel_breite, self.kachel_hoehe, farbe)
                for y in range(anzahl_y)
            ]
            for x in range(anzahl_x)
        ]

    def setze_hindernis(self, x, y, farbe):
        if self.ist_innen(x, y):
            self.kacheln[x][y].setze_hindernis(farbe)

    def entferne_hindernis(self, x, y):
        if self.ist_innen(x, y):
            self.kacheln[x][y].entferne_hindernis()

    def ist_innen(self, x, y):
        return 0 <= x < self.anzahl_x and 0 <= y < self.anzahl_y

    def gib_klick_kachel(self):
        for x in range(self.anzahl_x):
            for y in range(self.anzahl_y):
                if self.kacheln[x][y].clicked():
                    return Position(x, y)
        return Position(-1, -1)


class SudokuFeld:
    def __init__(self, position, loesung, fix):
        x = position.x
        y = position.y
        Rectangle(x * 50 + 3, y * 50 + 3, 44, 44, "white")

        self.zahl = Text(x * 50 + 13, y * 50 + 4, "0", "black")
        self.zahl.setFontMonospaced(False, 40)
        self.zahl.setHidden(True)

        self.hilfen = []
        for index in range(9):
            hilfe = Text(
                x * 50 + 8 + (index % 3) * 15,
                y * 50 + 5 + (index // 3) * 15,
                str(index + 1),
                "black",
            )
            hilfe.setFontMonospaced(False, 10)
            hilfe.setHidden(True)
            self.hilfen.append(hilfe)

        self.loesung = str(loesung)
        self.fix = bool(fix)
        if self.fix:
            self.zahl.setText(self.loesung)
            self.zahl.setFontColor("blue")
            self.zahl.setFontMonospaced(True, 40)
            self.zahl.setHidden(False)

    def zeige_verstecke_zahl(self, zahl):
        bisher = Tools.stringToInt(self.zahl.getText())
        self.zahl.setText("0" if zahl == bisher else str(zahl))
        leer = self.zahl.getText() == "0"
        self.zahl.setHidden(leer)
        if not leer:
            self.zahl.setFontColor("black")
        for hilfe in self.hilfen:
            hilfe.setHidden(True)

    def zeige_verstecke_hilfe(self, zahl_index):
        if self.zahl.getHidden():
            hilfe = self.hilfen[zahl_index]
            hilfe.setHidden(not hilfe.getHidden())

    def ist_richtig(self):
        return not self.zahl.getHidden() and self.zahl.getText() == self.loesung


class Spielfeld(Rasterflaeche):
    def __init__(self):
        super().__init__(9, 9, 450, 450, "white")

        for y, hoehe in ((0, 2), (149, 3), (299, 3), (448, 2)):
            Rectangle(0, y, 450, hoehe, "black")
        for x, breite in ((0, 2), (149, 3), (299, 3), (448, 2)):
            Rectangle(x, 0, breite, 450, "black")

        sudokus = [
            line for line in StringFileTools.loadFileInStringArray("sudoku.sud")
            if line.strip()
        ]
        if not sudokus:
            raise ValueError("Die Datei sudoku.sud enthält keine Sudokus.")
        daten = sudokus[Tools.randomNumber(0, len(sudokus) - 1)]
        if len(daten) < 162:
            raise ValueError("Ein Sudoku in sudoku.sud ist unvollständig.")

        self.felder = []
        for index in range(81):
            x = index % 9
            y = index // 9
            kennzeichen = daten[index * 2]
            loesung = daten[index * 2 + 1]
            self.felder.append(
                SudokuFeld(Position(x, y), loesung, kennzeichen == "#")
            )

    def _index(self, position):
        return position.y * 9 + position.x

    def bearbeite_hilfe(self, position, zahl):
        self.felder[self._index(position)].zeige_verstecke_hilfe(zahl - 1)

    def bearbeite_zahl(self, position, zahl):
        self.felder[self._index(position)].zeige_verstecke_zahl(zahl)

    def ist_fix(self, position):
        return self.felder[self._index(position)].fix

    def pruefen(self):
        falsch = sum(not feld.ist_richtig() for feld in self.felder)
        if falsch == 0:
            Tools.message("Alle Zahlen sind richtig!", "Sudoku gelöst")
            return True
        Tools.message(
            f"Es sind noch {falsch} Felder leer oder falsch.",
            "Sudoku prüfen",
        )
        return False


class Sudoku:
    def __init__(self):
        self.view = View(451, 550, "Sudoku")
        self.spielfeld = Spielfeld()

        self.zahl_buttons = [
            Button(5 + index * 49, 455, 45, 45, str(index + 1), "rgb(255,246,143)", self.view)
            for index in range(9)
        ]
        self.hilfen_button = Button(5, 505, 140, 40, "Hilfen", "rgb(191,239,255)", self.view)
        self.zahlen_button = Button(154, 505, 140, 40, "Zahlen", "rgb(191,239,255)", self.view)
        self.pruefen_button = Button(304, 505, 140, 40, "Prüfen", "rgb(191,239,255)", self.view)

        self.hilfe_modus = True
        self.hilfen_button.setActivated(False)
        self.markierung = self._erstes_freies_feld()
        self.spielfeld.setze_hindernis(
            self.markierung.x, self.markierung.y, "pink"
        )

    def _erstes_freies_feld(self):
        for y in range(9):
            for x in range(9):
                position = Position(x, y)
                if not self.spielfeld.ist_fix(position):
                    return position
        raise ValueError("Das Sudoku besitzt kein freies Feld.")

    def kachel_aktion(self, position):
        if self.spielfeld.ist_fix(position):
            return
        self.spielfeld.entferne_hindernis(self.markierung.x, self.markierung.y)
        self.spielfeld.setze_hindernis(position.x, position.y, "pink")
        self.markierung = position

    def main(self):
        while True:
            position = self.spielfeld.gib_klick_kachel()
            if position.x != -1:
                self.kachel_aktion(position)

            for index, button in enumerate(self.zahl_buttons):
                if button.clicked():
                    if self.hilfe_modus:
                        self.spielfeld.bearbeite_hilfe(self.markierung, index + 1)
                    else:
                        self.spielfeld.bearbeite_zahl(self.markierung, index + 1)

            if self.hilfen_button.clicked():
                self.hilfe_modus = True
                self.hilfen_button.setActivated(False)
                self.zahlen_button.setActivated(True)

            if self.zahlen_button.clicked():
                self.hilfe_modus = False
                self.hilfen_button.setActivated(True)
                self.zahlen_button.setActivated(False)

            if self.pruefen_button.clicked():
                self.spielfeld.pruefen()

            self.view.wait(10)


Sudoku().main()
