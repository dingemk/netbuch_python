from sas import *


class Staubsauger:
    def __init__(self):
        self.view = View(600, 400, "Staubsauger")

        self.teppich1 = Rectangle(0, 300, 600, 60, "green")
        self.teppich2 = Rectangle(540, 0, 60, 360, "green")
        self.teppich3 = Rectangle(0, 0, 600, 60, "green")
        self.teppich4 = Rectangle(0, 0, 60, 360, "green")

        self.roboter = Sprite()
        self.roboter.add(Circle(0, 300, 30, "red"))
        self.roboter.add(Circle(20, 320, 10, "blue"))

    def main(self):
        while self.teppich1.contains(self.roboter):
            self.roboter.move(5, 0)
            self.view.wait(50)

        self.roboter.move(-5, 0)

        while self.teppich2.contains(self.roboter):
            self.roboter.move(0, -5)
            self.view.wait(50)

        self.roboter.move(0, 5)

        while self.teppich3.contains(self.roboter):
            self.roboter.move(-5, 0)
            self.view.wait(50)

        self.roboter.move(5, 0)

        while self.teppich4.contains(self.roboter):
            self.roboter.move(0, 5)
            self.view.wait(50)

        self.roboter.move(0, -5)


staubsauger = Staubsauger()
staubsauger.main()
