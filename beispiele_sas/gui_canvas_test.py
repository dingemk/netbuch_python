from sas import *
from sasio import Button, Label, Textfield


view = View(420, 240, "Grafische Benutzeroberfläche")
view.setBackgroundColor("lightgray")

Label(20, 20, 120, 35, "Dein Name:", "white")
eingabe = Textfield(150, 20, 240, 35, "", view)
eingabe2 = Textfield(150, 210, 240, 35, "", view)

anzeigen = Button(20, 75, 170, 45, "Text anzeigen", "lightgreen", view)
loeschen = Button(220, 75, 170, 45, "Löschen", "salmon", view)

ausgabe = Label(20, 145, 370, 50, "Noch keine Eingabe", "white")

eingabe.setActivated(True)

while True:
    if anzeigen.clicked() or eingabe.enterPressed():
        ausgabe.setText("Hallo " + eingabe.getText())

    if loeschen.clicked():
        Textfield.deleteActivatedText(view)
        ausgabe.setText("Noch keine Eingabe")

    view.wait(20)
