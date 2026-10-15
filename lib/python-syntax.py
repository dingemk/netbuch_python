"""Compile editor text without importing or executing any part of it."""

import ast
import json
import warnings


def check(source):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            compile(source, "<editor>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT, dont_inherit=True)
    except SyntaxError as error:
        return json.dumps([{
            "type": type(error).__name__,
            "message": error.msg,
            "line": error.lineno or 1,
            "column": error.offset or 1,
            "endLine": error.end_lineno or error.lineno or 1,
            "endColumn": error.end_offset or error.offset or 1,
        }])
    return "[]"
