import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from practice.content import CATEGORY_EXPLANATIONS, LIBRARIES
from practice.database import connect, initialize


class QuestionBankTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "practice.db"
        self.count = initialize(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_bank_has_at_least_two_thousand_questions(self):
        self.assertGreaterEqual(self.count, 2000)

    def test_every_library_has_complete_curriculum(self):
        with connect(self.path) as db:
            counts = db.execute(
                "SELECT l.name, COUNT(q.id) count FROM libraries l LEFT JOIN questions q ON q.library_id=l.id GROUP BY l.id"
            ).fetchall()
        self.assertEqual(len(counts), len(LIBRARIES))
        self.assertTrue(all(row["count"] == 52 for row in counts))

    def test_question_answers_and_explanations_are_present(self):
        with connect(self.path) as db:
            missing = db.execute(
                "SELECT COUNT(*) FROM questions WHERE trim(prompt)='' OR trim(answer)='' OR trim(explanation)=''"
            ).fetchone()[0]
        self.assertEqual(missing, 0)

    def test_multiple_choice_questions_have_correct_answer_in_options(self):
        with connect(self.path) as db:
            rows = db.execute(
                "SELECT answer, options_json FROM questions WHERE kind='multiple_choice'"
            ).fetchall()
        self.assertTrue(rows)
        for row in rows:
            options = json.loads(row["options_json"])
            self.assertIn(row["answer"], options)
            self.assertGreaterEqual(len(options), 3)

    def test_all_categories_and_difficulties_are_represented(self):
        with connect(self.path) as db:
            categories = {row[0] for row in db.execute("SELECT DISTINCT category FROM questions")}
            levels = {row[0] for row in db.execute("SELECT DISTINCT difficulty FROM questions")}
        self.assertEqual(categories, set(CATEGORY_EXPLANATIONS))
        self.assertEqual(levels, {"beginner", "intermediate", "advanced"})

    def test_reinitialization_is_idempotent(self):
        self.assertEqual(initialize(self.path), self.count)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM questions").fetchone()[0], self.count)

    def test_each_question_has_offline_coaching(self):
        with connect(self.path) as db:
            complete = db.execute(
                """SELECT COUNT(*) FROM question_coaching
                   WHERE trim(scenario) != '' AND trim(sample_input) != ''
                     AND trim(hint) != '' AND trim(sample_output) != ''"""
            ).fetchone()[0]
        self.assertEqual(complete, self.count)

    def test_upgrade_preserves_attempts_and_adds_the_seaborn_comparison(self):
        with connect(self.path) as db:
            question_id = db.execute(
                "SELECT id FROM questions WHERE source_key='Seaborn:alternative-1-written'"
            ).fetchone()[0]
            db.execute("DROP TABLE question_coaching")
            db.execute("UPDATE meta SET value='1' WHERE key='schema_version'")
            db.execute("UPDATE questions SET answer='Old generic answer' WHERE id=?", (question_id,))
            db.execute(
                """INSERT INTO attempts(question_id, session_key, submitted_answer, correct)
                   VALUES (?, 'saved-session', 'saved answer', 1)""", (question_id,)
            )
        self.assertEqual(initialize(self.path), self.count)
        with connect(self.path) as db:
            attempt = db.execute("SELECT question_id, session_key, submitted_answer FROM attempts").fetchone()
            self.assertEqual(tuple(attempt), (question_id, "saved-session", "saved answer"))
            example = db.execute(
                """SELECT q.answer, c.sample_input, c.sample_output FROM questions q
                   JOIN question_coaching c ON c.question_id=q.id WHERE q.id=?""", (question_id,)
            ).fetchone()
        self.assertIn("Altair for the interactive dashboard", example["answer"])
        self.assertIn("75", example["sample_input"])
        self.assertIn("group=B", example["sample_output"])


if __name__ == "__main__":
    unittest.main()
