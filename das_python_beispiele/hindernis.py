from sas import *

WIDTH = 600
HEIGHT = 400
RADIUS = 20


def main():
    view = View(WIDTH, HEIGHT, "Hindernis")

    Rectangle(0, HEIGHT - 10, WIDTH, 10, "blue")

    ball = Circle(
        10,
        HEIGHT - 2 * RADIUS - 10,
        RADIUS,
        "red"
    )

    hindernis = Rectangle(
        300,
        HEIGHT - 190,
        40,
        180,
        "green"
    )

    drehwinkel = 0
    beruehrt = False

    while drehwinkel < 90:
        if not beruehrt:
            ball.move(2, 0)

        if ball.intersects(hindernis) or beruehrt:
            beruehrt = True
            hindernis.turn(340, HEIGHT - 11, 2)
            drehwinkel += 2

        view.wait(15)

    print("Das Hindernis ist umgefallen.")


main()