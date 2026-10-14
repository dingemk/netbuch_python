import calliope_mini as c2
from time import sleep


import calliop_mini as c2

for _ in range(3):
# 1. Lachender Smiley für 3 Sekunden
    c2.zeige_bild(c2.Image.HAPPY)
    sleep(3)
    c2.display.clear()
    sleep(0.5)

    # 2. Trauriger Smiley für 3 Sekunden
    zeige_bild(c2.Image.SAD)
    sleep(3)
    c2.display.clear()
    sleep(0.5)

# 3. Text "Hallo Welt" scrollen
    c2.zeige_text("Hallo Welt")