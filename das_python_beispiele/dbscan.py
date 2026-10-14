from math import hypot
from random import gauss, randint

from sas import Circle, Rectangle, Text, View
from sasio import Button, Label, Textfield


BREITE = 900
HOEHE = 600
PLOT_X = 20
PLOT_Y = 55
PLOT_BREITE = 600
PLOT_HOEHE = 520
PUNKT_RADIUS = 5

CLUSTER_FARBEN = [
    (230, 50, 50),
    (40, 120, 240),
    (30, 180, 80),
    (245, 150, 20),
    (160, 70, 210),
    (0, 180, 190),
    (230, 80, 160),
    (130, 100, 40),
]


def nachbarn(punkte, index, eps):
    """Liefert alle Punkte im eps-Umkreis einschließlich des Punktes selbst."""
    x, y = punkte[index]
    return [
        anderer
        for anderer, (px, py) in enumerate(punkte)
        if hypot(px - x, py - y) <= eps
    ]


def dbscan(punkte, eps, min_pts):
    """Einfache, gut lesbare Implementierung des DBSCAN-Algorithmus."""
    UNBESUCHT = None
    RAUSCHEN = -1
    labels = [UNBESUCHT] * len(punkte)
    cluster = 0

    for start in range(len(punkte)):
        if labels[start] is not UNBESUCHT:
            continue

        umgebung = nachbarn(punkte, start, eps)
        if len(umgebung) < min_pts:
            labels[start] = RAUSCHEN
            continue

        labels[start] = cluster
        warteschlange = list(umgebung)
        enthalten = set(warteschlange)
        position = 0

        while position < len(warteschlange):
            aktuell = warteschlange[position]
            position += 1

            # Ein zuvor als Rauschen markierter Randpunkt gehört jetzt zum Cluster.
            if labels[aktuell] == RAUSCHEN:
                labels[aktuell] = cluster

            if labels[aktuell] is not UNBESUCHT:
                continue

            labels[aktuell] = cluster
            weitere = nachbarn(punkte, aktuell, eps)
            if len(weitere) >= min_pts:
                for kandidat in weitere:
                    if kandidat not in enthalten:
                        enthalten.add(kandidat)
                        warteschlange.append(kandidat)

        cluster += 1

    return labels, cluster


def main():
    view = View(BREITE, HOEHE, "DBSCAN mit SaS")
    view.setBackgroundColor("lightgray")

    Rectangle(PLOT_X, PLOT_Y, PLOT_BREITE, PLOT_HOEHE, "white")
    titel = Text(20, 12, "DBSCAN – Punkte anklicken oder Beispieldaten erzeugen", "black")
    titel.setFont(22)

    Label(650, 55, 90, 34, "eps:", "white", view=view)
    eps_feld = Textfield(745, 55, 120, 34, "45", view)
    Label(650, 100, 90, 34, "minPts:", "white", view=view)
    minpts_feld = Textfield(745, 100, 120, 34, "4", view)

    start = Button(650, 155, 215, 45, "DBSCAN starten", "lightgreen", view)
    beispiel = Button(650, 215, 215, 45, "Beispieldaten", "lightblue", view)
    loeschen = Button(650, 275, 215, 45, "Alle Punkte löschen", "salmon", view)
    status_punkte = Label(650, 345, 215, 34, "Punkte: 0", "white", view=view)
    status_cluster = Label(650, 379, 215, 34, "Cluster: –", "white", view=view)
    status_rauschen = Label(650, 413, 215, 34, "Rauschen: –", "white", view=view)
    Label(650, 470, 215, 32, "Schwarz = Rauschen", "white", view=view)
    Label(650, 504, 215, 32, "Farben = Cluster", "white", view=view)

    punkte = []
    punkt_objekte = []

    def punkt_hinzufuegen(x, y):
        punkte.append((float(x), float(y)))
        punkt_objekte.append(
            Circle(x - PUNKT_RADIUS, y - PUNKT_RADIUS, PUNKT_RADIUS, "gray")
        )
        status_punkte.setText(f"Punkte: {len(punkte)}")

    def alle_punkte_loeschen():
        for punkt in punkt_objekte:
            view.remove(punkt)
        punkte.clear()
        punkt_objekte.clear()
        status_punkte.setText("Punkte: 0")
        status_cluster.setText("Cluster: –")
        status_rauschen.setText("Rauschen: –")

    def beispieldaten_erzeugen():
        alle_punkte_loeschen()
        zentren = [(155, 180), (410, 180), (285, 415)]
        for mitte_x, mitte_y in zentren:
            for _ in range(24):
                x = max(PLOT_X + 8, min(PLOT_X + PLOT_BREITE - 8, gauss(mitte_x, 32)))
                y = max(PLOT_Y + 8, min(PLOT_Y + PLOT_HOEHE - 8, gauss(mitte_y, 32)))
                punkt_hinzufuegen(x, y)
        for _ in range(10):
            punkt_hinzufuegen(
                randint(PLOT_X + 10, PLOT_X + PLOT_BREITE - 10),
                randint(PLOT_Y + 10, PLOT_Y + PLOT_HOEHE - 10),
            )
        status_punkte.setText(f"Punkte: {len(punkte)}")
        status_cluster.setText("Cluster: –")
        status_rauschen.setText("Rauschen: –")

    def clustering_starten():
        try:
            eps = float(eps_feld.getText().replace(",", "."))
            min_pts = int(minpts_feld.getText())
            if eps <= 0 or min_pts < 1:
                raise ValueError
        except ValueError:
            status_cluster.setText("Fehler: eps > 0")
            status_rauschen.setText("minPts >= 1")
            return

        if not punkte:
            status_cluster.setText("Bitte zuerst")
            status_rauschen.setText("Punkte setzen")
            return

        labels, anzahl_cluster = dbscan(punkte, eps, min_pts)
        rauschen = 0
        for punkt, label in zip(punkt_objekte, labels):
            if label == -1:
                punkt.setColor("black")
                rauschen += 1
            else:
                punkt.setColor(CLUSTER_FARBEN[label % len(CLUSTER_FARBEN)])

        status_punkte.setText(f"Punkte: {len(punkte)}")
        status_cluster.setText(f"Cluster: {anzahl_cluster}")
        status_rauschen.setText(f"Rauschen: {rauschen}")

    eps_feld.setActivated(True)

    while True:
        # Eine Abfrage versorgt beide Textfelder mit Fokus und Tastatureingaben.
        enter = eps_feld.enterPressed()

        if start.clicked() or enter:
            clustering_starten()
        elif beispiel.clicked():
            beispieldaten_erzeugen()
        elif loeschen.clicked():
            alle_punkte_loeschen()
        elif view.mouseClicked():
            x = view.getMouseX()
            y = view.getMouseY()
            if PLOT_X <= x <= PLOT_X + PLOT_BREITE and PLOT_Y <= y <= PLOT_Y + PLOT_HOEHE:
                punkt_hinzufuegen(x, y)

        view.wait(20)


main()

