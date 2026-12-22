"""Serve the practice site and judge trusted local Java and C++ solutions."""

import argparse
import hmac
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import secrets
import signal
import subprocess
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import webbrowser

HERE = Path(__file__).resolve().parent
PACKAGE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else HERE
SITE = PACKAGE / "site" if getattr(sys, "frozen", False) else HERE.parent / "site"
TOOLS = PACKAGE / "toolchains"
WINDOWS = os.name == "nt"
EXE = ".exe" if WINDOWS else ""
COMPILE_LIMIT = 180
JUDGE_LOCK = threading.Lock()

JAVA_TYPES = {"number": "int", "wide": "long", "real": "double", "string": "String", "boolean": "boolean",
              "TreeNode": "TreeNode", "ListNode": "ListNode"}
JAVA_READ = {"number": "integer", "wide": "wide", "real": "real", "string": "string", "boolean": "bool",
             "TreeNode": "tree", "ListNode": "list"}
CPP_READ = {**JAVA_READ, "string": "readString"}


def locate(relative, fallback):
    bundled = TOOLS / (relative + EXE)
    if bundled.is_file():
        return str(bundled)
    if not getattr(sys, "frozen", False):
        return shutil.which(fallback)
    return None


def commands():
    javac = locate("jdk/bin/javac", "javac")
    java = locate("jdk/bin/java", "java")
    zig = locate("zig/zig", "zig")
    if zig:
        machine = {"arm64": "aarch64", "AMD64": "x86_64"}.get(platform.machine(), platform.machine())
        # An explicit macOS target uses Zig's bundled libSystem stubs and avoids
        # probing the user's SDK. GNU on Windows and musl on Linux are bundled.
        target_os = {"darwin": "macos.13.0", "win32": "windows-gnu", "linux": "linux-musl"}[sys.platform]
        compiler = [zig, "c++", "-target", f"{machine}-{target_os}"]
    else:
        compiler = [locate("zig/zig", "clang++")]
    return {"java": [javac, java] if javac and java else None,
            "cpp": compiler if compiler[0] else None}


def read_expr(kind, language):
    if language == "java":
        if kind.endswith("[]"):
            item = kind[:-2]
            component = JAVA_TYPES[item.rstrip("[]")] + "[]" * item.count("[]")
            return f"array({component}.class, () -> {read_expr(item, language)})"
        if kind == "boolean":
            return "(integer() != 0)"
        return JAVA_READ[kind] + "()"
    if kind.endswith("[]"):
        return f"judge::array([] {{ return {read_expr(kind[:-2], language)}; }})"
    if kind == "boolean":
        return "(judge::integer() != 0)"
    return f"judge::{CPP_READ[kind]}()"


def write_value(output, kind, value):
    if kind.endswith("[]") or kind in ("TreeNode", "ListNode"):
        items = value or []
        if kind == "TreeNode" and items and items[0] is None:
            items = []
        output.write(f"{len(items)}\n")
        subtype = kind[:-2] if kind.endswith("[]") else "number"
        for item in items:
            write_value(output, subtype, item)
    elif kind == "string":
        output.write(value.encode("utf-8").hex() + "\n")
    else:
        output.write(("_" if value is None else str(value) if kind == "real" else str(int(value))) + "\n")


def source(problem, language, code):
    java = language == "java"
    types, _ = problem["native"]
    statements = []
    for i, kind in enumerate(types):
        if java:
            signature = JAVA_TYPES[kind.rstrip("[]")] + "[]" * kind.count("[]")
        else:
            signature = "auto"
        statements.append(f"{signature} arg{i} = {read_expr(kind, language)};")
    if problem.get("link"):
        head, pos = problem["link"]
        prefix = "" if java else "judge::"
        statements.append(f"{prefix}link(arg{head}, arg{pos});")
    args = ", ".join(f"arg{i}" for i in range(len(types)))
    call = f"{'new Solution()' if java else 'Solution()'}.{problem['fn']}({args})"
    encode = "json" if java else "judge::json"
    statement = f"output = {encode}({call});"
    if problem["ret"] in ("TreeNode", "ListNode") and java:
        statement = f"var node = {call}; output = node == null ? \"[]\" : json(node);"
    template = (HERE / ("Harness.java" if java else "harness.cpp")).read_text(encoding="utf-8")
    template = template.replace("// ARGUMENTS", "\n        ".join(statements))
    template = template.replace("// CALL", statement)
    if java:
        return template, code
    return template.replace("// SOLUTION", '#line 1 "Solution.cpp"\n' + code + '\n#line 1 "harness.cpp"'), None


