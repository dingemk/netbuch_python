import pygame
import sas_pygame3 as sas

view = sas.createView(600,400,"yellow","Ball fangen")
spielfeld = sas.Rectangle(0,0,600,400,"yellow")
x = sas.Tools.randomNumber(0,570)
y = 0
ball = sas.Circle(x, y, 15, "blue")
korb = sas.Rectangle(375, 340, 50, 60, "green")

def main():
    while view.running:
        view.step()
        if view.keyLeftPressed():
            korb.move(-20,0)
        elif view.keyRightPressed():
            korb.move(20,0)
        ball.move(0,2)
        if not spielfeld.contains(ball):
            x = sas.Tools.randomNumber(0, 575)
            ball.moveTo(x,0)
        view.clock.tick(60)
    pygame.quit()

main()