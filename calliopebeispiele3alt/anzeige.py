# anzeigen.py – kleine Hilfsfunktionen für Calliope/micro:bit-Display


import calliopemini as c3



def zeige_bild(bild):
    """
    Zeigt ein Bild-Objekt (z.B. c3.Image.HAPPY) auf dem Display.
    """
    c3.display.show(bild)


def zeige_text(text):
    """
    Scrollt einen Text über das Display.
    """
    c3.display.scroll(str(text))