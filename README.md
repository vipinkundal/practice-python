# Practice Lab

Practice Lab is an offline study app with **2,392 questions**, **46 library
guides**, and **13 curriculum areas**. Topics include Python foundations, data
science, machine learning, visualization, design, deep learning, NLP,
computer vision, and deployment.

## Quick start

Use Python 3.9 or newer. The app runs on the Python standard library and only
needs a browser. After cloning or downloading the repository, run these
commands from the project folder:

```bash
python3 app.py
```

The browser normally opens automatically. You can also open
[Practice Lab](http://127.0.0.1:8765) directly. The first run creates and seeds
`data/practice.db`. Press **Ctrl+C** in the terminal to stop the server.

If port 8765 is in use, run `python3 app.py --port 9000` and open
[port 9000](http://127.0.0.1:9000). Use `python3 app.py --no-browser` to open
the page yourself.

## Study workflow

1. **Learn** opens the searchable library index. Pick a library to read its
   explanation, common uses, APIs, and pitfalls. Use its **Practice** button to
   preselect that library for a quiz.
2. **Practice** lets you choose a category, library, difficulty, question style,
   and question count. Choose multiple choice, written self-check, or a mix.
   Each question includes a sample case, input data, and an optional hint.
   Check your answer or reveal the worked solution and sample output.
3. **Progress** shows accuracy, recent answers, and per-library performance.
   Use **Export progress** to download your attempts as JSON.

## Local data

SQLite serves the questions, answers, sample inputs, hints, and outputs
without an internet connection. The database also stores your practice
attempts and is excluded from Git. The seeded bank is defined in
[`practice/content.py`](practice/content.py),
[`practice/coaching.py`](practice/coaching.py), and
[`practice/database.py`](practice/database.py).

To create a separate study database, run
`python3 app.py --database data/sandbox.db`. Keep that file local if it contains
personal practice history. **`python3 seed.py --rebuild` clears the practice
history in the selected database.** Export your progress before rebuilding if
you want a record of your attempts.

## Tests

```bash
python3 -m unittest discover -s tests
```
