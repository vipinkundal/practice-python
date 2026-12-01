# Offline ML & Python Practice Lab

A fully offline practice application with a seeded SQLite question bank covering
Python, data science, machine learning, graphs/visualization, UI/design, deep
learning, NLP, computer vision, deployment, and MLOps libraries.

## Run

```bash
python3 app.py
```

Open <http://127.0.0.1:8765>. The database is created automatically in
`data/practice.db` on first run. No packages, account, or network connection are
required.

Useful options:

```bash
python3 app.py --no-browser
python3 app.py --port 9000
python3 seed.py --rebuild
python3 -m unittest discover -s tests
```

## What is included

- More than 2,000 deterministic questions with answers and explanations.
- Practice by category, library, difficulty, question count, and answer mode.
- Multiple-choice and typed self-check questions.
- Local sample inputs, optional hints, worked explanations, and reference results during practice.
- A searchable Learn view with a plain-language explanation of every library,
  important APIs, common uses, pitfalls, and alternatives.
- Progress, accuracy, and per-library statistics saved locally.
- Export of local progress as JSON.

The app seeds the SQLite question bank on first run from
`practice/content.py` and `practice/coaching.py`. The local database also stores
practice history. Running `seed.py --rebuild` replaces the bank and clears that history.
