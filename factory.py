#!/usr/bin/env python3
"""Project setup and verification. Run from the project root."""
import argparse
from datetime import datetime, timezone
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import subprocess
import sys

CONFIG = Path(".factory/project.json")
REQ = Path("reqt.txt")
HISTORY = Path("reqt-history.md")
MAP = Path(".factory/tests.json")
RULES = [
    ("mobile", "React Native + Expo + TypeScript, Maestro", "Android and iOS can share a client", "mobile|android|ios|iphone|smartphone|push notifications?"),
    ("desktop", "Tauri + TypeScript + Rust, WebdriverIO", "packaged desktop apps can access native files", "desktop|native windows|macos|system tray"),
    ("cli", "Python + argparse, unittest subprocess tests", "terminal workflows need little infrastructure", "cli|command.line|terminal|shell|scripts?|command line tool"),
    ("data", "Python + pandas + Streamlit, pytest + Playwright", "Python handles data processing and interactive reports", "analytics|data science|pandas|machine learning|csv|datasets?|data analysis"),
    ("api", "Python + FastAPI + PostgreSQL, pytest + HTTPX", "typed HTTP endpoints fit service integrations", "api[s]?|rest|webhooks?|microservice[s]?|backend"),
    ("static", "Astro + TypeScript, Playwright", "content pages can ship as static HTML", "portfolio|landing page|blog|documentation site|static|marketing site"),
    ("business", "Django + PostgreSQL, pytest + Playwright", "accounts, forms and relational records benefit from built-in admin and authentication", "admin|inventory|accounts?|login|authentication|bookings?|orders?|invoices?|crm"),
    ("live", "Node.js + Socket.IO + React, Playwright", "live updates benefit from bidirectional connections", "real.time|live chat|chat|collaborative|websockets?"),
    ("web", "Next.js + TypeScript + PostgreSQL, Playwright", "a browser UI and server routes can share one project", "web|browser|dashboard|website|saas|online"),
]

ALTERNATIVES = {
    "mobile": [("Flutter + Dart, integration_test", "shared custom UI across platforms"),
               ("Kotlin + Compose, Espresso", "for an Android-only target")],
    "desktop": [("Electron + TypeScript, Playwright", "reuse browser expertise"),
                ("Python + PySide6, pytest-qt", "for Python-based desktop tools")],
    "cli": [("Go + Cobra, go test", "distribute a single executable"),
            ("Rust + clap, assert_cmd", "for resource-intensive local processing")],
    "data": [("Python + Polars + Dash, Playwright", "for larger local tables"),
             ("R + Shiny, shinytest2", "for teams working in R")],
    "api": [("Node.js + Fastify, Vitest + HTTP", "share TypeScript types with clients"),
            ("Go + net/http, go test", "deploy a compiled service")],
    "static": [("Hugo, Playwright", "for large Markdown collections"),
               ("HTML + CSS, Playwright", "for small sites without a build pipeline")],
    "business": [("Rails + PostgreSQL, system tests", "conventional CRUD workflows"),
                 ("Laravel + PostgreSQL, Dusk", "for PHP hosting")],
    "live": [("Phoenix LiveView, Playwright", "server-driven live screens"),
             ("Django Channels, Playwright", "combine live updates with Django admin")],
    "web": [("Django + HTMX, Playwright", "server-rendered forms"),
            ("Vite + React, Playwright", "for a client with an existing API")],
}

def recommend(brief):
    ranked = []
    for key, stack, reason, pattern in RULES:
        matches = sorted(set(re.findall(r"\b(?:" + pattern + r")\b", brief.lower())))
        if matches:
            ranked.append((len(matches), key, stack, f"{', '.join(matches)} — {reason}"))
    ranked.sort(key=lambda item: -item[0])
    if ranked:
        for stack, reason in ALTERNATIVES[ranked[0][1]]:
            if len(ranked) < 3:
                ranked.append((0, "", stack, reason))
    else:
        for key, stack, reason, _ in RULES:
            if key in ("web", "business", "cli"):
                ranked.append((0, key, stack, reason))
    return ranked

def choose(brief):
    options = recommend(brief)
    print("\nStack suggestions (local keyword matching, review constraints before choosing)")
    if not options[0][0]:
        print("No clear platform signal. These are general options.")
    for i, (score, _, stack, reason) in enumerate(options, 1):
        label = " (recommended)" if score and score == options[0][0] else ""
        print(f"{i}. {stack}{label}\n   {reason}")
    while True:
        answer = input("Which stack? Enter a number or type your own stack (q cancels): ").strip()
        if answer.lower() == "q":
            raise SystemExit("Cancelled")
        if answer.isascii() and answer.isdigit():
            if 1 <= int(answer) <= len(options):
                return options[int(answer)-1][2]
        elif answer:
            return answer

def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))

def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf8")

def parse(raw):
    result = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"(REQ-[0-9]{3,}):\s*(\S.*)", line.strip())
        if not match or match[1] in result or match[1] != f"REQ-{len(result)+1:03d}":
            raise ValueError("Use consecutive REQ-001: text lines. Keep retired IDs in place with [retired].")
        result[match[1]] = match[2]
    if not result:
        raise ValueError("No requirements supplied")
    return result

