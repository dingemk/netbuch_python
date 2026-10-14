# ==========================
# tools.py  (Inline-Modul)
# ==========================

try:
    import calliope_mini as c2
except ImportError:
    import microbit as c3

class Tools:
    def __init__(self, board):
        self.board = board

    def show_picture(self):
        # Kleines Smiley-Bild
        self.board.display.show([
            "09090",
            "90009",
            "00000",
            "90009",
            "09090"
        ])
        self.board.display.clear()

    def scroll(self, text):
        self.board.display.scroll(text)
        self.board.display.clear()

