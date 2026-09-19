"""SaS für Python – browserunabhängiges Objektmodell.

Diese neue Implementierung wird schrittweise aufgebaut. Sie verwendet bewusst
kein Pygame. Rendering und Browserereignisse werden später über ``sas_bridge``
angebunden. Die bestehende Bibliothek ``sas_pygame`` bleibt davon unabhängig.
"""

from __future__ import annotations

import asyncio
import base64
import copy
import json
import mimetypes
import os
import random
import time
from datetime import datetime
from math import atan2, cos, pi, radians, sin, sqrt
from typing import Any, Optional


DEFAULT_WIDTH = 600
DEFAULT_HEIGHT = 400
DEFAULT_NAME = "SaS-Programm"


class SaSWindowClosed(Exception):
    """Internes Signal zum stillen Beenden nach dem Closebutton."""


def _uploaded_image_source(filename: str) -> str:
    """Registriert ein Bild aus dem Pyodide-Dateisystem beim Canvas-Renderer."""
    name = str(filename)
    basename = os.path.basename(name)
    candidates = (name, basename, f"/home/pyodide/{basename}")
    path = next((candidate for candidate in candidates if os.path.isfile(candidate)), None)
    bridge = _get_bridge()
    if path is None or bridge is None:
        return name

    with open(path, "rb") as image_file:
        encoded = base64.b64encode(image_file.read()).decode("ascii")
    mime_type = mimetypes.guess_type(basename)[0] or "application/octet-stream"
    key = f"sas-upload://{basename}"
    bridge.registerImageData(key, f"data:{mime_type};base64,{encoded}")
    return key


def _identity() -> list[list[float]]:
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def _multiply(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [
        [sum(a[row][k] * b[k][column] for k in range(3)) for column in range(3)]
        for row in range(3)
    ]


def _clean_matrix(matrix: list[list[float]]) -> list[list[float]]:
    """Entfernt nur Rundungsreste nach einer vollständig beendeten Drehung."""
    return [[round(value, 10) for value in row] for row in matrix]


def _transform(matrix: list[list[float]], x: float, y: float) -> tuple[float, float]:
    return (
        matrix[0][0] * x + matrix[0][1] * y + matrix[0][2],
        matrix[1][0] * x + matrix[1][1] * y + matrix[1][2],
    )


def _translation(dx: float, dy: float) -> list[list[float]]:
    return [[1.0, 0.0, float(dx)], [0.0, 1.0, float(dy)], [0.0, 0.0, 1.0]]


def _rotation(angle: float) -> list[list[float]]:
    value = radians(-float(angle))
    return [[cos(value), sin(value), 0.0], [-sin(value), cos(value), 0.0], [0.0, 0.0, 1.0]]


def _scaling(sx: float, sy: float) -> list[list[float]]:
    return [[float(sx), 0.0, 0.0], [0.0, float(sy), 0.0], [0.0, 0.0, 1.0]]


def _around(
    operation: list[list[float]], x: float, y: float
) -> list[list[float]]:
    return _multiply(
        _translation(x, y),
        _multiply(operation, _translation(-x, -y)),
    )


def _point_on_segment(
    point: tuple[float, float], start: tuple[float, float], end: tuple[float, float]
) -> bool:
    px, py = point
    ax, ay = start
    bx, by = end
    cross = (px - ax) * (by - ay) - (py - ay) * (bx - ax)
    if abs(cross) > 1e-9:
        return False
    return (
        min(ax, bx) - 1e-9 <= px <= max(ax, bx) + 1e-9
        and min(ay, by) - 1e-9 <= py <= max(ay, by) + 1e-9
    )


def _segments_intersect(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
) -> bool:
    def orientation(
        p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]
    ) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1, o2 = orientation(a, b, c), orientation(a, b, d)
    o3, o4 = orientation(c, d, a), orientation(c, d, b)
    if ((o1 > 0 > o2) or (o1 < 0 < o2)) and ((o3 > 0 > o4) or (o3 < 0 < o4)):
        return True
    return any(
        (
            abs(value) <= 1e-9
            and _point_on_segment(point, segment_start, segment_end)
        )
        for value, point, segment_start, segment_end in (
            (o1, c, a, b),
            (o2, d, a, b),
            (o3, a, c, d),
            (o4, b, c, d),
        )
    )


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    if len(polygon) < 3:
        return len(polygon) == 2 and _point_on_segment(point, polygon[0], polygon[1])
    for index, start in enumerate(polygon):
        if _point_on_segment(point, start, polygon[(index + 1) % len(polygon)]):
            return True
    x, y = point
    inside = False
    previous = polygon[-1]
    for current in polygon:
        x1, y1 = previous
        x2, y2 = current
        if (y1 > y) != (y2 > y):
            crossing_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x <= crossing_x:
                inside = not inside
        previous = current
    return inside


