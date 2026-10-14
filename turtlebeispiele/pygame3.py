import pygame
import random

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

def draw_circle(screen,c):
     pygame.draw.circle(screen, c["color"], ( c["x"],c["y"]), c["radius"])

def random_color():
    return (random.randint(0,255),random.randint(0,255),random.randint(0,255))

def get_circle_dict(x, y, r, col, dx, dy):
    return {"x":x, "y":y, "radius": r, "color":col,"dx":dx, "dy":dy}

def get_random_circle_list(n):
    circle_list = []
    for _ in range(n):
        radius = random.randint(30, 50)
        x = random.randint(radius, WIDTH - radius)
        y = random.randint(-(HEIGHT - radius), -radius)
        dx = 0
        dy = random.randint(1,5)
        col = (random.randint(0, 255),random.randint(0, 255),random.randint(0, 255))
        circle_list.append(get_circle_dict(x, y, radius, col, dx, dy ))
    return circle_list

def contains(c, pos):
    if abs(pos[0] -c["x"]) <  c["radius"] and abs(pos[1] - c["y"]) < c["radius"]:
        return True
    return False

def move_circle(c):
    c["x"]=c["x"]+c["dx"]
    c["y"]=c["y"]+c["dy"]

def draw_text(screen, txt, x, y, col, size):
    font = pygame.font.Font(None, size)
    text_surface = font.render(txt, True, col)
    screen.blit(text_surface, (x, y)) 

def handle_events(cl):
    global screen
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False, None
        if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3:  # Rechte Maustaste
                    return False
                if event.button == 1:
                    #cl[:] = [c for c in cl if not contains(c, event.pos)]
                    for circle in cl: 
                        if contains(circle, event.pos):
                            cl.remove(circle)
                    return True, cl
    return True, cl

def main():
    global screen, circle
    clock = pygame.time.Clock()
    start_ticks = pygame.time.get_ticks()
    screen = init()
    running = True
    circle_list = get_random_circle_list(20)
    while running:
        running, circle_list  = handle_events(circle_list)
        screen.fill(LIGHTGREY)
        for circle in circle_list:
            move_circle(circle)
            draw_circle(screen, circle)
            if circle["y"] > HEIGHT:
                circle["y"] = random.randint(-HEIGHT, -circle["radius"])
        end_ticks = pygame.time.get_ticks()
        time = (end_ticks - start_ticks) / 1000
        if len(circle_list) == 0:
            running = False
        pygame.display.flip()
        clock.tick(60)
    print(f"Zeit: {str(time)} Sekunden")
    pygame.quit()

main()