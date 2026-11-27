from contextlib import contextmanager, redirect_stdout
from io import StringIO
import json
import sys
import traceback


@contextmanager
def _input_lines(lines):
    previous = sys.stdin
    sys.stdin = StringIO("".join(line + "\n" for line in lines))
    try:
        yield
    finally:
        sys.stdin = previous


def _same_value(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_value(item, target) for item, target in zip(actual, expected)
        )
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same_value(actual[key], expected[key]) for key in expected
        )
    return actual == expected


def _display(value):
    return repr(value)[:500]


def _diagnostic(error, filename):
    frames = [frame for frame in traceback.extract_tb(error.__traceback__) if frame.filename == filename]
    line = getattr(error, "lineno", None) or (frames[-1].lineno if frames else None)
    if isinstance(error, IndentationError):
        clue = "Check the spaces at the start of this line. A block after a colon needs consistent indentation."
    elif isinstance(error, SyntaxError):
        clue = "Inspect this line and the line before it for an unclosed bracket, missing colon, or incomplete expression."
    elif isinstance(error, NameError):
        clue = "Check that this name is spelled consistently and assigned before Python uses it."
    elif isinstance(error, TypeError):
        clue = "Inspect the types of the values involved here. A string, number, and list support different operations."
    elif isinstance(error, ValueError):
        clue = "Check the value supplied to the operation. For int(), the text must describe a whole number."
    elif isinstance(error, EOFError):
        clue = "Check how many times your program calls input(). It has already read every supplied line."
    elif isinstance(error, IndexError):
        clue = "Check whether that position exists in the list, especially when the list is empty."
    elif isinstance(error, KeyError):
        clue = "Check whether the dictionary contains that key. For an optional field, consider supplying a default."
    else:
        clue = "Trace the values used at the failing line and compare them with the task's input contract."
    return {
        "message": "".join(traceback.format_exception_only(type(error), error)).strip()[:1200],
        "clue": clue,
        "line": line,
        "raw": "".join(traceback.format_exception(type(error), error, error.__traceback__))[:3000],
    }


def grade(payload):
    submitted = json.loads(payload)
    filename = submitted["filename"]
    results = []
    try:
        compiled = compile(submitted["code"], filename, "exec")
        if submitted["mode"] == "run":
            with _input_lines(submitted.get("input", [])):
                exec(compiled, {"__name__": "__main__"})
            return json.dumps({"cases": []})
    except (Exception, SystemExit) as error:
        return json.dumps({"cases": [], "diagnostic": _diagnostic(error, filename)})

    for case in submitted["cases"]:
        namespace = {"__name__": "__atlas_submission__"}
        try:
            if not submitted.get("entry"):
                output = StringIO()
                with _input_lines(case.get("stdin", [])), redirect_stdout(output):
                    exec(compiled, {"__name__": "__main__"})
                actual = output.getvalue()
                results.append({"status": "pass" if actual == case["expected"] else "fail",
                                "actual": _display(actual)})
                continue

            exec(compiled, namespace)
            entry = namespace.get(case.get("invoke", submitted["entry"]))
            if not callable(entry):
                results.append({"status": "fail", "detail": "Define the named function in the task contract."})
                continue

            called = False
            required_helper = case.get("usesHelper")
            if required_helper and callable(namespace.get(required_helper)):
                helper = namespace[required_helper]

                def count_helper_call(*args, **kwargs):
                    nonlocal called
                    called = True
                    return helper(*args, **kwargs)

                namespace[required_helper] = count_helper_call

            actual = entry(*case["args"])
            if required_helper and not called:
                results.append({"status": "fail", "actual": _display(actual),
                                "detail": "Call the required helper while processing this case."})
            else:
                results.append({"status": "pass" if _same_value(actual, case["expected"]) else "fail",
                                "actual": _display(actual)})
        except (Exception, SystemExit) as error:
            results.append({"status": "error", "diagnostic": _diagnostic(error, filename)})
    return json.dumps({"cases": results})