def timed_run(args, folder, limit, stdin, log):
    # Keep output off the pipes so a program that prints heavily can't block the judge.
    env = os.environ.copy()
    for name in ("CLASSPATH", "JDK_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS",
                 "SDKROOT", "CPATH", "CPLUS_INCLUDE_PATH", "LIBRARY_PATH"):
        env.pop(name, None)
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        original_library_path = env.pop("LD_LIBRARY_PATH_ORIG", None)
        if original_library_path is None:
            env.pop("LD_LIBRARY_PATH", None)
        else:
            env["LD_LIBRARY_PATH"] = original_library_path
    with log.open("wb") as output:
        with subprocess.Popen(args, cwd=folder, stdin=stdin, stdout=output, stderr=output,
                              env=env, start_new_session=not WINDOWS,
                              creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0) as child:
            try:
                return child.wait(timeout=limit)
            except subprocess.TimeoutExpired:
                if WINDOWS:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(child.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW, check=False)
                    child.kill()
                else:
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                raise


def tail(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 6000))
        return stream.read().decode("utf-8", errors="replace")


def valid_argument(kind, value):
    if kind.endswith("[]"):
        return isinstance(value, list) and all(valid_argument(kind[:-2], item) for item in value)
    if kind == "ListNode":
        return valid_argument("number[]", value)
    if kind == "TreeNode":
        if not isinstance(value, list):
            return False
        slots = 1
        for node in value:
            if not slots or (node is not None and not valid_argument("number", node)):
                return False
            slots += -1 if node is None else 1
        return True
    if kind == "string":
        return isinstance(value, str)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "real":
        return type(value) in (int, float) and math.isfinite(value)
    bits = 64 if kind == "wide" else 32
    return type(value) is int and -(2 ** (bits - 1)) <= value < 2 ** (bits - 1)


def judge(problem, language, code, submit, tool, custom=None):
    if submit:
        cases = problem["tests"]
    elif custom is None:
        cases = problem["tests"][:problem["ex"]]
    else:
        types = problem["native"][0]
        if not isinstance(custom, list) or len(custom) != len(types):
            return {"fatal": "Provide one value for each parameter."}
        for (name, _), kind, value in zip(problem["params"], types, custom):
            if not valid_argument(kind, value):
                return {"fatal": f"Invalid input for {name}. Check the type and numeric range."}
        if problem.get("link"):
            head, pos = problem["link"]
            if not -1 <= custom[pos] < len(custom[head]):
                return {"fatal": "Use -1 or a valid zero-based index in the list."}
        cases = [(custom, None)]
    with tempfile.TemporaryDirectory(prefix="patterns-") as directory:
        folder = Path(directory)
        logs, inputs, results = (folder / name for name in ("logs", "inputs", "results"))
        driver, solution = source(problem, language, code)
        if language == "java":
            (folder / "Harness.java").write_text(driver, encoding="utf-8")
            (folder / "Solution.java").write_text(solution, encoding="utf-8")
            compile_cmd = [tool[0], "-encoding", "UTF-8", "-proc:none", "Harness.java", "Solution.java"]
            run_cmd = [tool[1], "-Xmx256m", "-cp", ".", "Harness", "results"]
        else:
            executable = "solution" + EXE
            (folder / "harness.cpp").write_text(driver, encoding="utf-8")
            compile_cmd = [*tool, "-std=c++20", "-O2", "harness.cpp", "-o", executable]
            run_cmd = [str(folder / executable), "results"]
        try:
            if timed_run(compile_cmd, folder, COMPILE_LIMIT, subprocess.DEVNULL, logs):
                return {"fatal": tail(logs) or "Compilation failed."}
        except subprocess.TimeoutExpired:
            return {"fatal": "Compilation timed out."}
        with inputs.open("w", encoding="ascii", newline="\n") as output:
            output.write(f"{len(cases)}\n")
            for args, _ in cases:
                for kind, value in zip(problem["native"][0], args, strict=True):
                    write_value(output, kind, value)
        status = 0
        timed_out = False
        with inputs.open("rb") as data:
            try:
                status = timed_run(run_cmd, folder, 20 if submit else 10, data, logs)
            except subprocess.TimeoutExpired:
                timed_out = True
        rows = []
        if results.is_file():
            with results.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        break
                    if len(rows) == len(cases):
                        break
        if timed_out:
            return {"rows": rows, "tle": True}
        if len(rows) < len(cases):
            rows.append({"err": tail(logs) or f"Solution exited before returning a result (status {status}).",
                         "ms": 0, "logs": "", "o": None})
        return {"rows": rows}