def _edges(points: list[tuple[float, float]]) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    if len(points) < 2:
        return []
    if len(points) == 2:
        return [(points[0], points[1])]
    return [(point, points[(index + 1) % len(points)]) for index, point in enumerate(points)]


def _get_bridge() -> Optional[Any]:
    """Liefert die später von der IDE registrierte JavaScript-Brücke."""
    try:
        import sas_bridge  # type: ignore

        return sas_bridge
    except (ImportError, ModuleNotFoundError):
        return None


class View:
    """Zentrale SaS-Zeichenfläche (Singleton wie in der Java-Version)."""

    _instance: Optional["View"] = None

    def __new__(cls, *args: Any, **kwargs: Any) -> "View":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, *args: Any) -> None:
        width, height, name = self._parse_arguments(args)
        self.width = width
        self.height = height
        self.name = name
        self.background_color: Any = "white"
        self._shapes: list[Shapes] = []
        self._bridge = _get_bridge()
        self._removed = False
        self._mouse_seen = {"press": 0, "release": 0, "click": 0, "drag": 0}
        self._open_bridge()

    @staticmethod
    def _parse_arguments(args: tuple[Any, ...]) -> tuple[int, int, str]:
        if not args:
            return DEFAULT_WIDTH, DEFAULT_HEIGHT, DEFAULT_NAME
        if len(args) == 1 and isinstance(args[0], str):
            return DEFAULT_WIDTH, DEFAULT_HEIGHT, args[0]
        if len(args) == 2:
            return int(args[0]), int(args[1]), DEFAULT_NAME
        if len(args) == 3:
            return int(args[0]), int(args[1]), str(args[2])
        raise TypeError("View erwartet (), (name), (width, height) oder (width, height, name)")

    @classmethod
    def getView(cls) -> Optional["View"]:
        return cls._instance

    def _open_bridge(self) -> None:
        if self._bridge is not None:
            self._bridge.openView(self.width, self.height, self.name)

    def _add(self, shape: "Shapes") -> None:
        if shape not in self._shapes:
            self._shapes.append(shape)

    def getWidth(self) -> int:
        return self.width

    def getHeight(self) -> int:
        return self.height

    def setSize(self, width: int, height: int) -> None:
        self.width, self.height = int(width), int(height)
        self._open_bridge()

    def setName(self, name: str) -> None:
        self.name = str(name)
        self._open_bridge()

    def setBackgroundColor(self, color: Any) -> None:
        self.background_color = color
        self.step()

    def _input_state(self) -> dict[str, Any]:
        if self._bridge is None:
            return {"mouse": {}}
        try:
            return json.loads(str(self._bridge.getInputStateJson()))
        except Exception:
            return {"mouse": {}}

    @staticmethod
    def _key_name(key: Any) -> str:
        value = str(key)
        aliases = {
            " ": "Space", "Return": "Enter",
            "ArrowLeft": "Left", "ArrowRight": "Right",
            "ArrowUp": "Up", "ArrowDown": "Down",
        }
        value = aliases.get(value, value)
        return value.lower() if len(value) == 1 else value

    def keyBufferDelete(self) -> None:
        if self._bridge is not None:
            self._bridge.clearKeyBuffer()

    def keyPressed(self, *args: Any) -> bool:
        if self._bridge is None:
            return False
        if not args:
            return bool(self._bridge.consumeAnyKey())
        return bool(self._bridge.consumeKey(self._key_name(args[0])))

    def _direction_key(self, key: str) -> bool:
        if self._bridge is None:
            return False
        down = bool(self._bridge.isKeyDown(key))
        pressed = bool(self._bridge.consumeKey(key))
        return down or pressed

    def keyLeftPressed(self) -> bool:
        return self._direction_key("Left")

    def keyRightPressed(self) -> bool:
        return self._direction_key("Right")

    def keyUpPressed(self) -> bool:
        return self._direction_key("Up")

    def keyDownPressed(self) -> bool:
        return self._direction_key("Down")

    def keyEnterPressed(self) -> bool:
        return self.keyPressed("Enter")

    def keyBackspacePressed(self) -> bool:
        return self.keyPressed("Backspace")

    def keyGetChar(self) -> str:
        return str(self._bridge.getChar()) if self._bridge is not None else ""

    def getMouseX(self) -> int:
        return round(float(self._input_state().get("mouse", {}).get("x", 0)))

    def getMouseY(self) -> int:
        return round(float(self._input_state().get("mouse", {}).get("y", 0)))

    def _mouse_event(self, event: str) -> bool:
        mouse = self._input_state().get("mouse", {})
        # Ein noch nicht abgefragtes Loslass-Ereignis einer früheren Aktion
        # darf eine neu begonnene Ziehbewegung nicht sofort wieder beenden.
        if event == "release" and bool(mouse.get("down", False)):
            return False
        serial = int(mouse.get(f"{event}Serial", 0))
        if serial == self._mouse_seen[event]:
            return False
        self._mouse_seen[event] = serial
        return True

    def mousePressed(self) -> bool:
        return self._mouse_event("press")

    def mouseReleased(self) -> bool:
        return self._mouse_event("release")

    def mouseClicked(self) -> bool:
        return self._mouse_event("click")

    def mouseDragged(self) -> bool:
        return self._mouse_event("drag")

    def remove(self, shape: Optional["Shapes"] = None) -> None:
        if shape is not None:
            if shape in self._shapes:
                self._shapes.remove(shape)
            return
        self._removed = True
        self._shapes.clear()
        if self._bridge is not None:
            self._bridge.closeView()

    def step(self) -> None:
        """Zeichnet einen Frame; das Yield ergänzt später die IDE-Ausführung."""
        if self._removed or self._bridge is None:
            return
        scene = {
            "width": self.width,
            "height": self.height,
            "name": self.name,
            "background": self.background_color,
            "shapes": [shape._render_data() for shape in self._shapes if not shape.hidden],
        }
        self._bridge.renderJson(json.dumps(scene))

    async def wait_async(self, milliseconds: float) -> None:
        """Browserfreundliche interne Implementierung von ``wait``."""
        if self._bridge is not None and not bool(self._bridge.isOpen()):
            raise SaSWindowClosed("Das SaS-Fenster wurde geschlossen.")
        self.step()
        await asyncio.sleep(max(0.0, float(milliseconds)) / 1000.0)
        if self._bridge is not None and not bool(self._bridge.isOpen()):
            raise SaSWindowClosed("Das SaS-Fenster wurde geschlossen.")

    def wait(self, milliseconds: float) -> None:
        """Öffentliche Java-kompatible API; wird von der IDE asynchronisiert."""
        raise RuntimeError(
            "View.wait() muss über die SaS-Ausführung der Browser-IDE gestartet werden."
        )


