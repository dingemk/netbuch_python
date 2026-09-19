from sas import *
from sasio import StringFileTools

ANZAHL_BAELLE = 20
BREITE, HOEHE = 800, 600
view = View(BREITE, HOEHE, "Bälle klicken")
view.setBackgroundColor("blue")
baelle = []
for _ in range(ANZAHL_BAELLE):
    radius = Tools.randomNumber(10, 25)
    baelle.append(Circle(Tools.randomNumber(0, BREITE - 2 * radius),
                         Tools.randomNumber(-HOEHE, -2 * radius), radius, "red"))
zeit = Text(10, 50, "", "yellow")
zeit.setHidden(True)

def speichern(dateiname, datensatz):
    if StringFileTools.fileExists(dateiname):
        StringFileTools.appendToDatei(dateiname, datensatz)
    else:
        StringFileTools.writeInFile(dateiname, datensatz)

def highScore(dateiname):
    eintraege = StringFileTools.loadFileInStringArray(dateiname)
    werte = []
    for eintrag in eintraege:
        if "#" in eintrag:
            name, wert = eintrag.rsplit("#", 1)
            try:
                werte.append((float(wert.replace(",", ".")), name))
            except ValueError:
                pass
    if werte:
        beste_zeit, name = min(werte)
        Tools.message(f"{name} {beste_zeit}", "Bestzeit")

def fuehreAus():
    getroffen = 0
    start = Tools.getStartTime()
    name = Tools.inputDialog("Geben Sie Ihren Namen an") or "Unbekannt"
    while getroffen < ANZAHL_BAELLE:
        for ball in baelle:
            if ball.getHidden():
                continue
            if ball.getShapeY() > HOEHE:
                ball.moveTo(ball.getShapeX(), ball.getShapeY() - HOEHE)
            ball.move(0, 3)
            if ball.mousePressed():
                ball.setHidden(True)
                getroffen += 1
        view.wait(20)
    stop = Tools.getElapsedTimeString(start)
    zeit.setText("Zeit: " + stop + " Sekunden")
    zeit.setHidden(False)
    speichern("highscoreKlicken.txt", name + "#" + stop)
    highScore("highscoreKlicken.txt")

fuehreAus()
