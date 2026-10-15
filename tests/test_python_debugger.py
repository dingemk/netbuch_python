import importlib.util
from importlib.machinery import SourceFileLoader
import builtins
import json
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import patch


# Native tests exercise the debugger protocol; browser tests cover real JSPI.
ffi = types.ModuleType("pyodide.ffi")
ffi.run_sync = lambda value: value
sys.modules.setdefault("pyodide", types.ModuleType("pyodide"))
sys.modules["pyodide.ffi"] = ffi
loader = SourceFileLoader("browser_debugger", str(Path(__file__).parents[1] / "lib/python-debugger.py.txt"))
spec = importlib.util.spec_from_loader(loader.name, loader)
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)


class Bridge:
    synchronous = False
    def __init__(self, actions=None, breakpoints=None):
        self.snapshots = []
        self.actions = iter(actions or [])
        self.breakpoints = breakpoints or []
        self.text = ""
        self.result = None

    def checkpoint(self, data):
        self.snapshots.append(json.loads(data))
        return json.dumps({"action": next(self.actions, "continue"), "breakpoints": self.breakpoints})

    def pulse(self):
        return json.dumps({"action": "continue", "breakpoints": self.breakpoints})

    def input(self, prompt):
        return json.dumps({"value": "Ada"})

    def output(self, text, error=False):
        self.text += text

    def finished(self, data):
        self.result = json.loads(data)

    def delay(self, milliseconds):
        time.sleep(milliseconds / 1000)

    def dimensions(self):
        return json.dumps({"width": 600, "height": 400})


def execute(code, actions=None, breakpoints=None):
    bridge = Bridge(actions, breakpoints)
    engine.run(code, json.dumps(breakpoints or []), bridge)
    return bridge


