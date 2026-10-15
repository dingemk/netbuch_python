"""Line debugger for the browser IDE; user source is compiled without rewriting."""

import ast
import base64
import bdb
import builtins
import inspect
import json
import linecache
import sys
import time
import types
from contextlib import redirect_stderr, redirect_stdout
from itertools import islice

from pyodide.ffi import run_sync

FILENAME = "/home/pyodide/netbuch_program.py"
_MISSING = object()


def preview(value, depth=0, seen=None):
    """Bounded previews that never invoke a user's __repr__ method."""
    kind = type(value)
    if kind in (str, bytes):
        return repr(value[:160]) + ("..." if len(value) > 160 else "")
    if kind in (int, float, complex, bool, type(None)):
        try:
            return repr(value)[:300]
        except ValueError:
            return "<int>"
    seen = set() if seen is None else seen
    if id(value) in seen:
        return "..."
    if kind in (list, tuple, dict, set, frozenset):
        if depth >= 3:
            return f"<{kind.__name__}, {len(value)} Elemente>"
        seen = seen | {id(value)}
        render = lambda item: preview(item, depth + 1, seen)
        if kind is dict:
            items = list(islice(value.items(), 10))
            body = ", ".join(f"{render(key)}: {render(item)}" for key, item in items)
            start, end = "{", "}"
        else:
            items = list(islice(value, 10))
            body = ", ".join(render(item) for item in items)
            start, end = ("[", "]") if kind is list else ("(", ")") if kind is tuple else ("{", "}")
            if kind is tuple and len(value) == 1:
                body += ","
        if len(value) > 10:
            body += ", ..."
        return (start + body + end)[:400]
    if kind is types.FunctionType:
        return f"<Funktion {value.__name__}>"
    return f"<{kind.__name__}>"


class Output:
    def __init__(self, bridge, error=False):
        self.bridge = bridge
        self.error = error

    def write(self, text):
        if text:
            self.bridge.output(str(text), self.error)
        return len(text)

    def flush(self):
        pass

    def isatty(self):
        return False


class Graphics:
    """Temporary graphics hooks; the underlying libraries remain unmodified."""

    def __init__(self, debugger):
        self.debugger = debugger
        self.patches = []
        self.pyplot = None
        self.pygame = None
        self.rc_context = None
        self.original_backend = None
        self.pygame_frame = None

    def patch(self, owner, name, replacement):
        self.patches.append((owner, name, getattr(owner, name, _MISSING)))
        setattr(owner, name, replacement)

    def delay(self, milliseconds):
        start = time.monotonic()
        end = start + max(0, float(milliseconds)) / 1000
        while time.monotonic() < end:
            self.debugger.wait(self.debugger.bridge.delay(min(40, (end - time.monotonic()) * 1000)))
            self.debugger.check_control()
        return round((time.monotonic() - start) * 1000)

    def setup(self, roots):
        if roots.intersection({"sas", "sasio"}):
            import sas

            def wait(view, milliseconds):
                if view._bridge is not None and not bool(view._bridge.isOpen()):
                    raise sas.SaSWindowClosed("Das SaS-Fenster wurde geschlossen.")
                view.step()
                self.delay(milliseconds)
                if view._bridge is not None and not bool(view._bridge.isOpen()):
                    raise sas.SaSWindowClosed("Das SaS-Fenster wurde geschlossen.")

            self.patch(sas.View, "wait", wait)
        if roots.intersection({"pygame", "sas_pygame"}):
            if self.debugger.bridge.synchronous:
                raise RuntimeError("Pygame benoetigt derzeit den Desktop-Debugger. Auf dem iPad funktionieren Turtle, SaS und Matplotlib.")
            import os
            import pygame

            dimensions = json.loads(str(self.debugger.bridge.dimensions()))
            for name, dimension in (("MAXWIDTH", "width"), ("MAXHEIGHT", "height")):
                value = max(1, int(dimensions[dimension]))
                self.debugger.namespace[name] = value
                self.patch(builtins, name, value)
            os.environ["SDL_EMSCRIPTEN_CANVAS_SELECTOR"] = "#canvas"
            self.pygame = pygame
            pygame.init()
            pygame.font.init()
            # SDL needs a valid display before the first debugger pause, even
            # when user code only reads the IDE constants or raises an error.
            pygame.display.set_mode((self.debugger.namespace["MAXWIDTH"], self.debugger.namespace["MAXHEIGHT"]))
            original_caption = pygame.display.set_caption

            def caption(title, *args):
                self.debugger.bridge.caption(str(title))
                return original_caption(title, *args)

            self.patch(pygame.display, "set_caption", caption)
            self.patch(pygame.time, "wait", self.delay)
            self.patch(pygame.time, "delay", self.delay)
        if "matplotlib" in roots:
            import matplotlib
            import matplotlib.pyplot as plt

            self.pyplot = plt
            # The default WebAgg backend needs a DOM and cannot be restored
            # inside a worker. That isolated runtime stays on Agg.
            self.original_backend = None if self.debugger.bridge.synchronous else plt.get_backend()
            plt.switch_backend("agg")
            self.rc_context = matplotlib.rc_context({
                "figure.figsize": (5, 3), "figure.autolayout": True, "font.size": 10,
            })
            self.rc_context.__enter__()
            self.patch(plt, "show", lambda *args, **kwargs: self.refresh(force=True))

            def pause(seconds):
                self.refresh(force=True)
                self.delay(seconds * 1000)

            self.patch(plt, "pause", pause)

    def refresh(self, force=False):
        if self.pygame is not None and self.pygame.display.get_init():
            surface = self.pygame.display.get_surface()
            if surface is not None:
                self.pygame_frame = json.dumps({
                    "layer": "pygame", "width": surface.get_width(), "height": surface.get_height(),
                    "data": base64.b64encode(self.pygame.image.tobytes(surface, "RGBA")).decode("ascii"),
                })
                self.debugger.bridge.frame(self.pygame_frame)
        if self.pyplot is not None:
            from matplotlib._pylab_helpers import Gcf

            manager = Gcf.get_active()
            if manager is not None:
                figure = manager.canvas.figure
                if force or figure.stale:
                    figure.canvas.draw()
                    width, height = figure.canvas.get_width_height()
                    self.debugger.bridge.frame(json.dumps({
                        "layer": "mpl", "width": width, "height": height,
                        "data": base64.b64encode(figure.canvas.buffer_rgba()).decode("ascii"),
                    }))

    def close(self):
        for owner, name, original in reversed(self.patches):
            if original is _MISSING:
                if hasattr(owner, name):
                    delattr(owner, name)
            else:
                setattr(owner, name, original)
        if self.pyplot is not None:
            self.pyplot.close("all")
            if self.original_backend is not None:
                self.pyplot.switch_backend(self.original_backend)
        if self.rc_context is not None:
            self.rc_context.__exit__(None, None, None)
        if self.pygame is not None:
            self.pygame.quit()
            if self.pygame_frame is not None:
                self.debugger.bridge.frame(self.pygame_frame)


