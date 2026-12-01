"""SQLite storage and deterministic curriculum seeding."""

from __future__ import annotations

import json
import random
import sqlite3
from pathlib import Path

from .coaching import coaching_for
from .content import CATEGORY_EXPLANATIONS, LIBRARIES, Library


SCHEMA_VERSION = 2


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    return db


def create_schema(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS categories (
            name TEXT PRIMARY KEY,
            explanation TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS libraries (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL REFERENCES categories(name),
            package TEXT NOT NULL,
            import_name TEXT NOT NULL,
            level TEXT NOT NULL,
            summary TEXT NOT NULL,
            uses_json TEXT NOT NULL,
            apis_json TEXT NOT NULL,
            pitfalls_json TEXT NOT NULL,
            alternatives_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            library_id INTEGER NOT NULL REFERENCES libraries(id),
            category TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK(difficulty IN ('beginner','intermediate','advanced')),
            kind TEXT NOT NULL CHECK(kind IN ('multiple_choice','self_check')),
            prompt TEXT NOT NULL,
            answer TEXT NOT NULL,
            explanation TEXT NOT NULL,
            options_json TEXT NOT NULL DEFAULT '[]',
            source_key TEXT UNIQUE NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_questions_filter
            ON questions(category, library_id, difficulty);
        CREATE TABLE IF NOT EXISTS question_coaching (
            question_id INTEGER PRIMARY KEY REFERENCES questions(id),
            scenario TEXT NOT NULL,
            sample_input TEXT NOT NULL,
            hint TEXT NOT NULL,
            sample_output TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY,
            question_id INTEGER NOT NULL REFERENCES questions(id),
            session_key TEXT NOT NULL,
            submitted_answer TEXT NOT NULL,
            correct INTEGER NOT NULL CHECK(correct IN (0,1)),
            attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    db.commit()


def _options(correct: str, distractors: list[str], key: str) -> str:
    choices = [correct] + [item for item in distractors if item != correct][:3]
    random.Random(key).shuffle(choices)
    return json.dumps(choices)


def _other_values(lib: Library, field: str, count: int = 3) -> list[str]:
    values = []
    for candidate in LIBRARIES:
        if candidate.name == lib.name:
            continue
        value = getattr(candidate, field)
        if value not in values:
            values.append(value)
        if len(values) == count:
            break
    return values


def build_questions(lib: Library, library_id: int) -> list[tuple]:
    """Create 52 reviewed-template questions per library."""
    rows: list[tuple] = []

    def add(key, topic, difficulty, kind, prompt, answer, explanation, distractors=()):
        full_key = f"{lib.name}:{key}"
        rows.append((library_id, lib.category, topic, difficulty, kind, prompt, answer,
                     explanation, _options(answer, list(distractors), full_key) if kind == "multiple_choice" else "[]", full_key))

    other_summaries = _other_values(lib, "summary")
    other_imports = _other_values(lib, "import_name")
    other_packages = _other_values(lib, "package")
    other_names = [x.name for x in LIBRARIES if x.name != lib.name][:3]

    add("overview-mc", "Overview", "beginner", "multiple_choice",
        f"Which description best matches {lib.name}?", lib.summary,
        f"{lib.name} is used in {lib.category.lower()}. {lib.summary}", other_summaries)
    add("overview-written", "Overview", "beginner", "self_check",
        f"In your own words, what is {lib.name} and why is it useful?", lib.summary,
        f"A strong answer mentions its role in {lib.category.lower()} and at least one practical use: {lib.uses[0]}.")
    add("category", "Overview", "beginner", "multiple_choice",
        f"Which curriculum area contains {lib.name}?", lib.category,
        CATEGORY_EXPLANATIONS[lib.category], [x for x in CATEGORY_EXPLANATIONS if x != lib.category][:3])
    add("package", "Setup", "beginner", "multiple_choice",
        f"What package name or availability note is associated with {lib.name}?", lib.package,
        f"The expected package/availability entry is '{lib.package}'. Installation is not required for this offline practice app.", other_packages)
    add("import", "Setup", "beginner", "multiple_choice",
        f"Which conventional import entry is associated with {lib.name}?", lib.import_name,
        f"A conventional starting import is: {lib.import_name}. Exact imports can vary by the API being used.", other_imports)
    add("level", "Overview", "beginner", "multiple_choice",
        f"What is the suggested starting level for {lib.name} in this curriculum?", lib.level,
        f"This curriculum labels {lib.name} as {lib.level}; that is guidance, not a restriction.", [x for x in ("beginner", "intermediate", "advanced") if x != lib.level])
    add("choose", "Selection", "intermediate", "multiple_choice",
        f"Which library is the best match when the primary need is to {lib.uses[0]}?", lib.name,
        f"{lib.name} is a strong match because a core use is to {lib.uses[0]}.", other_names)
    add("plan", "Workflow", "intermediate", "self_check",
        f"Outline a small offline project that uses {lib.name} to {lib.uses[0]}.",
        f"Define local input data, use {lib.name} to {lib.uses[0]}, validate the result, and save the output locally.",
        "A good plan names the input, the relevant API, a validation step, and a reproducible local output.")

    for index, use in enumerate(lib.uses):
        add(f"use-{index}-mc", "Use cases", "beginner", "multiple_choice",
            f"Which task is a common use of {lib.name}?", use,
            f"A documented curriculum use of {lib.name} is to {use}.",
            [candidate.uses[index % len(candidate.uses)] for candidate in LIBRARIES if candidate.name != lib.name][:3])
        add(f"use-{index}-written", "Use cases", "intermediate", "self_check",
            f"Explain how {lib.name} can help you {use}.",
            f"Use {lib.name}'s relevant data structures and APIs to {use}, then validate the output against the task's requirements.",
            f"The key idea is that {use} is a core use case, but the result still needs validation and appropriate input data.")

    api_names = [name for name, _ in lib.apis]
    for index, (api, description) in enumerate(lib.apis):
        distractor_apis = [name for name in api_names if name != api][:3]
        add(f"api-{index}-identify", api, "beginner", "multiple_choice",
            f"In {lib.name}, which API {description}?", api,
            f"{api} {description}.", distractor_apis)
        add(f"api-{index}-meaning", api, "beginner", "multiple_choice",
            f"What is the main role of {lib.name}'s {api}?", description,
            f"Use {api} when the task needs to {description}.", [desc for name, desc in lib.apis if name != api][:3])
        add(f"api-{index}-written", api, "intermediate", "self_check",
            f"Describe when you would use {api} in a {lib.name} workflow.",
            f"Use {api} when you need to {description}.",
            f"A complete answer connects the API to its purpose: it {description}.")
        add(f"api-{index}-sequence", api, "intermediate", "self_check",
            f"Give one step that should come before and one validation that should come after using {api}.",
            f"First prepare compatible inputs; use {api} to {description}; then inspect type, shape, metrics, or output semantics as appropriate.",
            "Reliable workflows validate inputs before an operation and check both technical and domain correctness afterward.")

    for index, pitfall in enumerate(lib.pitfalls):
        add(f"pitfall-{index}-mc", "Pitfalls", "intermediate", "multiple_choice",
            f"Which is a real pitfall when working with {lib.name}?", pitfall,
            f"Avoid {pitfall}; it can make results incorrect, unsafe, slow, or misleading.",
            [candidate.pitfalls[index % len(candidate.pitfalls)] for candidate in LIBRARIES if candidate.name != lib.name][:3])
        add(f"pitfall-{index}-written", "Pitfalls", "advanced", "self_check",
            f"Why is '{pitfall}' risky in {lib.name}, and how would you guard against it?",
            f"It can make the workflow incorrect or misleading. Prevent it with explicit checks, suitable APIs, reproducible tests, and review of assumptions.",
            f"The specific warning is {pitfall}. A strong answer describes its likely failure mode and a concrete validation or safer practice.")

    for index, alternative in enumerate(lib.alternatives):
        add(f"alternative-{index}-mc", "Selection", "intermediate", "multiple_choice",
            f"Which tool is a plausible alternative or complement to {lib.name}?", alternative,
            f"{alternative} is a plausible alternative or complement. Choose based on data size, ecosystem, deployment needs, and team skill.",
            [candidate.name for candidate in LIBRARIES if candidate.name not in (lib.name, alternative)][:3])
        add(f"alternative-{index}-written", "Selection", "advanced", "self_check",
            f"Compare {lib.name} with {alternative}. What criteria should drive the choice?",
            f"Compare scope, API style, performance, data scale, interoperability, deployment target, maintenance, and team familiarity.",
            f"There is no universal winner. Start from the project constraints and verify the choice with a representative prototype.")

    assert len(rows) == 52, (lib.name, len(rows))
    return rows


def populate_coaching(db: sqlite3.Connection) -> None:
    rows = db.execute("SELECT id, source_key, topic, answer, explanation FROM questions").fetchall()
    for row in rows:
        scenario, sample_input, hint, sample_output, answer, explanation = coaching_for(
            row["source_key"], row["topic"], row["answer"], row["explanation"]
        )
        db.execute(
            """INSERT OR REPLACE INTO question_coaching
               (question_id, scenario, sample_input, hint, sample_output) VALUES (?, ?, ?, ?, ?)""",
            (row["id"], scenario, sample_input, hint, sample_output),
        )
        if (answer, explanation) != (row["answer"], row["explanation"]):
            db.execute("UPDATE questions SET answer=?, explanation=? WHERE id=?",
                       (answer, explanation, row["id"]))


def seed(db: sqlite3.Connection, rebuild: bool = False) -> int:
    create_schema(db)
    db.execute("BEGIN IMMEDIATE")
    version = db.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
    existing = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    if not rebuild and existing:
        if not version or int(version[0]) < SCHEMA_VERSION:
            populate_coaching(db)
            db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)",
                       (str(SCHEMA_VERSION),))
        return existing

    db.execute("DELETE FROM question_coaching")
    db.execute("DELETE FROM attempts")
    db.execute("DELETE FROM questions")
    db.execute("DELETE FROM libraries")
    db.execute("DELETE FROM categories")
    for name, explanation in CATEGORY_EXPLANATIONS.items():
        db.execute("INSERT INTO categories(name, explanation) VALUES (?, ?)", (name, explanation))
    all_questions = []
    for lib in LIBRARIES:
        cursor = db.execute(
            """INSERT INTO libraries
               (name, category, package, import_name, level, summary, uses_json, apis_json, pitfalls_json, alternatives_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (lib.name, lib.category, lib.package, lib.import_name, lib.level, lib.summary,
             json.dumps(lib.uses), json.dumps(lib.apis), json.dumps(lib.pitfalls), json.dumps(lib.alternatives)),
        )
        all_questions.extend(build_questions(lib, cursor.lastrowid))
    db.executemany(
        """INSERT INTO questions
           (library_id, category, topic, difficulty, kind, prompt, answer, explanation, options_json, source_key)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", all_questions)
    populate_coaching(db)
    db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
    db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('question_count', ?)", (str(len(all_questions)),))
    db.commit()
    return len(all_questions)


def initialize(path: Path, rebuild: bool = False) -> int:
    with connect(path) as db:
        return seed(db, rebuild)
