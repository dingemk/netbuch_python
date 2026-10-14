# sas_pygame.py
import sys
import time
from math import sin, cos, radians, pi
from dataclasses import dataclass

import numpy as np
import pygame

try:
    from shapely.geometry import Polygon as ShapelyPolygon
    from shapely.ops import unary_union
    HAS_SHAPELY = True
except Exception:
    HAS_SHAPELY = False

try:
    from PIL import Image
    HAS_PIL = True
except Exception:
    HAS_PIL = False


# -----------------------
# helpers
# -----------------------
def bounds(pointlist):
    xs = [p[0] for p in pointlist]
    ys = [p[1] for p in pointlist]
    return (min(xs), min(ys), max(xs), max(ys))


def color_to_rgb(name_or_tuple):
    if isinstance(name_or_tuple, (tuple, list)) and len(name_or_tuple) in (3, 4):
        return tuple(name_or_tuple)[:3]
    table = {
        "black": (0, 0, 0),
        "white": (255, 255, 255),
        "red": (255, 0, 0),
        "green": (0, 200, 0),
        "blue": (0, 120, 255),
        "yellow": (255, 220, 0),
        "gray": (120, 120, 120),
        "orange": (255, 140, 0),
        "purple": (160, 32, 240),
    }
    return table.get(str(name_or_tuple).lower(), (0, 0, 0))


# -----------------------
# View / Scene
# -----------------------
class View:
    def __init__(self, width=WIDTH, height=HEIGHT, colour="white", title="SAS-Programm"):
        import pygame
        pygame.display.set_caption(title)
        self.width, self.height = width, height
        self.bg_color = tuple((255,255,255) if colour == "white" else (0,0,0))  # oder deine color-funktion
        self.screen = pygame.display.set_mode((width, height))  # landet im #canvas
        self.clock = pygame.time.Clock()
        self.scene = Scene(self.screen, width, height, self.bg_color)
        self.keyBuffer = []
        self.running = True

        # mouse state (global fallback)
        self.mouseX = 0
        self.mouseY = 0
        self.mouse_click = False

    # --- mainloop control
    def start(self, fps=60):
        while self.running:
            self.process_events()
            self.scene.draw()
            self.clock.tick(fps)

        pygame.quit()
        sys.exit()

    def wait(self, millsec):
        # kurze Wartezeit ohne UI zu blockieren
        pygame.time.wait(int(millsec))
        self.scene.draw()

    # --- input
    def process_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                else:
                    name = pygame.key.name(event.key).title()
                    self.keyBuffer.append(name)
                    self._pressed_keys.add(name)

            elif event.type == pygame.KEYUP:
                name = pygame.key.name(event.key).title()
                self._pressed_keys.discard(name)

            elif event.type == pygame.MOUSEMOTION:
                self.mouseX, self.mouseY = event.pos
                # an Shapes weiterreichen
                for g in self.scene.graphics:
                    g.set_mouse_motion(event.pos)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.mouse_click = True
                for g in reversed(self.scene.graphics):
                    if g.hit_test(event.pos):
                        g.set_mouse_press(event.pos)
                        break

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                for g in self.scene.graphics:
                    g.set_mouse_release(event.pos)

    # --- key buffer helpers (wie im Original)
    def key_buffer_delete(self):
        self.keyBuffer = []

    def key_pressed(self, *params):
        if len(params) == 0:
            return len(self.keyBuffer) > 0
        key = params[0]
        if key in self.keyBuffer:
            self.keyBuffer.remove(key)
            return True
        return False

    def key_enter_pressed(self):
        return self.key_pressed("Return")

    def key_left_pressed(self):
        return self.key_pressed("Left")

    def key_right_pressed(self):
        return self.key_pressed("Right")

    def key_up_pressed(self):
        return self.key_pressed("Up")

    def key_down_pressed(self):
        return self.key_pressed("Down")

    def key_backspac_pressed(self):
        return self.key_pressed("Backspace")

    def key_get_char(self):
        while not self.keyBuffer:
            self.wait(0)
        c = self.keyBuffer[0]
        self.keyBuffer.pop(0)
        return c


class Scene:
    def __init__(self, screen, width, height, bg):
        self.screen = screen
        self.width, self.height = width, height
        self.bg = bg
        self.graphics = []

    def insert(self, grafik):
        self.graphics.append(grafik)

    def draw(self):
        self.screen.fill(self.bg)
        for g in self.graphics:
            g.draw(self.screen)
        pygame.display.flip()


