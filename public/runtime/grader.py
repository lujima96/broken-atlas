from contextlib import contextmanager, redirect_stderr, redirect_stdout
from importlib import import_module
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults
import json
import math
import os
import runpy
import sys
import traceback
import unittest


@contextmanager
def _input_lines(lines):
    previous = sys.stdin
    sys.stdin = StringIO("".join(line + "\n" for line in lines))
    try:
        yield
    finally:
        sys.stdin = previous


def _same_value(actual, expected, tolerance=None):
    if tolerance is not None and type(actual) in (int, float) and type(expected) in (int, float):
        return math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance)
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_value(item, target, tolerance) for item, target in zip(actual, expected)
        )
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same_value(actual[key], expected[key], tolerance) for key in expected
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
    elif isinstance(error, ImportError):
        clue = "Check the module filename and whether it defines the name being imported."
    elif isinstance(error, OSError):
        clue = "Check the file path and handle the case where Python cannot open or read it."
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


def _safe_project_path(root, name):
    path = (root / name).resolve()
    if root not in path.parents:
        raise ValueError("Project files must stay inside the project directory.")
    return path


@contextmanager
def _project_directory(files):
    previous_cwd = Path.cwd()
    previous_path, previous_argv = sys.path[:], sys.argv[:]
    write_bytecode = sys.dont_write_bytecode
    modules = {Path(name).stem for name in files if name.endswith(".py") and "/" not in name}
    previous_modules = {name: sys.modules.pop(name) for name in modules if name in sys.modules}
    with TemporaryDirectory(prefix="atlas-project-") as directory:
        root = Path(directory).resolve()
        try:
            for name, text in files.items():
                path = _safe_project_path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            os.chdir(root)
            sys.path.insert(0, str(root))
            sys.dont_write_bytecode = True
            yield root
        finally:
            os.chdir(previous_cwd)
            sys.path[:] = previous_path
            sys.argv[:] = previous_argv
            sys.dont_write_bytecode = write_bytecode
            for name in modules:
                sys.modules.pop(name, None)
            sys.modules.update(previous_modules)
            sys.path_importer_cache.pop(str(root), None)


def _command(filename, argv):
    out, err = StringIO(), StringIO()
    sys.argv = [filename, *argv]
    status = 0
    with redirect_stdout(out), redirect_stderr(err):
        try:
            runpy.run_path(str(Path(filename).resolve()), run_name="__main__")
        except SystemExit as error:
            if error.code is None or isinstance(error.code, int):
                status = int(error.code or 0)
            else:
                print(error.code, file=sys.stderr)
                status = 1
    return {"stdout": out.getvalue(), "stderr": err.getvalue(), "status": status}


def _unittest_result(module):
    output = StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        suite = unittest.TestLoader().loadTestsFromName(module)
        result = unittest.TextTestRunner(stream=output, verbosity=1).run(suite)
    if result.errors:
        actual = "test errors"
    elif result.failures:
        actual = "catches defect"
    elif result.testsRun:
        actual = "passes"
    else:
        actual = "no tests found"
    return actual, output.getvalue()[-1300:]


def _http_checks(root, plan):
    module = import_module(plan["module"])
    factory = getattr(module, plan["factory"])
    db_path = str(root / "readings.sqlite3")
    app = factory(db_path)
    checks = []
    for request in plan["requests"]:
        if request.get("reopen"):
            for name, module in list(sys.modules.items()):
                origin = getattr(module, "__file__", None)
                if origin and str(origin).startswith(str(root) + os.sep):
                    sys.modules.pop(name, None)
            factory = getattr(import_module(plan["module"]), plan["factory"])
            app = factory(db_path)
        parts = urlsplit(request["path"])
        raw = request.get("raw")
        if raw is None and "body" in request:
            raw = json.dumps(request["body"])
        data = (raw or "").encode("utf-8")
        env = {}
        setup_testing_defaults(env)
        env.update(
            REQUEST_METHOD=request["method"],
            PATH_INFO=parts.path,
            QUERY_STRING=parts.query,
            CONTENT_TYPE="application/json" if raw is not None else "",
            CONTENT_LENGTH=str(len(data)),
            **{"wsgi.input": BytesIO(data)},
        )
        captured = {}

        def start_response(status, headers, exc_info=None):
            if exc_info and captured:
                raise exc_info[1].with_traceback(exc_info[2])
            captured["status"] = int(status.split(" ", 1)[0])
            captured["headers"] = {key.lower(): value for key, value in headers}

        response = app(env, start_response)
        try:
            value = b"".join(response).decode("utf-8")
        finally:
            if hasattr(response, "close"):
                response.close()
        try:
            body = json.loads(value)
        except json.JSONDecodeError:
            body = value
        result = {"status": captured["status"], "body": body}
        headers = captured["headers"]
        if headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
            result["contentType"] = headers.get("content-type")
        if "allow" in headers:
            result["allow"] = headers["allow"]
        checks.append(result)
    return checks


