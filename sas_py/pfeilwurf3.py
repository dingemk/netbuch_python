from sas import *

view = View(600, 400, "Dart-Spiel")
spielfeld = Rectangle(0, 0, 600, 400, "yellow")
pfeil = Sprite(Rectangle(10, 5, 50, 5, "blue"))
spitze = Polygon(60, 0, "blue")
spitze.add(20, 7.5)
spitze.add(0, 15)
pfeil.add(spitze)
ziel = Rectangle(590, 125, 10, 150, "green")
Text(300, 370, "Werfen mit 'w'", "red")

def fuehreAus():
    while not view.keyPressed("w"):
        pfeil.move(0, 5)
        if not spielfeld.contains(pfeil):
            pfeil.moveTo(10, 5)
        view.wait(10)
    while spielfeld.contains(pfeil) and not pfeil.intersects(ziel):
        pfeil.move(5, 0)
        view.wait(10)
    Text(300, 10, "Treffer" if pfeil.intersects(ziel) else "Leider daneben", "red")

fuehreAus()