# -----------------------
# Shapes base
# -----------------------
class Shapes:
    def __init__(self, x=0, y=0, width=100, height=100, color="black"):
        global view  # keep API parity
        self.x, self.y = x, y
        self.width, self.height = width, height
        self.color = color_to_rgb(color)
        self.at = np.array([[1.0, 0.0, 0.0],
                            [0.0, 1.0, 0.0],
                            [0.0, 0.0, 1.0]], dtype=float)
        self.points = []               # model-space points
        self.transformedpoints = []    # screen-space after at
        self.direction = 90
        self.hidden = False
        self.mouseDrag = False
        self.mouse_click = False
        self.mousePress = False
        self.mouseX = 0
        self.mouseY = 0
        self.scene = view.scene

        self.scene.insert(self)

    # --- drawing
    def draw(self, screen):
        if self.hidden:
            return
        # override in subclasses

    def set_color(self, color):
        self.color = color_to_rgb(color)

    def set_hidden(self, is_hidden):
        self.hidden = is_hidden

    def is_hidden(self):
        return self.hidden

    # --- geometry / transform helpers
    def get_transformed_points(self):
        pts = []
        for xp, yp in self.points:
            v = self.at @ np.array([xp, yp, 1.0]).T
            pts.append((round(v[0]), round(v[1])))
        self.transformedpoints = pts
        return pts

    def _corners_transformed(self):
        p1 = self.at @ np.array([self.x, self.y, 1.0]).T
        p2 = self.at @ np.array([self.x + self.width, self.y, 1.0]).T
        p3 = self.at @ np.array([self.x + self.width, self.y + self.height, 1.0]).T
        p4 = self.at @ np.array([self.x, self.y + self.height, 1.0]).T
        return [p1, p2, p3, p4]

    def get_shape_x(self):
        xs = [p[0] for p in self._corners_transformed()]
        return round(min(xs))

    def get_shape_y(self):
        ys = [p[1] for p in self._corners_transformed()]
        return round(min(ys))

    def get_shape_width(self):
        xs = [p[0] for p in self._corners_transformed()]
        return round(max(xs) - min(xs))

    def get_shape_height(self):
        ys = [p[1] for p in self._corners_transformed()]
        return round(max(ys) - min(ys))

    def get_center_x(self):
        return round(self.get_shape_x() + self.get_shape_width() / 2)

    def get_center_y(self):
        return round(self.get_shape_y() + self.get_shape_height() / 2)

    def reset(self):
        self.at = np.eye(3)

    def set_direction(self, direction):
        self.direction = direction

    def get_direction(self):
        return self.direction

    # --- transforms
    def move(self, *params):
        if len(params) == 2:
            dx, dy = params
        else:
            distance = params[0]
            dy = -distance * cos(self.direction * pi / 180)
            dx = distance * sin(self.direction * pi / 180)
        neu = np.array([[1.0, 0.0, dx],
                        [0.0, 1.0, dy],
                        [0.0, 0.0, 1.0]])
        self.at = neu @ self.at

    def move_to(self, x, y):
        self.move(x - self.get_shape_x(), y - self.get_shape_y())

    def turn(self, *params):
        if len(params) == 3:
            x, y, angle = params
            rad = radians(-angle)
            rot = np.array([[cos(rad), sin(rad), 0.0],
                            [-sin(rad), cos(rad), 0.0],
                            [0.0, 0.0, 1.0]])
            va = np.array([[1.0, 0.0, -x],
                           [0.0, 1.0, -y],
                           [0.0, 0.0, 1.0]])
            ve = np.array([[1.0, 0.0, x],
                           [0.0, 1.0, y],
                           [0.0, 0.0, 1.0]])
            self.at = ve @ rot @ va @ self.at
        elif len(params) == 1:
            angle = params[0]
            rad = radians(-angle)
            cx, cy = self.get_center_x(), self.get_center_y()
            rot = np.array([[cos(rad), sin(rad), 0.0],
                            [-sin(rad), cos(rad), 0.0],
                            [0.0, 0.0, 1.0]])
            va = np.array([[1.0, 0.0, -cx],
                           [0.0, 1.0, -cy],
                           [0.0, 0.0, 1.0]])
            ve = np.array([[1.0, 0.0, cx],
                           [0.0, 1.0, cy],
                           [0.0, 0.0, 1.0]])
            self.set_direction(self.get_direction() + angle)
            self.at = ve @ rot @ va @ self.at

    def turn_to(self, angle):
        return -self.get_direction() + angle

    def scale(self, sx, sy):
        cx, cy = self.get_center_x(), self.get_center_y()
        S = np.array([[sx, 0.0, 0.0],
                      [0.0, sy, 0.0],
                      [0.0, 0.0, 1.0]])
        va = np.array([[1.0, 0.0, -cx],
                       [0.0, 1.0, -cy],
                       [0.0, 0.0, 1.0]])
        ve = np.array([[1.0, 0.0, cx],
                       [0.0, 1.0, cy],
                       [0.0, 0.0, 1.0]])
        self.at = ve @ S @ va @ self.at

    def scale_to(self, width, height):
        w = self.get_shape_width() or 1
        h = self.get_shape_height() or 1
        self.scale(width / w, height / h)

    def flip_horizontal(self):
        self.scale(-1, 1)

    def flip_vertical(self):
        self.scale(1, -1)

    # --- mouse
    def hit_test(self, pos):
        if self.hidden:
            return False
        pts = self.get_transformed_points() or [
            (self.get_shape_x(), self.get_shape_y()),
            (self.get_shape_x() + self.get_shape_width(), self.get_shape_y()),
            (self.get_shape_x() + self.get_shape_width(),
             self.get_shape_y() + self.get_shape_height()),
            (self.get_shape_x(), self.get_shape_y() + self.get_shape_height()),
        ]
        if len(pts) < 3:
            return False
        # simple point-in-polygon
        return _point_in_poly(pos, pts)

    def mouse_clicked(self):
        mc = self.mouse_click and not self.hidden
        self.mouse_click = False
        return mc

    def set_mouse_press(self, pos):
        self.mouseX, self.mouseY = pos
        self.mouse_click = True
        self.mousePress = True
        self.mouseDrag = False

    def set_mouse_release(self, pos):
        self.mousePress = False
        self.mouseDrag = False

    def set_mouse_motion(self, pos):
        if self.mousePress:
            self.mouseDrag = True
        self.mouseX, self.mouseY = pos

    def get_mouse_x(self):
        return self.mouseX

    def get_mouse_y(self):
        return self.mouseY

    # --- collision
    def _as_shapely(self):
        pts = self.get_transformed_points()
        if not pts or len(pts) < 3:
            return None
        return ShapelyPolygon(pts)

    def intersects(self, other):
        if self.hidden or other.hidden:
            return False
        if not HAS_SHAPELY:
            # fallback via pygame rect overlap
            r1 = pygame.Rect(self.get_shape_x(), self.get_shape_y(),
                             self.get_shape_width(), self.get_shape_height())
            r2 = pygame.Rect(other.get_shape_x(), other.get_shape_y(),
                             other.get_shape_width(), other.get_shape_height())
            return r1.colliderect(r2)
        p1 = self._as_shapely()
        p2 = other._as_shapely()
        return p1.intersects(p2) if (p1 and p2) else False

    def contains(self, other):
        if self.hidden or other.hidden:
            return False
        if not HAS_SHAPELY:
            r1 = pygame.Rect(self.get_shape_x(), self.get_shape_y(),
                             self.get_shape_width(), self.get_shape_height())
            r2 = pygame.Rect(other.get_shape_x(), other.get_shape_y(),
                             other.get_shape_width(), other.get_shape_height())
            return r1.contains(r2)
        p1 = self._as_shapely()
        p2 = other._as_shapely()
        return p1.contains(p2) if (p1 and p2) else False