def _project_diagnostic(error, root, files):
    names = {str(root / name): name for name in files if name.endswith(".py")}
    filename = names.get(getattr(error, "filename", None))
    if not filename:
        for frame in reversed(traceback.extract_tb(error.__traceback__)):
            if frame.filename in names:
                filename = names[frame.filename]
                break
    diagnostic = _diagnostic(error, str(root / filename) if filename else "")
    if filename:
        diagnostic["file"] = filename
    return diagnostic


def _grade_project(submitted):
    project = submitted["project"]
    source = {**project.get("assets", {}), **submitted["files"]}
    filename = submitted["filename"]
    if submitted["mode"] == "run":
        with _project_directory(source) as root:
            try:
                if "demo" in project:
                    plan = project["demo"]
                    results = _http_checks(root, plan)
                    lines = [f'{request["method"]} {request["path"]} → {result["status"]}\n{json.dumps(result["body"], ensure_ascii=False)}'
                             for request, result in zip(plan["requests"], results)]
                    return {"cases": [], "stdout": "\n\n".join(lines) + "\n"}
                result = _command(filename, project["argv"])
                return {"cases": [], **result}
            except (Exception, SystemExit) as error:
                return {"cases": [], "diagnostic": _project_diagnostic(error, root, source)}

    results = []
    for case in submitted["cases"]:
        check = case["project"]
        kind = check["type"]
        expected = case["expected"]
        detail = None
        if kind == "readme":
            readme = {line.strip() for line in source.get("README.md", "").splitlines()}
            actual = "documented" if all(line in readme for line in check["lines"]) else "commands are missing"
            if actual != expected:
                detail = "Include these exact commands: " + " | ".join(check["lines"])
        else:
            files = {**source, **check.get("fixtures", {}), **check.get("defect", {})}
            with _project_directory(files) as root:
                try:
                    if kind == "command":
                        actual = _command(filename, check["argv"])
                    elif kind == "http":
                        actual = _http_checks(root, check)
                    else:
                        actual, detail = _unittest_result(check["module"])
                except (Exception, SystemExit) as error:
                    results.append({"status": "error", "diagnostic": _project_diagnostic(error, root, files)})
                    continue
        actual_text = json.dumps(actual, ensure_ascii=False, indent=2)[:6000] if kind == "http" else _display(actual)
        item = {"status": "pass" if _same_value(actual, expected) else "fail", "actual": actual_text}
        if detail and actual != expected:
            item["detail"] = detail
        results.append(item)
    return {"cases": results}


def grade(payload):
    submitted = json.loads(payload)
    if submitted.get("project"):
        return json.dumps(_grade_project(submitted))
    filename = submitted["filename"]
    results = []
    try:
        compiled = compile(submitted["code"], filename, "exec")
        if submitted["mode"] == "run":
            sample = submitted.get("sample") and submitted.get("entry")
            namespace = {"__name__": "__atlas_submission__" if sample else "__main__"}
            with _input_lines(submitted.get("input", [])):
                exec(compiled, namespace)
                if sample:
                    case = submitted["cases"][0]
                    entry_name = case.get("invoke", submitted["entry"])
                    entry = namespace.get(entry_name)
                    if not callable(entry):
                        raise NameError(f"Define the function {entry_name} to run the example.")
                    arguments = ", ".join(_display(value) for value in case["args"])
                    print(f"Example: {entry_name}({arguments})")
                    actual = entry(*case["args"])
                    print(f"Returned: {_display(actual)}")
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
                results.append({"status": "pass" if _same_value(actual, case["expected"], submitted.get("numericTolerance")) else "fail",
                                "actual": _display(actual)})
        except (Exception, SystemExit) as error:
            results.append({"status": "error", "diagnostic": _diagnostic(error, filename)})
    return json.dumps({"cases": results})
