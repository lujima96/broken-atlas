# Pyodide SQLite wheel

The pinned Pyodide 0.27.7 SQLite wheel is mirrored here so the browser runtime can load it from the course origin. The build checks its SHA-256 against the installed Pyodide lockfile. The browser requests it on its first SQLite exercise.

The wheel contains the CPython 3.12.7 `sqlite3` module and SQLite 3.39.0. The [CPython license](CPython-LICENSE.txt) accompanies the module. SQLite is [in the public domain](https://www.sqlite.org/copyright.html).

- [Official release wheel](https://cdn.jsdelivr.net/pyodide/v0.27.7/full/sqlite3-1.0.0-cp312-cp312-pyodide_2024_0_wasm32.whl)
- [Pyodide source and packaging](https://github.com/pyodide/pyodide/tree/0.27.7/packages/sqlite3)
