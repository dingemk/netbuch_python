import pygame
import random
import math
import pandas as pd

# =========================
# Konfiguration
# =========================
WIDTH = 600
HEIGHT = 400
STATUS_H = 24

CSV_FILE = "masten.csv"
BG_FILE = "mobilfunk.png"

HOUSE_RADIUS = 4
TOWER_RADIUS = 10

K = 3

# Stopp-Kriterium:
# minimale Verbesserung der Fehlerquadratsumme
MIN_IMPROVEMENT = 0.5

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
DARKGREY = (40, 40, 40)

COLORS = [
    (0, 140, 0),
    (220, 0, 0),
    (0, 0, 200),
]


# ==========================================================
# k-Means
# ==========================================================
def abstand_quadrat(a, b):
    """
    Berechnet den quadrierten euklidischen Abstand
    zwischen zwei Punkten.
    """
    dx = a[0] - b[0]
    dy = a[1] - b[1]

    return dx * dx + dy * dy


def bester_zentroid_fuer_punkt(state, punkt):
    """
    Bestimmt den nächstgelegenen Zentroiden
    für einen Punkt.
    """
    bester_cluster = 0
    bester_abstand = math.inf

    for i, zentroid in enumerate(state["zentroids"]):
        abstand = abstand_quadrat(punkt, zentroid)

        if abstand < bester_abstand:
            bester_abstand = abstand
            bester_cluster = i

    return bester_cluster


def assign_points(state):
    """
    Ordnet jeden Punkt dem nächstgelegenen
    Zentroiden zu.
    """
    state["assignment"] = [
        bester_zentroid_fuer_punkt(state, punkt)
        for punkt in state["points"]
    ]


def fehlerquadratsumme(state):
    """
    Berechnet die Sum of Squared Errors (SSE).

    Die SSE ist die Summe aller quadrierten
    Abstände zwischen Punkten und ihren Zentroiden.
    """
    summe = 0.0

    for punkt, cluster in zip(
        state["points"],
        state["assignment"],
    ):
        zentroid = state["zentroids"][cluster]
        summe += abstand_quadrat(punkt, zentroid)

    return summe


def berechne_neue_zentroids(state):
    """
    Berechnet für jeden Cluster den Mittelwert
    aller zugeordneten Punkte.
    """
    neue_zentroids = []

    for cluster in range(K):
        cluster_punkte = []

        for punkt, zuordnung in zip(
            state["points"],
            state["assignment"],
        ):
            if zuordnung == cluster:
                cluster_punkte.append(punkt)

        if cluster_punkte:
            mittelwert_x = (
                sum(punkt[0] for punkt in cluster_punkte)
                / len(cluster_punkte)
            )

            mittelwert_y = (
                sum(punkt[1] for punkt in cluster_punkte)
                / len(cluster_punkte)
            )

            neue_zentroids.append([
                mittelwert_x,
                mittelwert_y,
            ])

        else:
            # Falls ein Cluster keine Punkte besitzt,
            # wird sein Zentroid zufällig neu gesetzt.
            neue_zentroids.append([
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT - STATUS_H),
            ])

    state["zentroids"] = neue_zentroids


def eine_runde(state):
    """
    Eine vollständige k-Means-Iteration:

    1. Punkte den Zentroiden zuordnen
    2. Neue Zentroiden als Mittelwerte berechnen
    3. Punkte erneut zuordnen
    4. Fehlerquadratsumme berechnen
    """
    assign_points(state)

    berechne_neue_zentroids(state)

    assign_points(state)

    state["sse"] = fehlerquadratsumme(state)


# =========================
# Pygame: Initialisierung
# =========================
def init():
    pygame.init()

    screen = pygame.display.set_mode(
        (WIDTH, HEIGHT)
    )

    pygame.display.set_caption(
        "k-Means – Mobilfunkmasten"
    )

    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 16)

    bg = pygame.image.load(BG_FILE).convert()
    bg = pygame.transform.scale(
        bg,
        (WIDTH, HEIGHT),
    )

    return {
        "screen": screen,
        "clock": clock,
        "bg": bg,
        "font": font,
    }


def init_state(state):
    """
    Lädt die Punkte aus der CSV-Datei und
    erzeugt zufällige Startzentroiden.
    """
    daten = pd.read_csv(
        CSV_FILE,
        sep=";",
    )

    points = list(
        zip(
            daten["x"].astype(int),
            daten["y"].astype(int),
        )
    )

    def zufaellige_zentroids():
        zentroids = []

        for _ in range(K):
            zentroids.append([
                random.uniform(0, WIDTH),
                random.uniform(
                    0,
                    HEIGHT - STATUS_H,
                ),
            ])

        return zentroids

    state["points"] = points
    state["zentroids"] = zufaellige_zentroids()

    state["rounds"] = 0
    state["show_lines"] = False
    state["stopped"] = False
    state["last_improvement"] = None

    assign_points(state)

    state["sse"] = fehlerquadratsumme(state)

    return state


