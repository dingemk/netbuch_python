"""SaS-IO für Pyodide.

Die grafischen Bedienelemente werden in einer späteren Stufe über echte
HTML-Elemente umgesetzt. StringFileTools arbeitet bereits mit dem aktuellen
virtuellen Arbeitsverzeichnis von Pyodide.
"""

from __future__ import annotations

from pathlib import Path
import time
from typing import Iterable

from sas import Rectangle, Text, View


class StringFileTools:
    @staticmethod
    def fileExists(filename: str) -> bool:
        return Path(filename).is_file()

    @staticmethod
    def loadFileInStringArray(filename: str) -> list[str]:
        return Path(filename).read_text(encoding="utf-8").splitlines()

    @staticmethod
    def loadFileInString(filename: str) -> str:
        return Path(filename).read_text(encoding="utf-8")

    @staticmethod
    def countFileRows(filename: str) -> int:
        return len(StringFileTools.loadFileInStringArray(filename))

    @staticmethod
    def writeInFile(filename: str, content: object) -> None:
        Path(filename).write_text(str(content), encoding="utf-8")

    @staticmethod
    def appendToDatei(filename: str, content: object) -> None:
        with Path(filename).open("a", encoding="utf-8") as target:
            target.write(str(content))


class _CanvasWidget:
    def __init__(self, x, y, width, height, text, color, view=None) -> None:
        self.x = float(x)
        self.y = float(y)
        self.width = float(width)
        self.height = float(height)
        self.text = str(text)
        self.color = color
        self.view = view or View.getView()
        self.activated = True
        self.hidden = False

    def setActivated(self, activated: bool) -> None:
        self.activated = bool(activated)

    def getActivated(self) -> bool:
        return self.activated

    def setHidden(self, hidden: bool) -> None:
        self.hidden = bool(hidden)
        for shape in self._shapes():
            shape.setHidden(self.hidden)

    def getHidden(self) -> bool:
        return self.hidden

    def getText(self) -> str:
        return self.text

    def get_text(self) -> str:
        return self.getText()

    def setText(self, text: object) -> None:
        self.text = str(text)
        self.display.setText(self.text)
        self._position_text()

    def set_text(self, text: object) -> None:
        self.setText(text)

    def _shapes(self):
        return [self.background, self.display]

    def _position_text(self) -> None:
        text_width = self.display.getShapeWidth()
        text_height = self.display.getShapeHeight()
        self.display.moveTo(
            self.x + (self.width - text_width) / 2,
            self.y + (self.height - text_height) / 2,
        )

    def _fit_font(self, family: str, bold: bool, initial_size: int) -> None:
        size = max(8, int(initial_size))
        setter = (
            self.display.setFontMonospaced
            if family == "monospace"
            else self.display.setFontSansSerif
        )
        setter(bold, size)
        while size > 8 and self.display.getShapeWidth() > self.width - 8:
            size -= 1
            setter(bold, size)


