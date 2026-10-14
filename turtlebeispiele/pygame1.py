import pygame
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

def draw_shapes(screen):
    # Gefülltes Rechteck
    pygame.draw.rect(screen, BLUE, (50, 50, 500, 150))
    # Rechteck nur mit Rand
    pygame.draw.rect(screen, RED, (600, 50, 500, 150), 4)
    # Rechteck mit Füllung und sichtbarem Rand
    pygame.draw.rect(screen, GREEN, (1150, 50, 500, 150))
    pygame.draw.rect(screen, RED, (1150, 50, 500, 150), 10)

    # Gefüllter Kreis
    pygame.draw.circle(screen, RED, (275, 500), 225)
    # Kreis nur mit Rand
    pygame.draw.circle(screen, BLUE, (850, 700), 225, 4)
    # Kreis mit Füllung und sichtbarem Rand
    pygame.draw.circle(screen, GREEN, (1400, 500), 225)
    pygame.draw.circle(screen, RED, (1400, 500), 225, 10)

    #Zeichnet einen Bogen 
    pygame.draw.arc(screen, (0, 0, 0), (275, 550, 1150, 550), math.radians(180), math.radians(360), 12)

    # Gefülltes Polygon (Dreieck)
    pygame.draw.polygon(screen, GREEN, [(300, 1200), (50, 1400), (550, 1400)])
    # Polygon nur mit Rand
    pygame.draw.polygon(screen, BLUE, [(850, 1200), (600, 1400), (1100, 1400)], 4)
    # Polygon mit Füllung und sichtbarem Rand
    pygame.draw.polygon(screen, RED, [(1400, 1200), (1150, 1400), (1650, 1400)])
    pygame.draw.polygon(screen, BLUE, [(1400, 1200), (1150, 1400), (1650, 1400)], 8)

    pygame.display.flip()

def handle_events():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 3:  # Rechte Maustaste
                    return False
    return True

def main():
    screen = init() 
    running = True
    while running:
        running = handle_events()
        draw_shapes(screen)
    pygame.quit()

main()