class Shapes:
    """Basisklasse aller geometrischen SaS-Objekte."""

    kind = "shape"

    def __init__(
        self, x: float, y: float, width: float, height: float, color: Any = "black"
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.width = float(width)
        self.height = float(height)
        self.color = color
        self.direction = 90.0
        self.hidden = False
        self.transparency = 0.0
        self.texture: Optional[str] = None
        self._initial_matrix = _translation(self.x, self.y)
        self._matrix = [row[:] for row in self._initial_matrix]
        self._mouse_seen = {"press": 0, "release": 0, "click": 0, "drag": 0}
        view = View.getView()
        if view is not None:
            view._add(self)
            view.step()

    def _changed(self) -> None:
        view = View.getView()
        if view is not None:
            view.step()

    def _local_points(self) -> list[tuple[float, float]]:
        return [(0.0, 0.0), (self.width, 0.0), (self.width, self.height), (0.0, self.height)]

    def _world_points(self) -> list[tuple[float, float]]:
        return [_transform(self._matrix, x, y) for x, y in self._local_points()]

    def _collision_points(self) -> list[tuple[float, float]]:
        return self._world_points()

    def _bbox(self) -> tuple[float, float, float, float]:
        points = self._world_points()
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return min(xs), min(ys), max(xs), max(ys)

    def _center(self) -> tuple[float, float]:
        points = self._local_points()
        if not points:
            return _transform(self._matrix, 0.0, 0.0)
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        center_x = (min(xs) + max(xs)) / 2.0
        center_y = (min(ys) + max(ys)) / 2.0
        return _transform(self._matrix, center_x, center_y)

    def _render_data(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "points": self._world_points(),
            "color": self.color,
            "transparency": self.transparency,
            "texture": self.texture,
        }

    def clone(self) -> "Shapes":
        duplicate = copy.copy(self)
        duplicate._initial_matrix = [row[:] for row in self._initial_matrix]
        duplicate._matrix = [row[:] for row in self._matrix]
        duplicate._mouse_seen = {"press": 0, "release": 0, "click": 0, "drag": 0}
        if hasattr(self, "_points"):
            duplicate._points = list(self._points)
        view = View.getView()
        if view is not None:
            view._add(duplicate)
            view.step()
        return duplicate

    def loadTexture(self, filename: str) -> None:
        self.texture = _uploaded_image_source(str(filename))
        self._changed()

    def getShapeX(self) -> float:
        return self._bbox()[0]

    def getShapeY(self) -> float:
        return self._bbox()[1]

    def getShapeWidth(self) -> float:
        left, _, right, _ = self._bbox()
        return right - left

    def getShapeHeight(self) -> float:
        _, top, _, bottom = self._bbox()
        return bottom - top

    def getCenterX(self) -> float:
        return self._center()[0]

    def getCenterY(self) -> float:
        return self._center()[1]

    def getColor(self) -> Any:
        return self.color

    def setColor(self, color: Any) -> None:
        self.color = color
        self._changed()

    def getDirection(self) -> float:
        return self.direction

    def setDirection(self, angle: float) -> None:
        self.direction = float(angle) % 360.0

    def getHidden(self) -> bool:
        return self.hidden

    def setHidden(self, hidden: bool) -> None:
        self.hidden = bool(hidden)
        self._changed()

    def getTransparency(self) -> float:
        return self.transparency

    def setTransparency(self, transparency: float) -> None:
        self.transparency = max(0.0, min(100.0, float(transparency)))
        self._changed()

    def move(self, *args: float) -> None:
        if len(args) == 1:
            distance = float(args[0])
            dx = distance * sin(self.direction * pi / 180.0)
            dy = -distance * cos(self.direction * pi / 180.0)
        elif len(args) == 2:
            dx, dy = map(float, args)
        else:
            raise TypeError("move erwartet (distance) oder (dx, dy)")
        self._matrix = _multiply(_translation(dx, dy), self._matrix)
        self._changed()

    def moveTo(self, x: float, y: float) -> None:
        self.move(float(x) - self.getShapeX(), float(y) - self.getShapeY())

    def turn(self, *args: float) -> None:
        completed_rotation = False
        if len(args) == 1:
            angle = float(args[0])
            x, y = self._center()
            self.direction = (self.direction + angle) % 360.0
            completed_rotation = abs(self.direction - 90.0) < 1e-10
        elif len(args) == 3:
            x, y, angle = map(float, args)
        else:
            raise TypeError("turn erwartet (angle) oder (x, y, angle)")
        self._matrix = _multiply(_around(_rotation(angle), x, y), self._matrix)
        if completed_rotation:
            self._matrix = _clean_matrix(self._matrix)
        self._changed()

    def turnTo(self, *args: float) -> None:
        if len(args) == 1:
            target = float(args[0]) % 360.0
        elif len(args) == 2:
            x, y = map(float, args)
            dx, dy = x - self.getCenterX(), y - self.getCenterY()
            target = (90.0 - atan2(-dy, dx) * 180.0 / pi) % 360.0
        else:
            raise TypeError("turnTo erwartet (angle) oder (x, y)")
        self.turn(target - self.direction)
        self.direction = target

    def scale(self, sx: float, sy: Optional[float] = None) -> None:
        if sy is None:
            sy = sx
        x, y = self._center()
        self._matrix = _multiply(_around(_scaling(float(sx), float(sy)), x, y), self._matrix)
        self._changed()

    def scaleTo(self, width: float, height: float) -> None:
        current_width = self.getShapeWidth() or 1.0
        current_height = self.getShapeHeight() or 1.0
        self.scale(float(width) / current_width, float(height) / current_height)

    def flipHorizontal(self) -> None:
        self.scale(-1.0, 1.0)

    def flipVertical(self) -> None:
        self.scale(1.0, -1.0)

    def reset(self) -> None:
        self._matrix = [row[:] for row in self._initial_matrix]
        self.direction = 90.0
        self._changed()

    def intersects(self, other: "Shapes") -> bool:
        if self.hidden:
            return False
        if isinstance(other, Sprite):
            return not self.hidden and not other.hidden and any(
                self.intersects(shape) for shape in other.objects
            )
        if isinstance(self, Picture) and isinstance(other, Picture):
            if other.hidden:
                return False
            bridge = _get_bridge()
            if bridge is not None:
                result = json.loads(
                    str(
                        bridge.picturesIntersectJson(
                            json.dumps(self._render_data()),
                            json.dumps(other._render_data()),
                        )
                    )
                )
                if bool(result.get("ready")):
                    return bool(result.get("intersects"))
        if not isinstance(other, Shapes) or self.hidden or other.hidden:
            return False
        own_points = self._collision_points()
        other_points = other._collision_points()
        if not own_points or not other_points:
            return False
        if any(
            _segments_intersect(a, b, c, d)
            for a, b in _edges(own_points)
            for c, d in _edges(other_points)
        ):
            return True
        return (
            _point_in_polygon(own_points[0], other_points)
            or _point_in_polygon(other_points[0], own_points)
        )

    def contains(self, *args: Any) -> bool:
        own_points = self._collision_points()
        if len(args) == 1 and isinstance(args[0], Sprite):
            other = args[0]
            return not self.hidden and not other.hidden and all(
                self.contains(shape) for shape in other.objects
            )
        if len(args) == 1 and isinstance(args[0], Shapes):
            other = args[0]
            if isinstance(self, Picture) and isinstance(other, Picture):
                return self.intersects(other)
            return not self.hidden and not other.hidden and all(
                _point_in_polygon(point, own_points)
                for point in other._collision_points()
            )
        if len(args) == 2:
            return not self.hidden and _point_in_polygon(
                (float(args[0]), float(args[1])), own_points
            )
        raise TypeError("contains erwartet (shape), (sprite) oder (x, y)")

    def getMouseX(self) -> int:
        view = View.getView()
        return view.getMouseX() if view is not None else 0

    def getMouseY(self) -> int:
        view = View.getView()
        return view.getMouseY() if view is not None else 0

    def _mouse_event(self, event: str) -> bool:
        view = View.getView()
        if view is None or self.hidden:
            return False
        mouse = view._input_state().get("mouse", {})
        if event == "release" and bool(mouse.get("down", False)):
            return False
        serial = int(mouse.get(f"{event}Serial", 0))
        if serial == self._mouse_seen[event]:
            return False
        self._mouse_seen[event] = serial
        x = float(mouse.get(f"{event}X", mouse.get("x", 0)))
        y = float(mouse.get(f"{event}Y", mouse.get("y", 0)))
        return self.contains(x, y)

    def mousePressed(self) -> bool:
        return self._mouse_event("press")

    def mouseReleased(self) -> bool:
        return self._mouse_event("release")

    def mouseClicked(self) -> bool:
        return self._mouse_event("click")

    def mouseDragged(self) -> bool:
        return self._mouse_event("drag")


class Rectangle(Shapes):
    kind = "rectangle"

    def __init__(self, x: float, y: float, width: float, height: float, color: Any = "black") -> None:
        super().__init__(x, y, width, height, color)


class Ellipse(Shapes):
    kind = "ellipse"

    def __init__(self, x: float, y: float, width: float, height: float, color: Any = "black") -> None:
        super().__init__(x, y, width, height, color)

    def _render_data(self) -> dict[str, Any]:
        data = super()._render_data()
        data["center"] = self._center()
        data["width"] = self.width
        data["height"] = self.height
        data["matrix"] = self._matrix
        return data

    def _bbox(self) -> tuple[float, float, float, float]:
        """Exakte Begrenzungsbox einer transformierten Ellipse.

        Die vier Ecken ihres umgebenden Rechtecks dürfen dafür nicht wie bei
        Polygonen gedreht werden. Besonders bei einem Kreis würde dessen
        scheinbare Breite sonst nach ``turnTo()`` größer werden.
        """
        center_x, center_y = self._center()
        radius_x = self.width / 2.0
        radius_y = self.height / 2.0
        a, c = self._matrix[0][0], self._matrix[0][1]
        b, d = self._matrix[1][0], self._matrix[1][1]
        extent_x = sqrt((a * radius_x) ** 2 + (c * radius_y) ** 2)
        extent_y = sqrt((b * radius_x) ** 2 + (d * radius_y) ** 2)
        return (
            center_x - extent_x,
            center_y - extent_y,
            center_x + extent_x,
            center_y + extent_y,
        )

    def _collision_points(self) -> list[tuple[float, float]]:
        points = []
        for index in range(72):
            angle = 2.0 * pi * index / 72.0
            local_x = self.width / 2.0 + self.width / 2.0 * cos(angle)
            local_y = self.height / 2.0 + self.height / 2.0 * sin(angle)
            points.append(_transform(self._matrix, local_x, local_y))
        return points


class Circle(Ellipse):
    kind = "circle"

    def __init__(self, x: float, y: float, radius: float, color: Any = "black") -> None:
        self.radius = float(radius)
        super().__init__(x, y, 2.0 * self.radius, 2.0 * self.radius, color)


class Picture(Shapes):
    kind = "picture"

    def __init__(self, x: float, y: float, *args: Any) -> None:
        if len(args) == 1:
            width, height, filename = 100.0, 100.0, args[0]
        elif len(args) == 3:
            width, height, filename = args
        else:
            raise TypeError("Picture erwartet (x, y, datei) oder (x, y, breite, höhe, datei)")
        self.filename = _uploaded_image_source(str(filename))
        super().__init__(x, y, float(width), float(height), "transparent")

    def _render_data(self) -> dict[str, Any]:
        data = super()._render_data()
        data.update({
            "filename": self.filename,
            "width": self.width,
            "height": self.height,
            "matrix": self._matrix,
        })
        return data


class Polygon(Shapes):
    kind = "polygon"

    def __init__(self, x: float, y: float, color: Any = "black") -> None:
        self._origin = (float(x), float(y))
        self._points = [(0.0, 0.0)]
        super().__init__(x, y, 0.0, 0.0, color)

    def add(self, dx: float, dy: float) -> None:
        self._points.append((float(dx), float(dy)))
        xs = [point[0] for point in self._points]
        ys = [point[1] for point in self._points]
        self.width = max(xs) - min(xs)
        self.height = max(ys) - min(ys)
        self._changed()

    def _local_points(self) -> list[tuple[float, float]]:
        return list(self._points)


class Text(Shapes):
    kind = "text"

    def __init__(self, x: float, y: float, text: Any = "", color: Any = "black") -> None:
        self.text = str(text)
        self.font_family = "sans-serif"
        self.font_size = 20
        self.bold = False
        super().__init__(x, y, 1.0, 1.0, color)
        self._update_metrics()
        self._changed()

    def _update_metrics(self) -> None:
        view = View.getView()
        bridge = view._bridge if view is not None else _get_bridge()
        if bridge is not None:
            try:
                metrics = json.loads(
                    str(
                        bridge.measureTextJson(
                            self.text,
                            self.font_family,
                            self.font_size,
                            self.bold,
                        )
                    )
                )
                self.width = max(1.0, float(metrics.get("width", 1.0)))
                self.height = max(1.0, float(metrics.get("height", self.font_size)))
                return
            except Exception:
                pass
        self.width = max(1.0, len(self.text) * self.font_size * 0.6)
        self.height = max(1.0, self.font_size * 1.2)

    def _render_data(self) -> dict[str, Any]:
        data = super()._render_data()
        data.update(
            {
                "text": self.text,
                "fontFamily": self.font_family,
                "fontSize": self.font_size,
                "bold": self.bold,
                "matrix": self._matrix,
            }
        )
        return data

    def setText(self, text: Any) -> None:
        self.text = str(text)
        self._update_metrics()
        self._changed()

    def getText(self) -> str:
        return self.text

    def _set_font(self, family: str, bold: bool = False, size: int = 12) -> None:
        self.font_family = family
        self.bold = bool(bold)
        self.font_size = max(1, int(size))
        self._update_metrics()
        self._changed()

    def setFontMonospaced(self, bold: bool = False, fsize: int = 12) -> None:
        self._set_font("monospace", bold, fsize)

    def setFontSansSerif(self, bold: bool = False, fsize: int = 12) -> None:
        self._set_font("sans-serif", bold, fsize)

    def setFontSerif(self, bold: bool = False, fsize: int = 12) -> None:
        self._set_font("serif", bold, fsize)

    def setFont(self, size: int) -> None:
        self._set_font(self.font_family, self.bold, size)

    def getFontColor(self) -> Any:
        return self.getColor()

    def setFontColor(self, color: Any) -> None:
        self.setColor(color)


class Tools:
    @staticmethod
    def randomNumber(start: int, end: int) -> int:
        start_value, end_value = int(start), int(end)
        return random.randint(min(start_value, end_value), max(start_value, end_value))

    @staticmethod
    def degreeToRadian(degree: float) -> float:
        return radians(float(degree))

    @staticmethod
    def stringToInt(value: Any) -> int:
        return int(str(value).strip())

    @staticmethod
    def stringToFloat(value: Any) -> float:
        return float(str(value).strip().replace(",", "."))

    @staticmethod
    def getDirection(x1: float, y1: float, x2: float, y2: float) -> float:
        dx = float(x2) - float(x1)
        dy = float(y2) - float(y1)
        return (90.0 - atan2(-dy, dx) * 180.0 / pi) % 360.0

    @staticmethod
    def getHour() -> int:
        return datetime.now().hour

    @staticmethod
    def getMinute() -> int:
        return datetime.now().minute

    @staticmethod
    def getSecond() -> int:
        return datetime.now().second

    @staticmethod
    def getStartTime() -> int:
        return round(time.time() * 1000)

    @staticmethod
    def getElapsedTime(start_time: int) -> float:
        return (round(time.time() * 1000) - int(start_time)) / 1000.0

    @staticmethod
    def getElapsedTimeString(start_time: int) -> str:
        return f"{Tools.getElapsedTime(start_time):.2f}s"

    @staticmethod
    def message(text: Any, title: str = "Meldung") -> None:
        bridge = _get_bridge()
        if bridge is not None:
            bridge.message(str(text), str(title))
        else:
            print(f"{title}: {text}")

    @staticmethod
    def confirmDialog(text: Any, title: str = "Bestätigung") -> bool:
        bridge = _get_bridge()
        return bool(bridge.confirmDialog(str(text), str(title))) if bridge is not None else False

    @staticmethod
    def inputDialog(
        text: Any, initial_value: Any = "", title: str = "Eingabe"
    ) -> str:
        bridge = _get_bridge()
        if bridge is None:
            return ""
        return str(bridge.inputDialog(str(text), str(initial_value), str(title)))


class Sprite:
    """Gruppe mehrerer Shapes, die gemeinsam transformiert werden."""

    def __init__(self, shape: Optional[Any] = None) -> None:
        self.objects: list[Shapes] = []
        self.direction = 90.0
        self.hidden = False
        if shape is not None:
            self.add(shape)
            self.direction = shape.getDirection()

    def add(self, shape: Any) -> None:
        if isinstance(shape, Sprite):
            for child in shape.objects:
                self.add(child)
            return
        if not isinstance(shape, Shapes):
            raise TypeError("Sprite.add erwartet ein Shapes- oder Sprite-Objekt")
        if shape not in self.objects:
            self.objects.append(shape)
            shape.setHidden(self.hidden)

    def clone(self) -> "Sprite":
        duplicate = Sprite()
        for shape in self.objects:
            duplicate.add(shape.clone())
        duplicate.direction = self.direction
        duplicate.hidden = self.hidden
        return duplicate

    def remove(self, shape: Any) -> None:
        if isinstance(shape, Sprite):
            for child in shape.objects:
                self.remove(child)
            return
        if shape in self.objects:
            self.objects.remove(shape)

    def clear(self) -> None:
        self.objects.clear()

    def _bbox(self) -> tuple[float, float, float, float]:
        if not self.objects:
            return 0.0, 0.0, 0.0, 0.0
        boxes = [shape._bbox() for shape in self.objects]
        return (
            min(box[0] for box in boxes),
            min(box[1] for box in boxes),
            max(box[2] for box in boxes),
            max(box[3] for box in boxes),
        )

    def getShapeX(self) -> float:
        return self._bbox()[0]

    def getShapeY(self) -> float:
        return self._bbox()[1]

    def getShapeWidth(self) -> float:
        left, _, right, _ = self._bbox()
        return right - left

    def getShapeHeight(self) -> float:
        _, top, _, bottom = self._bbox()
        return bottom - top

    def getCenterX(self) -> float:
        left, _, right, _ = self._bbox()
        return (left + right) / 2.0

    def getCenterY(self) -> float:
        _, top, _, bottom = self._bbox()
        return (top + bottom) / 2.0

    def getDirection(self) -> float:
        return self.direction

    def setDirection(self, angle: float) -> None:
        self.direction = float(angle) % 360.0

    def getHidden(self) -> bool:
        return self.hidden

    def setHidden(self, hidden: bool) -> None:
        self.hidden = bool(hidden)
        for shape in self.objects:
            shape.setHidden(self.hidden)

    def move(self, *args: float) -> None:
        if len(args) == 1:
            distance = float(args[0])
            dx = distance * sin(self.direction * pi / 180.0)
            dy = -distance * cos(self.direction * pi / 180.0)
        elif len(args) == 2:
            dx, dy = map(float, args)
        else:
            raise TypeError("Sprite.move erwartet (distance) oder (dx, dy)")
        for shape in self.objects:
            shape.move(dx, dy)

    def moveTo(self, x: float, y: float) -> None:
        self.move(float(x) - self.getShapeX(), float(y) - self.getShapeY())

    def turn(self, *args: float) -> None:
        if len(args) == 1:
            angle = float(args[0])
            x, y = self.getCenterX(), self.getCenterY()
            self.direction = (self.direction + angle) % 360.0
        elif len(args) == 3:
            x, y, angle = map(float, args)
        else:
            raise TypeError("Sprite.turn erwartet (angle) oder (x, y, angle)")
        for shape in self.objects:
            shape.turn(x, y, angle)

    def turnTo(self, *args: float) -> None:
        if len(args) == 1:
            target = float(args[0]) % 360.0
        elif len(args) == 2:
            x, y = map(float, args)
            dx, dy = x - self.getCenterX(), y - self.getCenterY()
            target = (90.0 - atan2(-dy, dx) * 180.0 / pi) % 360.0
        else:
            raise TypeError("Sprite.turnTo erwartet (angle) oder (x, y)")
        self.turn(target - self.direction)
        self.direction = target

    def scale(self, sx: float, sy: Optional[float] = None) -> None:
        if sy is None:
            sy = sx
        center_x, center_y = self.getCenterX(), self.getCenterY()
        operation = _around(_scaling(float(sx), float(sy)), center_x, center_y)
        for shape in self.objects:
            shape._matrix = _multiply(operation, shape._matrix)
            shape._changed()

    def scaleTo(self, width: float, height: float) -> None:
        current_width = self.getShapeWidth() or 1.0
        current_height = self.getShapeHeight() or 1.0
        self.scale(float(width) / current_width, float(height) / current_height)

    def flipHorizontal(self) -> None:
        self.scale(-1.0, 1.0)

    def flipVertical(self) -> None:
        self.scale(1.0, -1.0)

    def reset(self) -> None:
        for shape in self.objects:
            shape.reset()
        self.direction = 90.0

    def intersects(self, other: Any) -> bool:
        if self.hidden:
            return False
        if isinstance(other, Sprite):
            return not other.hidden and any(
                own.intersects(candidate)
                for own in self.objects
                for candidate in other.objects
            )
        if isinstance(other, Shapes):
            return any(shape.intersects(other) for shape in self.objects)
        return False

    def contains(self, *args: Any) -> bool:
        if self.hidden:
            return False
        if len(args) == 1 and isinstance(args[0], Sprite):
            return all(
                any(own.contains(candidate) for own in self.objects)
                for candidate in args[0].objects
            )
        if len(args) == 1 and isinstance(args[0], Shapes):
            return any(shape.contains(args[0]) for shape in self.objects)
        if len(args) == 2:
            return any(shape.contains(args[0], args[1]) for shape in self.objects)
        raise TypeError("Sprite.contains erwartet (shape), (sprite) oder (x, y)")

    def getMouseX(self) -> int:
        view = View.getView()
        return view.getMouseX() if view is not None else 0

    def getMouseY(self) -> int:
        view = View.getView()
        return view.getMouseY() if view is not None else 0

    def mousePressed(self) -> bool:
        return any(shape.mousePressed() for shape in self.objects)

    def mouseReleased(self) -> bool:
        return any(shape.mouseReleased() for shape in self.objects)

    def mouseClicked(self) -> bool:
        return any(shape.mouseClicked() for shape in self.objects)

    def mouseDragged(self) -> bool:
        return any(shape.mouseDragged() for shape in self.objects)


__all__ = [
    "View",
    "Shapes",
    "Rectangle",
    "Ellipse",
    "Circle",
    "Picture",
    "Polygon",
    "Text",
    "Sprite",
    "Tools",
]