class BrowserDebugger(bdb.Bdb):
    def __init__(self, bridge, source, breakpoints):
        super().__init__()
        self.bridge = bridge
        self.source = source
        self.namespace = {"__name__": "__main__", "__file__": FILENAME}
        self.last_yield = time.monotonic()
        self.names = set()
        self.graphics = Graphics(self)
        self.breakpoints = None
        self.update_breakpoints(breakpoints)

    def wait(self, value):
        return value if self.bridge.synchronous else run_sync(value)

    def update_breakpoints(self, lines):
        lines = sorted(set(int(line) for line in lines if int(line) > 0))
        if lines == self.breakpoints:
            return
        self.clear_all_breaks()
        for line in lines:
            self.set_break(FILENAME, line)
        self.breakpoints = lines

    def variables(self, values):
        result = []
        for name, value in sorted(values.items()):
            if name not in self.names or name.startswith("__"):
                continue
            result.append({"name": name, "type": type(value).__name__, "value": preview(value)})
            if len(result) >= 200:
                break
        return result

    def snapshot(self, frame=None):
        frames = []
        current = frame
        while current is not None:
            if current.f_code.co_filename == FILENAME:
                frames.append({
                    "id": str(id(current)),
                    "name": "Hauptprogramm" if current.f_code.co_name == "<module>" else current.f_code.co_name,
                    "line": current.f_lineno,
                    "locals": self.variables(current.f_locals),
                })
            current = current.f_back
        return {
            "line": frame.f_lineno if frame is not None else 0,
            "frames": frames,
            "globals": self.variables(self.namespace),
        }

    def check_control(self):
        command = json.loads(str(self.wait(self.bridge.pulse())))
        self.last_yield = time.monotonic()
        self.update_breakpoints(command.get("breakpoints", self.breakpoints))
        if command.get("action") == "stop":
            self.set_quit()
            raise bdb.BdbQuit

    def trace_dispatch(self, frame, event, arg):
        if frame.f_code.co_filename != FILENAME:
            return None
        # Yield while continuing too, so Stop remains usable in Python loops.
        if time.monotonic() - self.last_yield >= 0.04:
            self.graphics.refresh()
            self.check_control()
        result = super().trace_dispatch(frame, event, arg)
        # bdb normally skips calls without a breakpoint. Keep their line events
        # for cooperative interruption, including during Step Over.
        if event == "call" and result is None and not self.quitting:
            return self.trace_dispatch
        return result

    def user_line(self, frame):
        self.graphics.refresh()
        command = json.loads(str(self.wait(self.bridge.checkpoint(json.dumps(self.snapshot(frame))))))
        self.last_yield = time.monotonic()
        self.update_breakpoints(command.get("breakpoints", self.breakpoints))
        action = command.get("action", "into")
        if action == "stop":
            self.set_quit()
        elif action == "over":
            self.set_next(frame)
        elif action == "out":
            self.set_return(frame)
        elif action == "continue":
            # Keep tracing even with no breakpoints to allow interruption.
            self._set_stopinfo(self.botframe, None, -1)
        else:
            self.set_step()

    def user_return(self, frame, value):
        # Stop at the next executable caller line, not at the completed return.
        self.set_step()

    def read_input(self, prompt=""):
        response = json.loads(str(self.wait(self.bridge.input(str(prompt)))))
        if response.get("action") == "stop":
            raise bdb.BdbQuit
        return response.get("value", "")

    def run_source(self):
        previous_trace = sys.gettrace()
        previous_input = builtins.input
        state, message, snapshot = "finished", "Beendet", None
        # Use the same callable for the global hook and each frame's local hook.
        def trace(frame, event, arg):
            if frame.f_code.co_filename != FILENAME:
                return None
            self.trace_dispatch(frame, event, arg)
            return trace
        try:
            tree = ast.parse(self.source, filename=FILENAME)
            excluded = {"microbit", "calliope", "machine"}
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    roots = [(node.module or "").split(".")[0]]
                else:
                    roots = []
                if excluded.intersection(roots):
                    raise RuntimeError("Hardwaremodule wie Calliope sind im Debugger noch nicht integriert.")
                imported.update(roots)
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                    self.names.add(node.id)
                elif isinstance(node, ast.arg):
                    self.names.add(node.arg)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    self.names.add(node.name)
            compiled = compile(tree, FILENAME, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            if self.bridge.synchronous and compiled.co_flags & inspect.CO_COROUTINE:
                raise RuntimeError("Async-Programme werden im iPad-Debugger noch nicht unterstuetzt.")
            # Module bytecode keeps its globals and source lines. Calling it as
            # a Python function avoids eval's C trampoline on iOS.
            program = types.FunctionType(compiled, self.namespace)
            self.reset()
            self.botframe = sys._getframe()
            builtins.input = self.read_input
            with redirect_stdout(Output(self.bridge)), redirect_stderr(Output(self.bridge, True)):
                self.graphics.setup(imported)
                sys.settrace(trace)
                result = program()
                if inspect.isawaitable(result):
                    run_sync(result)
                self.graphics.refresh()
        except bdb.BdbQuit:
            state, message = "stopped", "Gestoppt"
        except BaseException as error:
            state = "error"
            message = f"{type(error).__name__}: {error}"
            frame = None
            error_line = 0
            traceback = error.__traceback__
            while traceback is not None:
                if traceback.tb_frame.f_code.co_filename == FILENAME:
                    frame = traceback.tb_frame
                    error_line = traceback.tb_lineno
                traceback = traceback.tb_next
            snapshot = self.snapshot(frame)
            if error_line:
                snapshot["line"] = error_line
                snapshot["frames"][0]["line"] = error_line
            if isinstance(error, SyntaxError):
                snapshot["line"] = error.lineno or 0
            self.bridge.output(message + "\n", True)
        finally:
            sys.settrace(previous_trace)
            builtins.input = previous_input
            try:
                self.graphics.close()
            except Exception as error:
                self.bridge.output(f"Grafik-Aufraeumen: {error}\n", True)
                if state != "error":
                    state, message = "error", f"Grafik-Aufraeumen: {error}"
            self.clear_all_breaks()
            snapshot = snapshot or self.snapshot()
            snapshot.update(state=state, message=message)
            self.bridge.finished(json.dumps(snapshot))


def run(source, breakpoints_json, bridge):
    linecache.cache[FILENAME] = (len(source), None, source.splitlines(True), FILENAME)
    debugger = BrowserDebugger(bridge, source, json.loads(breakpoints_json))
    try:
        debugger.run_source()
    finally:
        linecache.cache.pop(FILENAME, None)