# -----------------------
# Basic shapes
# -----------------------
class Rectangle(Shapes):
    def __init__(self, x=0, y=0, width=100, height=100, color="black"):
        self._surface_cache = None
        super().__init__(x, y, width, height, color)
        self.points = [
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height),
        ]

    def draw(self, screen):
        if self.hidden:
            return
        pts = self.get_transformed_points()
        if len(pts) >= 3:
            pygame.draw.polygon(screen, self.color, pts)


class Polygon(Shapes):
    def __init__(self, points, color="black"):
        if not points:
            points = [(0, 0), (1, 0), (1, 1)]
        super().__init__(points[0][0], points[0][1], 1, 1, color)
        self.points = list(points)

    def add(self, dx, dy):
        self.points.append((self.points[0][0] + dx, self.points[0][1] + dy))
        x, y, X, Y = bounds(self.points)
        self.x, self.y, self.width, self.height = x, y, X - x, Y - y

    def draw(self, screen):
        if self.hidden:
            return
        pts = self.get_transformed_points()
        if len(pts) >= 3:
            pygame.draw.polygon(screen, self.color, pts)


class Ellipse(Shapes):
    def __init__(self, x=0, y=0, width=200, height=100, color="black"):
        super().__init__(x, y, width, height, color)
        self.points = []
        a, b = width / 2.0, height / 2.0
        alpha = 0.0
        while alpha <= 2 * pi + 1e-6:
            xp = a * cos(alpha) + a + x
            yp = b * sin(alpha) + b + y
            self.points.append((xp, yp))
            alpha += 0.2

    def draw(self, screen):
        if self.hidden:
            return
        pts = self.get_transformed_points()
        if len(pts) >= 3:
            pygame.draw.polygon(screen, self.color, pts)