class DebuggerTests(unittest.TestCase):
    def test_program_globals_include_standard_builtins(self):
        bridge = execute("assert '__builtins__' in globals()\nprint(__builtins__['len']([1, 2]))\n")
        self.assertEqual(bridge.result["state"], "finished", bridge.result["message"])
        self.assertEqual(bridge.text, "2\n")

    def test_datetime_strftime_in_module_and_function(self):
        source = (
            "from datetime import datetime\n"
            "now = datetime(2026, 1, 27, 13, 45, 6)\n"
            "time_str = now.strftime('%H:%M:%S')\n"
            "date_str = now.strftime('%d.%m.%Y')\n"
            "def format_time(value):\n"
            "    return value.strftime('%H:%M:%S')\n"
            "print(time_str, date_str, format_time(now))\n"
        )
        for actions in ([], ["over"] * 10, ["into"] * 10):
            with self.subTest(actions=actions):
                bridge = execute(source, actions)
                self.assertEqual(bridge.result["state"], "finished", bridge.result["message"])
                self.assertEqual(bridge.text, "13:45:06 27.01.2026 13:45:06\n")

    def test_pygame_ide_dimensions_are_scoped_and_do_not_shift_lines(self):
        pygame = types.ModuleType("pygame")
        pygame.init = pygame.quit = lambda: None
        pygame.font = types.SimpleNamespace(init=lambda: None)
        pygame.display = types.SimpleNamespace(set_caption=lambda *args: None, set_mode=lambda size: None, get_init=lambda: False)
        pygame.time = types.SimpleNamespace(wait=lambda ms: ms, delay=lambda ms: ms)
        with patch.dict(sys.modules, {"pygame": pygame}), patch.object(builtins, "MAXWIDTH", 123, create=True):
            had_height = hasattr(builtins, "MAXHEIGHT")
            previous_height = getattr(builtins, "MAXHEIGHT", None)
            bridge = execute("import pygame\nWIDTH = MAXWIDTH\nHEIGHT = MAXHEIGHT\nprint(WIDTH, HEIGHT)\n", ["over"] * 4)
            self.assertEqual(bridge.result["state"], "finished")
            self.assertEqual(bridge.text, "600 400\n")
            self.assertEqual([item["line"] for item in bridge.snapshots], [1, 2, 3, 4])
            self.assertEqual(builtins.MAXWIDTH, 123)
            self.assertEqual(hasattr(builtins, "MAXHEIGHT"), had_height)
            self.assertEqual(getattr(builtins, "MAXHEIGHT", None), previous_height)
            failed = execute("import pygame\nWIDTH = UNKNOWN_DIMENSION\n")
            self.assertEqual(failed.result["state"], "error")
            self.assertIn("NameError", failed.result["message"])
            self.assertEqual(builtins.MAXWIDTH, 123)
            self.assertEqual(hasattr(builtins, "MAXHEIGHT"), had_height)

    def test_sas_wait_keeps_source_lines_and_restores_method(self):
        import sas
        original = sas.View.wait
        bridge = execute("from sas import *\nv = View(100, 80)\nv.wait(1)\nprint('sas')\n", ["over"] * 4)
        self.assertEqual([item["line"] for item in bridge.snapshots], [1, 2, 3, 4])
        self.assertEqual(bridge.result["state"], "finished")
        self.assertEqual(bridge.text, "sas\n")
        self.assertIs(sas.View.wait, original)

    def test_sas_wait_can_be_stopped_and_restores_method(self):
        import sas
        original = sas.View.wait
        bridge = Bridge()
        bridge.pulse = lambda: json.dumps({"action": "stop"})
        engine.run("from sas import *\nv = View(100, 80)\nv.wait(60000)\nprint('must not run')\n", "[]", bridge)
        self.assertEqual(bridge.result["state"], "stopped")
        self.assertNotIn("must not run", bridge.text)
        self.assertIs(sas.View.wait, original)
        self.assertIsNone(sys.gettrace())

    def test_step_pauses_before_assignment(self):
        bridge = execute("x = 5\ny = 10\nz = x + y\nprint(z)\n", ["into"] * 4)
        self.assertEqual([item["line"] for item in bridge.snapshots], [1, 2, 3, 4])
        self.assertEqual(bridge.snapshots[0]["globals"], [])
        self.assertEqual({v["name"]: v["value"] for v in bridge.snapshots[2]["globals"]}, {"x": "5", "y": "10"})
        self.assertEqual(bridge.text, "15\n")
        self.assertEqual(bridge.result["state"], "finished")

    def test_into_and_out_follow_real_frames(self):
        bridge = execute("def add(a, b):\n    total = a + b\n    return total\nx = add(2, 3)\nprint(x)\n", ["over", "into", "out", "continue"])
        self.assertEqual([item["line"] for item in bridge.snapshots], [1, 4, 2, 5])
        self.assertEqual([frame["name"] for frame in bridge.snapshots[2]["frames"]], ["add", "Hauptprogramm"])
        self.assertEqual({v["name"]: v["value"] for v in bridge.snapshots[2]["frames"][0]["locals"]}, {"a": "2", "b": "3"})

    def test_over_skips_function_body(self):
        bridge = execute("def square(n):\n    return n * n\nx = square(3)\nprint(x)\n", ["over", "over", "continue"])
        self.assertEqual([item["line"] for item in bridge.snapshots], [1, 3, 4])
        self.assertEqual(bridge.text, "9\n")

    def test_loop_breakpoint_is_repeated(self):
        bridge = execute("total = 0\nfor i in range(3):\n    total += i\nprint(total)\n", breakpoints=[3])
        self.assertEqual([item["line"] for item in bridge.snapshots], [1, 3, 3, 3])
        self.assertEqual(bridge.text, "3\n")

    def test_stop_never_executes_next_statement_and_restores_runtime(self):
        original_input = __builtins__["input"] if isinstance(__builtins__, dict) else __builtins__.input
        bridge = execute("print('must not run')\n", ["stop"])
        self.assertEqual(bridge.result["state"], "stopped")
        self.assertEqual(bridge.text, "")
        self.assertIsNone(sys.gettrace())
        import builtins
        self.assertIs(builtins.input, original_input)
        self.assertEqual(execute("print('normal')").text, "normal\n")

    def test_errors_include_actual_source_line(self):
        bridge = execute("x = 5\ny = x / 0\n")
        self.assertEqual(bridge.result["state"], "error")
        self.assertEqual(bridge.result["line"], 2)
        self.assertIn("ZeroDivisionError", bridge.result["message"])
        syntax = execute("if True\n    pass\n")
        self.assertEqual(syntax.result["line"], 1)
        self.assertIsNone(sys.gettrace())

    def test_input_is_resumable(self):
        bridge = execute("name = input('Name: ')\nprint(name)\n")
        self.assertEqual(bridge.text, "Ada\n")

    def test_worker_transport_never_requires_stack_switching(self):
        bridge = Bridge(["into", "continue"])
        bridge.synchronous = True
        with patch.object(engine, "run_sync", side_effect=AssertionError("Unexpected stack switch")):
            engine.run("name = input('Name: ')\nprint(name)\n", "[]", bridge)
        self.assertEqual(bridge.result["state"], "finished")
        self.assertEqual(bridge.text, "Ada\n")

    def test_module_entry_preserves_imports_and_function_globals(self):
        bridge = execute("from math import *\nfactor = 2\ndef scaled(n):\n    return factor * sqrt(n)\nprint(scaled(9))\n")
        self.assertEqual(bridge.result["state"], "finished")
        self.assertEqual(bridge.text, "6.0\n")

    def test_async_worker_program_reports_limitation_without_creating_coroutine(self):
        bridge = Bridge()
        bridge.synchronous = True
        engine.run("import asyncio\nawait asyncio.sleep(0)\n", "[]", bridge)
        self.assertEqual(bridge.result["state"], "error")
        self.assertIn("Async-Programme", bridge.result["message"])
        self.assertIsNone(sys.gettrace())

    def test_finally_does_not_move_the_reported_error_line(self):
        bridge = execute("try:\n    1 / 0\nfinally:\n    x = 1\n")
        self.assertEqual(bridge.result["line"], 2)

    def test_continuing_loop_can_be_interrupted_without_breakpoints(self):
        bridge = Bridge()
        bridge.pulse = lambda: json.dumps({"action": "stop"})
        engine.run("while True:\n    pass\n", "[]", bridge)
        self.assertEqual(bridge.result["state"], "stopped")
        self.assertIsNone(sys.gettrace())

    def test_step_over_can_interrupt_an_infinite_function(self):
        bridge = Bridge(["over", "over"])
        bridge.pulse = lambda: json.dumps({"action": "stop"})
        engine.run("def forever():\n    while True:\n        pass\nforever()\n", "[]", bridge)
        self.assertEqual(bridge.result["state"], "stopped")
        self.assertIsNone(sys.gettrace())

    def test_previews_do_not_execute_user_repr(self):
        class Value:
            def __repr__(self):
                raise AssertionError("__repr__ must not run")
        self.assertEqual(engine.preview([Value()]), "[<Value>]")
        values = []
        values.append(values)
        self.assertEqual(engine.preview(values), "[...]")
        self.assertLess(len(engine.preview(list(range(100000)))), 400)


if __name__ == "__main__":
    unittest.main()