class Textfield(_CanvasWidget):
    _instances = []

    def __init__(self, x, y, width, height, text="", view=None) -> None:
        super().__init__(x, y, width, height, text, "white", view)
        self.border = Rectangle(x, y, width, height, "black")
        self.background = Rectangle(x + 1, y + 1, width - 2, height - 2, "white")
        self.display = Text(x + 3, y + 1, self.text, "black")
        self._fit_font("monospace", False, max(10, int(height) - 6))
        self._position_text()
        self.cursor = Rectangle(x + 4, y + 4, 2, max(4, height - 8), "black")
        self._cursor_visible = False
        self._last_cursor_change = time.monotonic()
        self._enter_pending = False
        self.cursor.setHidden(True)
        self._position_cursor()
        self.activated = False
        Textfield._instances.append(self)

    @classmethod
    def getActive(cls, view=None):
        return next(
            (
                field
                for field in cls._instances
                if field.activated and (view is None or field.view is view)
            ),
            None,
        )

    @classmethod
    def getActivatedTextfield(cls, view=None):
        return cls.getActive(view)

    @classmethod
    def deleteActivatedText(cls, view=None) -> bool:
        field = cls.getActive(view)
        if field is None:
            return False
        field.deleteText()
        field.setActivated(True)
        return True

    def _shapes(self):
        shapes = [self.border, self.background, self.display]
        if hasattr(self, "cursor"):
            shapes.append(self.cursor)
        return shapes

    def _position_text(self) -> None:
        text_height = self.display.getShapeHeight()
        self.display.moveTo(self.x + 4, self.y + (self.height - text_height) / 2)
        if hasattr(self, "cursor"):
            self._position_cursor()

    def _position_cursor(self) -> None:
        cursor_x = min(
            self.x + self.width - 4,
            self.display.getShapeX() + self.display.getShapeWidth() + 1,
        )
        self.cursor.moveTo(cursor_x, self.y + 4)

    def _show_cursor(self, visible: bool) -> None:
        self._cursor_visible = bool(visible and self.activated and not self.hidden)
        self.cursor.setHidden(not self._cursor_visible)

    def _update_cursor(self) -> None:
        if not self.activated:
            self._show_cursor(False)
            return
        now = time.monotonic()
        if now - self._last_cursor_change >= 0.5:
            self._last_cursor_change = now
            self._show_cursor(not self._cursor_visible)

    def _read_keyboard(self) -> bool:
        if not self.activated or self.view is None:
            return False
        if self.view.keyBackspacePressed():
            self.text = self.text[:-1]
            self.display.setText(self.text)
            self._position_text()
            self._last_cursor_change = time.monotonic()
            self._show_cursor(True)
        while True:
            character = self.view.keyGetChar()
            if not character:
                return False
            if character == "\n":
                return True
            if character.isprintable():
                self.text += character
                self.display.setText(self.text)
                self._position_text()
                self._last_cursor_change = time.monotonic()
                self._show_cursor(True)

    def enterPressed(self) -> bool:
        if self._enter_pending:
            self._enter_pending = False
            return True

        fields = [field for field in Textfield._instances if field.view is self.view]

        # Jeder Aufruf prüft alle Textfelder dieses Fensters. Dadurch genügt
        # eine einzige Abfrage in der Programmschleife, um den Fokus per Maus
        # auch auf ein anderes Textfeld zu setzen.
        for field in fields:
            if field.background.mouseClicked():
                field.setActivated(True)

        for field in fields:
            field._update_cursor()

        active = next((field for field in fields if field.activated), None)
        if active is None:
            return False
        pressed = active._read_keyboard()
        if not pressed:
            return False
        if active is self:
            return True
        active._enter_pending = True
        return False

    def getText(self) -> str:
        return self.text

    def deleteText(self) -> None:
        self.setText("")

    def setActivated(self, activated: bool) -> None:
        if activated:
            for field in Textfield._instances:
                if field is not self and field.view is self.view and field.activated:
                    field.setActivated(False)
        self.activated = bool(activated)
        if hasattr(self, "border"):
            self.border.setColor("blue" if self.activated else "black")
        if hasattr(self, "cursor"):
            self._last_cursor_change = time.monotonic()
            self._show_cursor(self.activated)


class Button(_CanvasWidget):
    def __init__(self, x, y, width, height, text="", color="lightgray", view=None) -> None:
        super().__init__(x, y, width, height, text, color, view)
        self.background = Rectangle(x, y, width, height, color)
        self.display = Text(x, y, self.text, "black")
        self._fit_font("sans-serif", True, max(10, min(24, int(height) - 10)))
        self._position_text()

    def clicked(self) -> bool:
        return self.activated and not self.hidden and self.background.mouseClicked()

    def buttonClicked(self) -> bool:
        return self.clicked()

    def mouseClicked(self) -> bool:
        return self.clicked()

    def setColor(self, color) -> None:
        self.color = color
        self.background.setColor(color)


class Label(_CanvasWidget):
    def __init__(
        self, x, y, width, height, text="", color="white", right_aligned=False, view=None
    ) -> None:
        super().__init__(x, y, width, height, text, color, view)
        self.right_aligned = bool(right_aligned)
        self.background = Rectangle(x, y, width, height, color)
        self.display = Text(x, y, self.text, "black")
        self._fit_font("sans-serif", False, max(10, min(24, int(height) - 8)))
        self._position_text()

    def _position_text(self) -> None:
        text_width = self.display.getShapeWidth()
        text_height = self.display.getShapeHeight()
        text_x = self.x + self.width - text_width - 4 if self.right_aligned else self.x + 4
        self.display.moveTo(text_x, self.y + (self.height - text_height) / 2)

    def setColor(self, color) -> None:
        self.color = color
        self.background.setColor(color)


__all__: Iterable[str] = ["Textfield", "Button", "Label", "StringFileTools"]
