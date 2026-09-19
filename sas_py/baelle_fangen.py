from sas import *

view = View(600, 400, "Bälle fangen")
view.setBackgroundColor("yellow")
anzeige = Text(10, 10, "Gefangen: 0", "red")
baelle = [Circle(Tools.randomNumber(20, 570), Tools.randomNumber(-400, -10), 15, "blue") for _ in range(20)]
korb = Rectangle(375, 340, 50, 60, "green")

def erzeugeBaelle():
    for ball in baelle:
        ball.moveTo(Tools.randomNumber(20, 570), Tools.randomNumber(-400, -10))

def fuehreAus():
    gefangen = 0
    start = Tools.getStartTime()
    while gefangen < len(baelle):
        if view.keyLeftPressed():
            korb.move(-10, 0)
        elif view.keyRightPressed():
            korb.move(10, 0)
        for ball in baelle:
            if ball.getHidden():
                continue
            if ball.getShapeY() > 400:
                ball.moveTo(Tools.randomNumber(10, 570), Tools.randomNumber(-150, -10))
                ball.setColor("blue")
            ball.move(0, 5)
            if ball.getShapeY() + 30 > 340 and not ball.intersects(korb):
                ball.setColor("orange")
            if korb.contains(ball) and ball.getColor() != "orange":
                gefangen += 1
                anzeige.setText("Gefangen: " + str(gefangen))
                ball.setHidden(True)
        view.wait(50)
    Text(10, 50, "Zeit: " + Tools.getElapsedTimeString(start) + " Sekunden", "red")

fuehreAus()