def numeric_values(value):
    if isinstance(value, list):
        for item in value:
            yield from numeric_values(item)
    else:
        yield value


def native_type(kind, values, floating=False):
    if not kind.startswith("number"):
        return kind
    numbers = [number for value in values for number in numeric_values(value)]
    if floating or any(isinstance(number, float) for number in numbers):
        return kind.replace("number", "real")
    if any(number is not None and not -(2**31) <= number < 2**31 for number in numbers):
        return kind.replace("number", "wide")
    return kind


def problem_index():
    entries = {}
    for directory in SITE.glob("*practice"):
        for path in directory.glob("*.json"):
            for key, problem in json.loads(path.read_bytes()).items():
                entries[str(key)] = problem
    for problem in entries.values():
        tests = problem["tests"]
        types = [native_type(kind, (args[i] for args, _ in tests))
                 for i, (_, kind) in enumerate(problem["params"])]
        result = native_type(problem["ret"], (value for _, value in tests), problem["cmp"] == "float")
        problem["native"] = [types, result]
    return entries


PROGRESS_FILE = Path.home() / ".patterns-site" / "progress.json"
PROGRESS_LOCK = threading.Lock()
PROGRESS_LIMIT = 16 * 1024 * 1024


def validate_entries(entries, patch=False):
    if not isinstance(entries, dict):
        raise ValueError("Invalid progress")
    for key, value in entries.items():
        if not re.fullmatch(r"dp(Done|Py|Js|Java|Cpp|Custom):[1-9][0-9]*", key):
            raise ValueError("Invalid key")
        if patch and value is None:
            continue
        if key.startswith("dpDone:"):
            if value is not True:
                raise ValueError("Invalid completion")
        elif not isinstance(value, str):
            raise ValueError("Invalid draft")
        elif key.startswith("dpCustom:"):
            fields = json.loads(value)
            if not isinstance(fields, list) or not all(isinstance(v, str) for v in fields):
                raise ValueError("Invalid input")


def read_progress():
    try:
        data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": 1, "entries": {}}
    if not isinstance(data, dict) or data.get("version") != 1 or "entries" not in data:
        raise ValueError("Unsupported progress file")
    validate_entries(data["entries"])
    return data


