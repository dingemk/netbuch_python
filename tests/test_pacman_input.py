import ast
from pathlib import Path
import types
import unittest


class PacmanInputTests(unittest.TestCase):
    def load(self, events):
        pygame = types.SimpleNamespace(QUIT=0, KEYDOWN=1, KEYUP=2, K_RIGHT=3,
                                       K_DOWN=4, K_LEFT=5, K_UP=6, K_ESCAPE=7)
        pygame.event = types.SimpleNamespace(get=lambda: events)
        source = Path(__file__).parents[1] / "turtle/pacman.py.txt"
        tree = ast.parse(source.read_text())
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     and node.name in {"handle_events", "move_pacman"}]
        namespace = {"pygame": pygame, "ROWS": 9, "COLS": 14}
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), "exec"), namespace)
        held = dict.fromkeys([pygame.K_RIGHT, pygame.K_DOWN, pygame.K_LEFT, pygame.K_UP], False)
        return pygame, namespace, held

    def test_short_tap_in_one_event_batch_moves_once(self):
        events = [types.SimpleNamespace(type=1, key=3), types.SimpleNamespace(type=2, key=3)]
        pygame, ns, held = self.load(events)
        running, held, pressed = ns["handle_events"](held)
        self.assertTrue(running)
        self.assertFalse(held[pygame.K_RIGHT])
        frame_keys = {key: value or key in pressed for key, value in held.items()}
        level = [[0] * 16 for _ in range(12)]
        self.assertEqual(ns["move_pacman"](frame_keys, (1, 1), level, 0)[0], (2, 1))
        events.clear()
        _, held, pressed = ns["handle_events"](held)
        self.assertFalse(held[pygame.K_RIGHT])
        self.assertEqual(pressed, set())

    def test_held_key_and_release(self):
        events = [types.SimpleNamespace(type=1, key=3)]
        pygame, ns, held = self.load(events)
        _, held, _ = ns["handle_events"](held)
        events.clear()
        _, held, _ = ns["handle_events"](held)
        self.assertTrue(held[pygame.K_RIGHT])
        events.append(types.SimpleNamespace(type=2, key=3))
        _, held, pressed = ns["handle_events"](held)
        self.assertFalse(held[pygame.K_RIGHT])
        self.assertEqual(pressed, set())

    def test_escape_and_window_close(self):
        for event in [types.SimpleNamespace(type=1, key=7), types.SimpleNamespace(type=0)]:
            _, ns, held = self.load([event])
            self.assertFalse(ns["handle_events"](held)[0])

    def test_example_copies_match(self):
        root = Path(__file__).parents[1]
        self.assertEqual((root / "turtle/pacman.py.txt").read_bytes(),
                         (root / "turtlebeispiele/pacman.py.txt").read_bytes())


if __name__ == "__main__":
    unittest.main()