class Circle(Ellipse):
    def __init__(self, x=0, y=0, radius=50, color="black"):
        super().__init__(x, y, 2 * radius, 2 * radius, color)


class Picture(Shapes):
    def __init__(self, x=0, y=0, width=200, height=100, name="", color="black"):
        super().__init__(x, y, width, height, color)
        if not HAS_PIL:
            raise RuntimeError("Pillow (PIL) wird benötigt, um Bilder zu laden.")
        self.path = name
        self.scalex = 1.0
        self.scaley = 1.0
        self.angle = 0.0
        # load via PIL to get RGBA then make pygame Surface
        with Image.open(self.path).convert("RGBA") as im:
            self.orig_img = im.copy()
        self.base_img = self.orig_img.resize((width, height))
        self.points = [
            (x, y), (x + width, y), (x + width, y + height), (x, y + height)
        ]

    def _current_surface(self):
        w, h = self.base_img.size
        # pygame rotozoom: scale first, then rotate (angle CCW)
        scale = (self.scalex + self.scaley) / 2.0
        if scale <= 0:
            scale = 0.001
        surf = pygame.image.fromstring(self.base_img.tobytes(), self.base_img.size, self.base_img.mode).convert_alpha()
        surf = pygame.transform.rotozoom(surf, -self.angle, scale)
        return surf

    def draw(self, screen):
        if self.hidden:
            return
        surf = self._current_surface()
        rect = surf.get_rect()
        # Transformationsmatrix umsetzen: wir nehmen die transformierten Ecke oben-links
        x = self.get_shape_x()
        y = self.get_shape_y()
        rect.center = (self.get_center_x(), self.get_center_y())
        screen.blit(surf, rect.topleft)

    def move(self, *params):
        super().move(*params)

    def turn(self, *params):
        if len(params) == 1:
            self.angle += params[0]
            super().turn(*params)
        else:
            super().turn(*params)

    def scale(self, sx, sy):
        self.scalex *= sx
        self.scaley *= sy
        super().scale(sx, sy)


class Text(Shapes):
    def __init__(self, x=0, y=0, text="", color="black"):
        super().__init__(x, y, 10, 12, color)
        self.text = str(text)
        self.font_name = "freesansbold.ttf"
        self.weight_bold = False
        self.size = 20
        self.angle = 0

    def set_text(self, newtext):
        self.text = str(newtext)

    def set_font_monospaced(self, bold=False, fsize=12):
        self.font_name = "freesansbold.ttf"
        self.weight_bold = bool(bold)
        self.size = fsize

    def set_font_serif(self, bold=False, fsize=12):
        self.font_name = "freeserif.ttf"
        self.weight_bold = bool(bold)
        self.size = fsize

    def set_font_sans_serif(self, bold=False, fsize=12):
        self.font_name = "freesansbold.ttf" if bold else "freesans.ttf"
        self.weight_bold = bool(bold)
        self.size = fsize

    def set_font_color(self, color):
        self.set_color(color)

    def get_text(self):
        return self.text

    def turn(self, angle):
        self.angle = (self.angle + angle) % 360

    def draw(self, screen):
        if self.hidden:
            return
        try:
            font = pygame.font.Font(self.font_name, self.size)
        except Exception:
            font = pygame.font.SysFont("Arial", self.size, bold=self.weight_bold)
        surf = font.render(self.text, True, self.color)
        if self.angle:
            surf = pygame.transform.rotate(surf, -self.angle)
        rect = surf.get_rect(topleft=(self.x, self.y))
        screen.blit(surf, rect.topleft)


