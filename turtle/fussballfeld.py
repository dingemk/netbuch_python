import pygame

WIDTH = 640
HEIGHT = 400
WHITE = (255, 255, 255)
BLACK = (0, 0, 0, 0)
RED = (255, 0, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
LIGHTGREY = (240, 240, 240)


def init():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fußballfeld")
    screen.fill(WHITE) 
    pygame.display.flip()
    return screen

def handle_events():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
    return True

def load_images():
    fussballfeld = pygame.image.load("fussballfeld.png")
    ball = pygame.image.load("fussball.png")
    ball_klein = pygame.transform.scale(ball,(30,30))
    return fussballfeld, ball_klein

def draw_image(screen, img, pos):
    screen.blit(img, pos)


def main():
    screen = init()
    clock = pygame.time.Clock()
    feld, ball = load_images()
    running = True
    while running:
        draw_image(screen, feld,(0,0))
        draw_image(screen, ball, (305, 190))
        running = handle_events()
        clock.tick(60)
        pygame.display.flip()
    pygame.quit()
    pygame.quit()

main()