def record(config, current, reason):
    old = config.get("requirements", {})
    if old == current:
        return
    if not reason.strip() or not current.keys() >= old.keys():
        raise ValueError("Supply a reason and retain all IDs. Mark obsolete entries [retired].")
    entries = []
    for key, value in current.items():
        if key in old and old[key].startswith("[retired]") and old[key] != value:
            raise ValueError("Cannot reuse " + key)
        if old.get(key) != value:
            before = old.get(key, "(new)")
            entries.append(f"- {key} — {before} → {value}")
    config["revision"] = config.get("revision", 0)+1
    config["requirements"] = current
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with HISTORY.open("a", encoding="utf8") as f:
        f.write(f"\n## Revision {config['revision']} · {stamp}\n\n{reason.strip()}\n\n")
        f.write("\n".join(entries)+"\n")
    save(CONFIG, config)

def init(source, adopt):
    for path in (CONFIG, MAP, HISTORY):
        if path.exists():
            raise ValueError(f"Refusing to overwrite {path}")
    if REQ.exists() and (not adopt or source):
        raise ValueError("Use adopt without --from-file to import existing numbered reqt.txt")
    if REQ.exists():
        current = parse(REQ.read_text(encoding="utf8"))
    else:
        if source:
            lines = Path(source).read_text(encoding="utf8").splitlines()
        else:
            print("Describe your project, one requirement per line. Finish with a blank line.")
            lines = []
            while line := input("> ").strip():
                lines.append(line)
        lines = [line.strip() for line in lines if line.strip()]
        current = parse("\n".join(f"REQ-{i:03d}: {line}" for i, line in enumerate(lines, 1)))
    stack = choose("\n".join(v for v in current.values() if not v.startswith("[retired]")))
    CONFIG.parent.mkdir(exist_ok=True)
    if not REQ.exists():
        REQ.write_text("".join(f"{k}: {v}\n" for k,v in current.items()), encoding="utf8")
    save(MAP, [])
    record({"stack": stack}, current, "Initial requirements")
    print(f"Saved stack: {stack}\nReady for your coding agent. Follow AGENTS.md to implement and test the requirements.")

def changed():
    try:
        files = set()
        for args in (["diff","--name-only","-z","HEAD","--"], ["ls-files","-z","--others","--exclude-standard"]):
            output = subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)
            files.update(p.decode() for p in output.split(b"\0") if p)
        return files
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        return set()

def select(suites, files):
    # A shared dependency with no declared owner requires the full suite.
    if not files or files & {str(CONFIG), str(MAP), str(REQ), "factory.py"}:
        return suites
    selected = set()
    for name in files:
        owners = {i for i,s in enumerate(suites) if any(fnmatchcase(name,p) for p in s["paths"])}
        if not owners:
            return suites
        selected.update(owners)
    ids = {key for i in selected for key in suites[i]["requirements"]}
    return [s for i,s in enumerate(suites) if i in selected or ids.intersection(s["requirements"]) or not s["paths"]]

def verify(args):
    if not CONFIG.exists():
        raise ValueError("Run python3 factory.py init first")
    config = read_json(CONFIG)
    current = parse(REQ.read_text(encoding="utf8"))
    if args.action == "sync":
        record(config, current, args.reason)
        return 0
    if current != config["requirements"] or not HISTORY.is_file():
        raise ValueError('Check history and run factory.py sync "reason for changes"')
    active = {k for k,v in current.items() if not v.startswith("[retired]")}
    suites = read_json(MAP)
    if not isinstance(suites, list):
        raise ValueError("Expected a list of suites")
    covered = set()
    for suite in suites:
        for key in ("command","paths","requirements"):
            if not isinstance(suite[key],list) or not all(isinstance(x,str) and x.strip() for x in suite[key]):
                raise ValueError(f"Invalid {key} list")
        if not suite["command"] or not active.issuperset(suite["requirements"]):
            raise ValueError("Missing command or invalid requirement mapping")
        if suite["kind"] == "e2e":
            covered.update(suite["requirements"])
    print(config["stack"], f"\nE2E mappings: {len(covered)}/{len(active)}", flush=True)
    if active-covered:
        print("Missing:", *sorted(active-covered))
    failed = bool(active-covered or not suites)
    if not suites:
        print("No test suites configured in .factory/tests.json")
    if args.action == "test":
        chosen = suites if args.mode == "all" else select(suites, changed())
        for suite in chosen:
            print("Running", *suite["command"], flush=True)
            failed |= subprocess.run(suite["command"]).returncode != 0
    return int(failed)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action in ("init","adopt"):
        sub.add_parser(action).add_argument("--from-file")
    sub.add_parser("sync").add_argument("reason")
    sub.add_parser("test").add_argument("mode", choices=["affected","all"])
    for action in ("status","coverage","validate"):
        sub.add_parser(action)
    args = cli.parse_args()
    if args.action in ("init","adopt"):
        init(args.from_file, args.action=="adopt")
        return 0
    return verify(args)

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, EOFError, KeyboardInterrupt) as error:
        sys.exit(f"Factory stopped: {error or 'input cancelled'}")