# -----------------------
# Sprite (Gruppe)
# -----------------------
class Sprite(Shapes):
    def __init__(self, shape: Shapes):
        super().__init__(0, 0, 10, 10, "black")
        self.objects = [shape]

    def add(self, shape):
        self.objects.append(shape)

    # Delegation
    def move(self, *params):
        for s in self.objects:
            s.move(*params)

    def move_to(self, x, y):
        self.move(x - self.get_shape_x(), y - self.get_shape_y())

    def turn(self, *params):
        if len(params) == 1:
            cx, cy = self.get_center_x(), self.get_center_y()
            for s in self.objects:
                s.turn(cx, cy, params[0])
        elif len(params) == 3:
            for s in self.objects:
                s.turn(*params)

    def set_direction(self, angle):
        for s in self.objects:
            s.set_direction(angle)

    # Geometrie über alle Objekte
    def get_shape_x(self):
        return min(s.get_shape_x() for s in self.objects)

    def get_shape_y(self):
        return min(s.get_shape_y() for s in self.objects)

    def get_max_x(self):
        return max(s.get_shape_x() + s.get_shape_width() for s in self.objects)

    def get_max_y(self):
        return max(s.get_shape_y() + s.get_shape_height() for s in self.objects)

    def get_shape_width(self):
        return self.get_max_x() - self.get_shape_x()

    def get_shape_height(self):
        return self.get_max_y() - self.get_shape_y()

    def get_center_x(self):
        return self.get_shape_x() + self.get_shape_width() / 2

    def get_center_y(self):
        return self.get_shape_y() + self.get_shape_height() / 2

    def contains(self, objekt: Shapes) -> bool:
        if not HAS_SHAPELY:
            r1 = pygame.Rect(self.get_shape_x(), self.get_shape_y(),
                             self.get_shape_width(), self.get_shape_height())
            r2 = pygame.Rect(objekt.get_shape_x(), objekt.get_shape_y(),
                             objekt.get_shape_width(), objekt.get_shape_height())
            return r1.contains(r2) and not self.is_hidden() and not objekt.is_hidden()
        # shapely union über alle Polygone
        polys1 = []
        for s in self.objects:
            p = ShapelyPolygon(s.get_transformed_points())
            polys1.append(p)
        u1 = unary_union(polys1)

        p2 = ShapelyPolygon(objekt.get_transformed_points())
        return u1.contains(p2) and not self.is_hidden() and not objekt.is_hidden()

    def intersects(self, shape2):
        for a in self.objects:
            for b in (shape2.objects if isinstance(shape2, Sprite) else [shape2]):
                if a.intersects(b):
                    return True
        return False

    def draw(self, screen):
        # Sprite selbst zeichnet nicht – die Kinder sind in der Scene eingetragen
        pass


# -----------------------
# Simple UI Widgets (pygame)
# -----------------------
class SASButton(Shapes):
    def __init__(self, x=10, y=10, w=120, h=40, text="Button", color="green"):
        super().__init__(x, y, w, h, color)
        self.text = text
        self.clicked_flag = False

    def set_click(self):
        self.clicked_flag = True

    def clicked(self):
        c = self.clicked_flag
        self.clicked_flag = False
        return c

    def draw(self, screen):
        if self.hidden:
            return
        rect_pts = self.get_transformed_points() or [
            (self.x, self.y),
            (self.x + self.width, self.y),
            (self.x + self.width, self.y + self.height),
            (self.x, self.y + self.height),
        ]
        pygame.draw.polygon(screen, self.color, rect_pts)
        # label
        try:
            font = pygame.font.SysFont("Arial", 18, bold=True)
        except Exception:
            font = pygame.font.Font(None, 18)
        label = font.render(self.text, True, (0, 0, 0))
        # zentriert in Button (vereinfacht)
        bx = self.get_shape_x() + (self.get_shape_width() - label.get_width()) // 2
        by = self.get_shape_y() + (self.get_shape_height() - label.get_height()) // 2
        screen.blit(label, (bx, by))

    def set_mouse_press(self, pos):
        super().set_mouse_press(pos)
        if self.hit_test(pos):
            self.set_click()


