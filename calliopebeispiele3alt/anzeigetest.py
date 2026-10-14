from anzeige import zeige_bild, zeige_text
from time import sleep


import calliopemini as c3

for _ in range(3):
# 1. Lachender Smiley für 3 Sekunden
    zeige_bild(c3.Image.HAPPY)
    sleep(3)
    c3.display.clear()
    sleep(0.5)

    # 2. Trauriger Smiley für 3 Sekunden
    zeige_bild(c3.Image.SAD)
    sleep(3)
    c3.display.clear()
    sleep(0.5)

# 3. Text "Hallo Welt" scrollen
    zeige_text("Hallo Welt")