# =========================
# Events
# =========================
def handle_events():
    events = {
        "quit": False,
        "step": False,
        "reset": False,
        "toggle_lines": False,
    }

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            events["quit"] = True

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                events["quit"] = True

            elif event.key == pygame.K_RIGHT:
                events["step"] = True

            elif event.key == pygame.K_r:
                events["reset"] = True

            elif event.key == pygame.K_l:
                events["toggle_lines"] = True

    return events


# =========================
# Zustand aktualisieren
# =========================
def update_state(state, events):

    if events["reset"]:
        state = init_state(state)

        pygame.event.clear()
        pygame.event.pump()

        return state

    if events["toggle_lines"]:
        state["show_lines"] = (
            not state["show_lines"]
        )

    if events["step"] and not state["stopped"]:

        alte_zuordnung = list(
            state["assignment"]
        )

        alte_sse = state["sse"]

        eine_runde(state)

        improvement = (
            alte_sse - state["sse"]
        )

        state["rounds"] += 1
        state["last_improvement"] = improvement

        # Der Algorithmus stoppt, wenn:
        # 1. sich die Zuordnung nicht mehr ändert
        # oder
        # 2. sich die SSE kaum noch verbessert
        zuordnung_unveraendert = (
            state["assignment"]
            == alte_zuordnung
        )

        kleine_verbesserung = (
            0 <= improvement < MIN_IMPROVEMENT
        )

        if (
            zuordnung_unveraendert
            or kleine_verbesserung
        ):
            state["stopped"] = True

    return state


# =========================
# Zeichnen
# =========================
def draw_state(state):
    screen = state["screen"]

    screen.blit(
        state["bg"],
        (0, 0),
    )

    # Linien von den Punkten zu ihren Zentroiden
    if state["show_lines"]:

        for punkt, cluster in zip(
            state["points"],
            state["assignment"],
        ):
            zentroid = state["zentroids"][cluster]

            pygame.draw.line(
                screen,
                BLACK,
                punkt,
                (
                    int(zentroid[0]),
                    int(zentroid[1]),
                ),
                1,
            )

    # Datenpunkte zeichnen
    for punkt, cluster in zip(
        state["points"],
        state["assignment"],
    ):
        pygame.draw.circle(
            screen,
            BLACK,
            punkt,
            HOUSE_RADIUS + 1,
        )

        pygame.draw.circle(
            screen,
            COLORS[cluster],
            punkt,
            HOUSE_RADIUS,
        )

    # Zentroiden zeichnen
    for i, zentroid in enumerate(
        state["zentroids"]
    ):
        x = int(zentroid[0])
        y = int(zentroid[1])

        pygame.draw.circle(
            screen,
            WHITE,
            (x, y),
            TOWER_RADIUS,
        )

        pygame.draw.circle(
            screen,
            COLORS[i],
            (x, y),
            TOWER_RADIUS,
            4,
        )

    # Statusleiste
    pygame.draw.rect(
        screen,
        WHITE,
        (
            0,
            HEIGHT - STATUS_H,
            WIDTH,
            STATUS_H,
        ),
    )

    pygame.draw.line(
        screen,
        BLACK,
        (0, HEIGHT - STATUS_H),
        (WIDTH, HEIGHT - STATUS_H),
        1,
    )

    if state["last_improvement"] is None:
        improvement_text = ""
    else:
        improvement_text = (
            f" | ΔSSE="
            f"{state['last_improvement']:.2f}"
        )

    if state["stopped"]:
        stop_text = " | STOP"
    else:
        stop_text = ""

    text = (
        "Rechtspfeil: Schritt | "
        "R: neu | "
        "L: Linien | "
        f"Iterationen: {state['rounds']} | "
        f"SSE: {state['sse']:.2f}"
        f"{improvement_text}"
        f"{stop_text}"
    )

    text_surface = state["font"].render(
        text,
        True,
        DARKGREY,
    )

    screen.blit(
        text_surface,
        (
            6,
            HEIGHT - STATUS_H + 4,
        ),
    )

    pygame.display.flip()


# =========================
# Hauptschleife
# =========================
def main():
    state = init()
    state = init_state(state)

    running = True

    while running:
        events = handle_events()

        if events["quit"]:
            running = False
            continue

        state = update_state(
            state,
            events,
        )

        draw_state(state)

        state["clock"].tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()