class SASLabel(Shapes):
    def __init__(self, x=10, y=10, w=120, h=30, text="", c="green"):
        super().__init__(x, y, w, h, c)
        self.text = text

    def set_text(self, txt):
        self.text = str(txt)

    def get_text(self):
        return self.text

    def draw(self, screen):
        if self.hidden:
            return
        rect_pts = [
            (self.x, self.y),
            (self.x + self.width, self.y),
            (self.x + self.width, self.y + self.height),
            (self.x, self.y + self.height),
        ]
        pygame.draw.polygon(screen, color_to_rgb("white"), rect_pts)
        pygame.draw.polygon(screen, self.color, rect_pts, width=2)
        font = pygame.font.SysFont("Arial", 18)
        label = font.render(self.text, True, (0, 0, 0))
        screen.blit(label, (self.x + 6, self.y + 4))


class Textfield(Shapes):
    def __init__(self, x=10, y=10, width=150, height=30):
        super().__init__(x, y, width, height, "black")
        self.text = ""
        self.active = False
        self.cursor_visible = True
        self._cursor_timer = 0

    def set_text(self, event_text):
        self.text = event_text

    def get_text(self):
        return self.text

    def delete_text(self):
        self.text = ""

    def set_activated(self, aktivieren):
        self.active = bool(aktivieren)

    def set_mouse_press(self, pos):
        super().set_mouse_press(pos)
        self.active = self.hit_test(pos)

    def draw(self, screen):
        # Rahmen
        rect = pygame.Rect(self.x, self.y, self.width, self.height)
        pygame.draw.rect(screen, (255, 255, 255), rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, width=2 if self.active else 1)
        # Text
        font = pygame.font.SysFont("Consolas", 18)
        surf = font.render(self.text, True, (0, 0, 0))
        screen.blit(surf, (self.x + 6, self.y + 6))
        # Cursor blinken
        self._cursor_timer = (self._cursor_timer + 1) % 30
        if self.active and self._cursor_timer < 15:
            cx = self.x + 6 + surf.get_width() + 2
            cy = self.y + 6
            pygame.draw.line(screen, (0, 0, 0), (cx, cy), (cx, cy + surf.get_height()), 1)

    # einfache Tastatureingabe – im mainloop aufzurufen
    def handle_keydown(self, key, unicode_char):
        if not self.active:
            return
        if key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif key == pygame.K_RETURN:
            pass
        else:
            if unicode_char and len(unicode_char) == 1 and unicode_char.isprintable():
                self.text += unicode_char


# -----------------------
# Utilities
# -----------------------
def _point_in_poly(pt, poly_pts):
    # ray casting
    x, y = pt
    inside = False
    n = len(poly_pts)
    for i in range(n):
        x1, y1 = poly_pts[i]
        x2, y2 = poly_pts[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1):
            inside = not inside
    return inside


# -----------------------
# Demo / usage
# -----------------------
if __name__ == "__main__":
    # globale view wie im Original
    view = View( WIDTH, HEIGHT, "white", "SAS-Pygame Demo")

    # Shapes
    r = Rectangle(100, 100, 120, 80, "red")
    e = Ellipse(300, 120, 160, 100, "blue")
    p = Polygon([(500, 100), (560, 160), (520, 220), (460, 180)], "green")
    t = Text(40, 20, "Hallo SAS→Pygame", "black")
    btn = SASButton(40, 520, 160, 40, "Drehen", "orange")
    lbl = SASLabel(220, 520, 180, 40, "Label", "blue")
    tf = Textfield(420, 520, 220, 40)

    # kleines Update: Button dreht Rechteck, Label zeigt Kollision an
    angle = 5

    # eigenes Event-Handling fürs Textfeld:
    def handle_textfield_keys():
        for event in pygame.event.get(pygame.KEYDOWN):
            # wir holen KEYDOWN Events, die noch in der Queue sind, vorsichtig:
            tf.handle_keydown(event.key, event.unicode)
            # gleichzeitig in den allgemeinen KeyBuffer schieben:
            name = pygame.key.name(event.key).title()
            view.keyBuffer.append(name)

    # Mainloop starten
    start = time.time()
    while view.running:
        view.process_events()      # verarbeitet Eingaben & Maus -> Shapes
        handle_textfield_keys()    # Textfeld tippen

        if btn.clicked():
            r.turn(angle)

        # einfache Bewegung per Pfeiltasten
        if view.key_left_pressed():
            r.move(-5, 0)
        if view.key_right_pressed():
            r.move(5, 0)
        if view.key_up_pressed():
            r.move(0, -5)
        if view.key_down_pressed():
            r.move(0, 5)

        # Label-Status: Schnitt?
        lbl.set_text("Intersects: " + ("Ja" if r.intersects(e) else "Nein"))

        view.scene.draw()
        view.clock.tick(60)

    pygame.quit()