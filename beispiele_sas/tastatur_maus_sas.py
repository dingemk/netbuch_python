from sas import *


view = View(600, 400, "Tastatur und Maus")
view.setBackgroundColor("white")

ball = Circle(280, 180, 20, "red")
schalter = Rectangle(50, 50, 120, 60, "blue")

while True:
    if view.keyRightPressed():
        ball.move(3, 0)

    if view.keyLeftPressed():
        ball.move(-3, 0)

    if view.keyUpPressed():
        ball.move(0, -3)

    if view.keyDownPressed():
        ball.move(0, 3)

    if schalter.mouseClicked():
        schalter.setColor("green")
        print(
            "Rechteck angeklickt:",
            schalter.getMouseX(),
            schalter.getMouseY(),
        )

    if ball.mouseDragged():
        ball.moveTo(
            ball.getMouseX() - 20,
            ball.getMouseY() - 20,
        )

    view.wait(15)