def update_progress(changes):
    validate_entries(changes, patch=True)
    with PROGRESS_LOCK:
        data = read_progress()
        for key, value in changes.items():
            if value is None:
                data["entries"].pop(key, None)
            else:
                data["entries"][key] = value
        body = json.dumps(data, ensure_ascii=False, indent=2).encode()
        if len(body) > PROGRESS_LIMIT:
            raise ValueError("Progress file too large")
        PROGRESS_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=PROGRESS_FILE.parent, delete=False) as tmp:
            try:
                tmp.write(body)
                tmp.close()
                os.replace(tmp.name, PROGRESS_FILE)
            finally:
                Path(tmp.name).unlink(missing_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def allowed_host(self):
        return self.headers.get("Host") == self.server.address

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        if getattr(sys, "frozen", False):
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                             "style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; "
                             "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def send_head(self):
        if not self.allowed_host():
            self.send_error(403)
            return None
        path = urlsplit(self.path).path
        if path == "/runner-config.js":
            config = {key: bool(value) for key, value in self.server.tools.items()}
            config["types"] = {key: value["native"] for key, value in self.server.problems.items()
                               if any(kind.startswith(("real", "wide"))
                                      for kind in [*value["native"][0], value["native"][1]])}
            config["offlinePython"] = (SITE / "vendor/pyodide/pyodide.js").is_file()
            self.send_data(("window.practiceRunner = " + json.dumps(config) + ";").encode(),
                           "text/javascript")
            return None
        target = Path(self.translate_path(path)).resolve()
        if not target.is_relative_to(SITE) or any(
            part.startswith(".") for part in target.relative_to(SITE).parts
        ):
            self.send_error(404)
            return None
        if self.headers.get("Sec-Fetch-Dest") == "document":
            if target.is_dir():
                target /= "index.html"
            if target.suffix == ".html" and target.is_file():
                tag = f'<meta name="local-judge-token" content="{self.server.token}">'
                html = target.read_text(encoding="utf-8").replace("</head>", tag + "\n</head>", 1)
                try:
                    snapshot = json.dumps(read_progress()).replace("<", "\\u003c")
                except (OSError, ValueError, RecursionError):
                    snapshot = "null"
                html = html.replace('<script src="progress.js">',
                                    f'<script type="application/json" id="offline-progress">{snapshot}</script>'
                                    '<script src="progress.js">', 1)
                self.send_data(html.encode(), "text/html; charset=utf-8")
                return None
        return super().send_head()

    def send_data(self, data, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_POST(self):
        if self.path not in ("/judge", "/progress"):
            self.send_error(404)
            return
        if (not self.allowed_host() or self.headers.get("Origin") != self.server.origin
                or self.headers.get_content_type() != "application/json"
                or not hmac.compare_digest(self.headers.get("X-Local-Judge", ""), self.server.token)):
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if self.path == "/progress":
                if not 0 < length <= PROGRESS_LIMIT:
                    raise ValueError("Invalid request size")
                try:
                    update_progress(json.loads(self.rfile.read(length)))
                except OSError:
                    self.send_error(500)
                    return
                self.send_data(b'{}')
                return
            if not 0 < length <= 256_000:
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(length))
            lang = request["language"]
            tool = self.server.tools[lang]
            if not tool or not isinstance(request["code"], str):
                raise ValueError("Language unavailable")
            problem = self.server.problems[str(request["problem"])]
            submit = request["submit"] is True
        except (ValueError, TypeError, KeyError, RecursionError):
            self.send_error(400)
            return
        if not JUDGE_LOCK.acquire(blocking=False):
            self.send_data(b'{"fatal":"Another submission is running. Try again when it finishes."}')
            return
        try:
            result = judge(problem, lang, request["code"], submit, tool, request.get("custom"))
        except (OSError, ValueError, OverflowError) as error:
            result = {"fatal": str(error)}
        finally:
            JUDGE_LOCK.release()
        self.send_data(json.dumps(result, allow_nan=False).encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.address = f"127.0.0.1:{server.server_port}"
        server.origin = "http://" + server.address
        server.token = secrets.token_hex(32)
        server.tools = commands()
        server.problems = problem_index()
        print(f"Open {server.origin}. Press Ctrl+C here to stop.", flush=True)
        if not args.no_browser:
            webbrowser.open(server.origin)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
