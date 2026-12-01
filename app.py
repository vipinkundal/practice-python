#!/usr/bin/env python3
"""Dependency-free local web server for the Offline Practice Lab."""

from __future__ import annotations

import argparse
import json
import mimetypes
import secrets
import sqlite3
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from practice.database import connect, initialize


ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DEFAULT_DB = ROOT / "data" / "practice.db"


class PracticeHandler(BaseHTTPRequestHandler):
    server_version = "OfflinePracticeLab/1.0"

    @property
    def db_path(self) -> Path:
        return self.server.db_path  # type: ignore[attr-defined]

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            return json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return None

    def do_GET(self):
        parsed = urlparse(self.path)
        try:
            if parsed.path.startswith("/api/"):
                self.handle_api_get(parsed.path, parse_qs(parsed.query))
            else:
                self.serve_static(parsed.path)
        except Exception as exc:
            self.send_json({"error": str(exc)}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        data = self.read_json()
        if data is None:
            self.send_json({"error": "Invalid JSON body"}, 400)
            return
        try:
            if parsed.path == "/api/session":
                self.create_session(data)
            elif parsed.path == "/api/answer":
                self.submit_answer(data)
            elif parsed.path == "/api/reset":
                with connect(self.db_path) as db:
                    db.execute("DELETE FROM attempts")
                    db.commit()
                self.send_json({"ok": True})
            else:
                self.send_json({"error": "Not found"}, 404)
        except (KeyError, ValueError, sqlite3.Error) as exc:
            self.send_json({"error": str(exc)}, 400)

    def serve_static(self, path):
        relative = "index.html" if path in ("", "/") else path.lstrip("/")
        target = (STATIC / relative).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            self.send_error(404)
            return
        body = target.read_bytes()
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") else content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_api_get(self, path, query):
        if path == "/api/catalog":
            with connect(self.db_path) as db:
                categories = [dict(r) for r in db.execute(
                    """SELECT c.name, c.explanation, COUNT(q.id) question_count
                       FROM categories c LEFT JOIN questions q ON q.category=c.name
                       GROUP BY c.name ORDER BY c.name""")]
                libraries = [dict(r) for r in db.execute(
                    """SELECT l.id, l.name, l.category, l.level, COUNT(q.id) question_count
                       FROM libraries l LEFT JOIN questions q ON q.library_id=l.id
                       GROUP BY l.id ORDER BY l.name""")]
                total = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            self.send_json({"categories": categories, "libraries": libraries, "total": total})
        elif path == "/api/library":
            library_id = int(query.get("id", ["0"])[0])
            with connect(self.db_path) as db:
                row = db.execute("SELECT * FROM libraries WHERE id=?", (library_id,)).fetchone()
            if not row:
                self.send_json({"error": "Library not found"}, 404)
                return
            item = dict(row)
            for key in ("uses_json", "apis_json", "pitfalls_json", "alternatives_json"):
                item[key.removesuffix("_json")] = json.loads(item.pop(key))
            self.send_json(item)
        elif path == "/api/search":
            term = query.get("q", [""])[0].strip()[:100]
            pattern = f"%{term}%"
            with connect(self.db_path) as db:
                rows = db.execute(
                    """SELECT id, name, category, level, summary FROM libraries
                       WHERE ?='' OR name LIKE ? OR category LIKE ? OR summary LIKE ? OR apis_json LIKE ?
                       ORDER BY name LIMIT 50""", (term, pattern, pattern, pattern, pattern)).fetchall()
            self.send_json([dict(r) for r in rows])
        elif path == "/api/stats":
            self.send_stats()
        elif path == "/api/export":
            with connect(self.db_path) as db:
                attempts = [dict(r) for r in db.execute(
                    """SELECT a.*, q.prompt, l.name library FROM attempts a
                       JOIN questions q ON q.id=a.question_id JOIN libraries l ON l.id=q.library_id
                       ORDER BY a.id""")]
            self.send_json({"format": "offline-practice-progress-v1", "attempts": attempts})
        else:
            self.send_json({"error": "Not found"}, 404)

    def create_session(self, data):
        count = max(5, min(int(data.get("count", 10)), 100))
        clauses, params = [], []
        for field in ("category", "difficulty", "kind"):
            value = str(data.get(field, "")).strip()
            if value:
                clauses.append(f"q.{field}=?")
                params.append(value)
        if data.get("library_id"):
            clauses.append("q.library_id=?")
            params.append(int(data["library_id"]))
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        sql = f"""SELECT q.id, q.category, q.topic, q.difficulty, q.kind, q.prompt,
                         q.options_json, l.name library, c.scenario, c.sample_input, c.hint
                  FROM questions q JOIN libraries l ON l.id=q.library_id
                  JOIN question_coaching c ON c.question_id=q.id
                  {where} ORDER BY RANDOM() LIMIT ?"""
        params.append(count)
        with connect(self.db_path) as db:
            rows = [dict(r) for r in db.execute(sql, params)]
        for row in rows:
            row["options"] = json.loads(row.pop("options_json"))
        self.send_json({"session_key": secrets.token_urlsafe(12), "questions": rows})

    def submit_answer(self, data):
        question_id = int(data["question_id"])
        submitted = str(data.get("answer", "")).strip()
        session_key = str(data.get("session_key", "local"))[:100]
        self_report = data.get("self_report")
        with connect(self.db_path) as db:
            row = db.execute(
                """SELECT q.kind, q.answer, q.explanation, c.sample_output
                   FROM questions q JOIN question_coaching c ON c.question_id=q.id WHERE q.id=?""",
                (question_id,),
            ).fetchone()
            if not row:
                raise ValueError("Question not found")
            solution = {key: row[key] for key in ("answer", "explanation", "sample_output")}
            if data.get("reveal_only"):
                self.send_json(solution)
                return
            if row["kind"] == "self_check":
                correct = bool(self_report)
            else:
                correct = submitted.casefold() == row["answer"].strip().casefold()
            db.execute("""INSERT INTO attempts(question_id, session_key, submitted_answer, correct)
                          VALUES (?, ?, ?, ?)""", (question_id, session_key, submitted, int(correct)))
            db.commit()
        self.send_json({"correct": correct, **solution})

    def send_stats(self):
        with connect(self.db_path) as db:
            overall = dict(db.execute(
                """SELECT COUNT(*) attempts, COALESCE(SUM(correct),0) correct,
                          COUNT(DISTINCT question_id) unique_questions
                   FROM attempts""").fetchone())
            by_library = [dict(r) for r in db.execute(
                """SELECT l.name library, COUNT(*) attempts, SUM(a.correct) correct
                   FROM attempts a JOIN questions q ON q.id=a.question_id
                   JOIN libraries l ON l.id=q.library_id
                   GROUP BY l.id ORDER BY attempts DESC, l.name LIMIT 12""")]
            recent = [dict(r) for r in db.execute(
                """SELECT a.correct, a.attempted_at, q.prompt, l.name library
                   FROM attempts a JOIN questions q ON q.id=a.question_id
                   JOIN libraries l ON l.id=q.library_id ORDER BY a.id DESC LIMIT 8""")]
        overall["accuracy"] = round(100 * overall["correct"] / overall["attempts"], 1) if overall["attempts"] else 0
        self.send_json({"overall": overall, "by_library": by_library, "recent": recent})


def main():
    parser = argparse.ArgumentParser(description="Run the offline ML practice lab")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--database", type=Path, default=DEFAULT_DB)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    count = initialize(args.database)
    server = ThreadingHTTPServer((args.host, args.port), PracticeHandler)
    server.db_path = args.database
    url = f"http://{args.host}:{args.port}"
    print(f"Offline Practice Lab: {url} ({count:,} questions)")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
