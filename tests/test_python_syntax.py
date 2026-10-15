import importlib.util
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import unittest
from unittest.mock import patch


loader = SourceFileLoader("python_syntax", str(Path(__file__).parents[1] / "lib/python-syntax.py.txt"))
spec = importlib.util.spec_from_loader(loader.name, loader)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class SyntaxTests(unittest.TestCase):
    def check(self, source):
        return json.loads(checker.check(source))

    def test_valid_source_and_top_level_await(self):
        for source in ("", "# comment\n", "x = 5\nprint(x)\n", "await main()\n", "async def main():\n    await task()\n"):
            self.assertEqual(self.check(source), [])

    def test_never_runs_source_or_imports(self):
        with patch("builtins.open", side_effect=AssertionError("must not execute")):
            self.assertEqual(self.check("import definitely_not_installed\nopen('do-not-create', 'w')\nraise RuntimeError('must not execute')\n"), [])

    def test_missing_colon_has_original_line(self):
        error, = self.check("x = 1\nif x > 0\n    print(x)\n")
        self.assertEqual(error["line"], 2)
        self.assertEqual(error["type"], "SyntaxError")
        self.assertIn(":", error["message"])

    def test_indentation_errors(self):
        error, = self.check("if True:\nprint('no indentation')\n")
        self.assertEqual(error["type"], "IndentationError")
        self.assertEqual(error["line"], 2)

    def test_checks_compiler_context_not_just_ast_parsing(self):
        for source in ("return 1\n", "break\n", "continue\n"):
            self.assertEqual(self.check(source)[0]["type"], "SyntaxError")

    def test_unicode_positions_and_unclosed_parenthesis(self):
        source = "print('\U0001f600'); if True\n"
        error, = self.check(source)
        self.assertEqual(error["line"], 1)
        self.assertGreater(error["column"], source.index(";"))
        self.assertEqual(self.check("values = [1, 2\n")[0]["line"], 1)

    def test_repair_has_no_stale_diagnostic(self):
        self.assertEqual(len(self.check("if True\n    pass\n")), 1)
        self.assertEqual(self.check("if True:\n    pass\n"), [])


if __name__ == "__main__":
    unittest.main()
