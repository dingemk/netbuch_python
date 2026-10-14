import pygame
import random
import math


BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
LIGHTGREY = (240, 240, 240)


def init():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    screen.fill(LIGHTGREY) 
    pygame.display.flip()
    return screen

def random_color():
    return (random.randint(0,255),random.randint(0,255),random.randint(0,255))

def get_circle_dict(x, y, r, col, dx, dy):
    return {"x":x, "y":y, "radius": r, "color":col,"dx":dx, "dy":dy}

def draw_circle(screen,c):
     pygame.draw.circle(screen, c["color"], ( c["x"],c["y"]), c["radius"])

def get_random_circle_list(n):
    circle_list = []
    for _ in range(n):
        radius = random.randint(20, 100)
        x = random.randint(radius, WIDTH - radius)
        y = random.randint(radius, HEIGHT - radius)
        dx = random.randint(-2,2)
        if dx == 0:
            dx = dx + 1
        dy = random.randint(-2,2)
        if dy == 0:
            dy = dy - 1
        col = (random.randint(0, 255),random.randint(0, 255),random.randint(0, 255))
        circle_list.append(get_circle_dict(x, y, radius, col, dx, dy ))
    return circle_list

def contains(c, pos):
    if math.hypot(pos[0] -c["x"], pos[1] - c["y"]) < c["radius"]:
        return True
    return False

def handle_events(screen, cl):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False, None
        if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3:  # Rechte Maustaste
                    return False, None
                elif event.button == 1: #linke Maustaste
                    for circle in cl:
                        if contains(circle, event.pos):
                             cl.remove(circle)
                    return True, cl
    return True, cl

def main():
    clock = pygame.time.Clock()
    screen = init()
    running = True
    circle_list = get_random_circle_list(50)
    while running:
        screen.fill(LIGHTGREY)
        for circle in circle_list:
            draw_circle(screen, circle)
        pygame.display.flip()
        running, circle_list  = handle_events(screen, circle_list)
 
        clock.tick(60)
    pygame.quit()

main()