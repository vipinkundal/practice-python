"""Offline worked examples and question-specific coaching for the seeded bank."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    scenario: str
    data: str
    output: str


# Small synthetic inputs make each reference result possible to inspect by hand.
CASES = {
    "Python standard library": Example(
        "Summarize the labels in a local list.", '["oak", "fern", "oak"]', "oak: 2\nfern: 1"),
    "NumPy": Example(
        "Add the same offset vector to both rows of a matrix.", "matrix = [[1, 2], [3, 4]]\noffset = [10, 20]",
        "[[11, 22], [13, 24]]\nShape: (2, 2)"),
    "Pandas": Example(
        "Summarize sales by store.", "store, sales\nA, 4\nB, 3\nA, 6", "store  total\nA      10\nB       3"),
    "SciPy": Example(
        "Find the minimum of a one-variable quadratic.", "f(x) = (x - 3)² + 2\nStarting point: x = 0",
        "Minimizer x ≈ 3\nMinimum f(x) ≈ 2"),
    "Polars": Example(
        "Aggregate an orders file in a lazy pipeline.", "region, amount\nEast, 8\nEast, 12\nWest, 7",
        "region  total\nEast    20\nWest     7"),
    "Dask": Example(
        "Combine partition totals without collecting all the raw rows.", "Partition 1: [2, 3]\nPartition 2: [4, 6]",
        "Partial sums: 5 and 10\nFinal sum: 15"),
    "Matplotlib": Example(
        "Plot the change in a local measurement over three days.", "day, count\n1, 4\n2, 7\n3, 5",
        "Line through (1, 4), (2, 7), (3, 5).\nPeak: day 2; labeled axes: Day and Count."),
    "Seaborn": Example(
        "Compare measurements from two groups using tidy data.", "group, value\nA, 10\nA, 14\nB, 18\nB, 22",
        "Two box plots on the same scale.\nMedian A: 12\nMedian B: 20"),
    "Plotly": Example(
        "Create an interactive chart for three temperatures.", "time, temperature °C\n09:00, 18\n12:00, 23\n15:00, 21",
        "Line chart with three points. Hover at noon: 12:00, 23 °C."),
    "Altair": Example(
        "Encode a measurement and its group in a declarative chart.",
        "hour, temperature, site\n9, 18, North\n12, 23, North\n9, 20, South",
        "Three points. Quantitative x = hour and y = temperature; nominal color = site."),
    "Bokeh": Example(
        "Share the same rows between two interactive displays.", "id, x, y\nA, 1, 4\nB, 2, 7\nC, 3, 5",
        "Selecting row B in one linked plot highlights the same row in the other."),
    "NetworkX": Example(
        "Find a route through an undirected network.", "Edges: A—B, B—C, A—D, D—E, E—C\nStart: A; destination: C",
        "Shortest route: A → B → C\nLength: 2 edges"),
    "Pillow": Example(
        "Prepare a square thumbnail without stretching the subject.", "Image: 600 × 400 px\nTarget: 200 × 200 px",
        "Center-crop to 400 × 400, then resize to 200 × 200. Aspect ratio stays 1:1 after cropping."),
    "Tkinter": Example(
        "Connect a form button to a local state change.", 'Entry: "Ada"\nAction: click Greet',
        'Label displays "Hello, Ada!" and the window remains usable.'),
    "Pygame": Example(
        "Move a game object at a constant speed across frame rates.", "Start x = 20 px\nSpeed = 60 px/s\nElapsed = 0.5 s",
        "New x = 50 px, regardless of how many frames were drawn."),
    "scikit-learn": Example(
        "Evaluate a binary classifier on held-out cases.", "Actual:    [0, 0, 1, 1]\nPredicted: [0, 1, 1, 1]",
        "TN = 1, FP = 1, FN = 0, TP = 2\nAccuracy = 0.75; positive recall = 1.00"),
    "XGBoost": Example(
        "Select a tree-boosting checkpoint using validation loss.", "Round:       1     2     3\nVal. loss: 0.61  0.49  0.52",
        "Best shown checkpoint: round 2 (validation loss 0.49)."),
    "LightGBM": Example(
        "Compare tree settings on the same validation split.", "num_leaves  train loss  validation loss\n15          0.39        0.46\n63          0.21        0.58",
        "Choose 15 leaves on this split. The larger tree fits training data better but validates worse."),
    "CatBoost": Example(
        "Distinguish categorical features from numeric measurements.", "city, age, outcome\nLeeds, 28, 0\nYork, 41, 1\nLeeds, 36, 1",
        "Feature schema: city → categorical; age → numerical. Outcome is the target, not an input feature."),
    "Statsmodels": Example(
        "Fit a straight line with an intercept.", "x, y\n0, 1\n1, 3\n2, 5",
        "Intercept = 1; slope = 2\nPredicted y at x = 3: 7"),
    "SymPy": Example(
        "Compute an exact symbolic derivative.", "Expression: x³ + 2x\nVariable: x",
        "Derivative: 3x² + 2\nAt x = 2: 14"),
    "PyTorch": Example(
        "Check a scalar gradient by hand before a training step.", "w = 2; x = 3; target = 1\nloss = (w × x − target)²",
        "Prediction: 6\nLoss: 25\nGradient dloss/dw: 30"),
    "TensorFlow": Example(
        "Inspect a batched stream of local input values.", "Values: [1, 2, 3, 4, 5]\nBatch size: 2; keep the final partial batch",
        "Batches: [1, 2], [3, 4], [5]"),
    "Keras": Example(
        "Check output dimensions for a small dense model.", "Batch size: 4\nFeatures per example: 3\nFinal Dense units: 2",
        "Input shape: (4, 3)\nOutput shape: (4, 2)"),
    "JAX": Example(
        "Differentiate a pure scalar function and evaluate it.", "f(x) = x² + 3x\nEvaluate the derivative at x = 2",
        "f′(x) = 2x + 3\nf′(2) = 7"),
    "OpenCV": Example(
        "Verify a pixel's color after conversion for display.", "One pixel as loaded in BGR: [0, 0, 255]",
        "After BGR → RGB: [255, 0, 0]\nVisible color: red"),
    "scikit-image": Example(
        "Count objects in a binary mask using 4-connectivity.", "1 1 0\n0 0 1\n0 0 1",
        "Two objects; background label 0.\n1 1 0\n0 0 2\n0 0 2"),
    "NLTK": Example(
        "Count lowercased tokens in a local text sample.", 'Input: "Fern oak fern"\nTokens: ["fern", "oak", "fern"]',
        "fern: 2\noak: 1"),
    "spaCy": Example(
        "Extract known place names using a rule-based pipeline.", 'Text: "Meet in New York."\nRule: exact phrase New York → GPE',
        'Entity: ("New York", "GPE"), character span [8, 16).'),
    "Transformers": Example(
        "Inspect what a tokenizer produces for a padded batch.", "Local model vocabulary\nTwo strings with different token counts\nPad to longest in batch",
        "Two equal-length input ID rows. The attention mask is 1 for real tokens and 0 for padding."),
    "Gensim": Example(
        "Represent one document as token counts.", 'Dictionary: fern → 0, oak → 1\nDocument tokens: ["oak", "fern", "oak"]',
        "Bag of words: [(0, 1), (1, 2)]"),
    "MLflow": Example(
        "Track the configuration and validation score of a run.", "Run input: max_depth = 4\nValidation F1 = 0.81\nFile: confusion_matrix.csv",
        "The run record contains parameter max_depth=4, metric val_f1=0.81 and artifact confusion_matrix.csv."),
    "Optuna": Example(
        "Pick the best completed trial for a maximization study.", "Trial 0: 0.72\nTrial 1: 0.81\nTrial 2: pruned",
        "Best completed trial: 1\nBest objective value: 0.81"),
    "Joblib": Example(
        "Reuse a cached result for identical inputs.", "Cached function: square(n)\nCalls: square(4), square(4), square(5)",
        "Returned values: 16, 16, 25\nThe second square(4) is a cache hit."),
    "DVC": Example(
        "Reproduce a local preprocessing and training workflow.", "Stages: raw.csv → features.csv → model.bin\nChange: raw.csv contents",
        "The preprocessing stage runs again. Training runs if its tracked features dependency changes."),
    "Streamlit": Example(
        "Keep a counter across reactive reruns.", "Initial count = 0\nUser clicks Increment twice",
        "Rendered values after each click: 1, then 2, using session state."),
    "Gradio": Example(
        "Expose a small text function through an interface.", 'Input textbox: "fern"\nFunction: convert text to uppercase',
        'Output textbox: "FERN"'),
    "Dash": Example(
        "Connect a dropdown to a local chart callback.", "Dropdown selection: West\nRows: East=8, West=7, West=4",
        "Updated chart contains the two West values, 7 and 4."),
    "FastAPI": Example(
        "Validate a typed prediction request.", 'Request body: {"age":"unknown"}\nSchema: age is an integer',
        "HTTP 422 with a field-level validation error for age."),
    "Flask": Example(
        "Expose a health check as a JSON route.", "Request: GET /health\nApplication status: ok",
        'HTTP 200\nBody: {"status":"ok"}'),
    "PySpark": Example(
        "Aggregate records across partitions.", "Partition 1: (A, 2), (B, 4)\nPartition 2: (A, 5)",
        "Grouped sums: A → 7, B → 4\nRow order is unspecified unless explicitly sorted."),
    "DuckDB": Example(
        "Query sales from a local CSV using SQL.", "region, amount\nEast, 8\nEast, 12\nWest, 7",
        "SELECT region, SUM(amount) … GROUP BY region\nEast → 20; West → 7"),
    "PyArrow": Example(
        "Represent local records as a typed columnar table.", 'name: ["Ada", "Linus", "Grace"]\nscore: [95, 87, 92]',
        "3 rows, 2 columns\nname: string\nscore: int64 (when inferred from these Python integers)"),
    "imbalanced-learn": Example(
        "Balance the training labels by undersampling the majority class.", "Training: 90 majority, 10 minority\nHoldout: 18 majority, 2 minority",
        "Balanced training sample: 10 majority, 10 minority\nHoldout remains 18 majority, 2 minority."),
    "SHAP": Example(
        "Reconstruct a prediction in the explainer's additive output units.", "Base value = 0.40\nFeature contributions: +0.20, −0.05",
        "Explained output = 0.40 + 0.20 − 0.05 = 0.55"),
    "PyMC": Example(
        "Reason about the posterior for a coin-flip model.", "Prior: Beta(1, 1)\nObservations: 8 heads, 2 tails",
        "Posterior: Beta(9, 3)\nPosterior mean: 9 / 12 = 0.75"),
}

API_CASES = {
    ("NumPy", "reshape"): Example("Rearrange six values into a matrix.", "Values: [1, 2, 3, 4, 5, 6]\nTarget shape: (2, 3)", "[[1, 2, 3], [4, 5, 6]]"),
    ("NumPy", "np.where"): Example("Keep positive values and replace the rest with zero.", "Values: [-2, 4, 0, 1]\nCondition: value > 0", "[0, 4, 0, 1]"),
    ("Pandas", "merge"): Example("Attach names to orders without dropping unmatched orders.", "Orders: (id=1, total=4), (id=3, total=7)\nNames: (id=1, Ada), (id=2, Linus)", "Left join on id → (1, 4, Ada), (3, 7, missing)."),
    ("Pandas", "fillna"): Example("Fill one missing reading with a specified default.", "Readings: [4, missing, 8]\nDefault: 0", "[4, 0, 8]"),
    ("Matplotlib", "Axes.scatter"): Example("Show paired observations as independent points.", "x = [1, 2, 4]\ny = [2, 5, 3]", "Three markers at (1,2), (2,5), (4,3), with no connecting lines."),
    ("Seaborn", "sns.heatmap"): Example("Display a tiny confusion matrix as colored cells.", "Rows = actual, columns = predicted\n[[8, 2], [1, 9]]", "A 2 × 2 heatmap. The strongest cell is bottom-right (9); the weakest is bottom-left (1)."),
    ("Seaborn", "sns.histplot"): Example("Count measurements in three bins.", "Values: [1, 2, 4, 5, 7]\nBin edges: [0, 3, 6, 9]", "Bin counts: [2, 2, 1]."),
    ("Seaborn", "sns.scatterplot"): Example("Compare the same coordinates for two groups.", "x, y, group\n1, 4, A\n2, 7, A\n3, 5, B", "Three points, with A and B distinguishable by the group encoding."),
    ("scikit-learn", "StandardScaler"): Example("Scale one feature with training-only statistics.", "Training: [2, 4, 6]\nHeld out: [8]", "Training mean = 4, standard deviation ≈ 1.633.\nTransformed held-out value ≈ 2.449."),
    ("NetworkX", "connected_components"): Example("Identify disconnected groups.", "Undirected edges: A—B, B—C, D—E\nIsolated node: F", "{A, B, C}, {D, E}, {F}"),
    ("PyTorch", "optimizer.zero_grad"): Example("Compare two gradient steps without unintended accumulation.", "Previous gradient: 4\nNext backward pass contributes: 3", "After clearing, the new gradient is 3. Without clearing it would accumulate to 7."),
    ("OpenCV", "cv2.Canny"): Example("Inspect an edge map for a sharp brightness transition.", "Each image row has a dark left half and a bright right half.", "A binary edge map with a near-vertical white line at the transition; flat regions stay black."),
    ("NLTK", "FreqDist"): CASES["NLTK"],
    ("PyArrow", "pa.Table"): CASES["PyArrow"],
}

SEABORN_COMPARISON = Example(
    "Use the same data for a static report and an interactive dashboard. Choose a library for each deliverable.",
    "hours  score  group\n1      52     A\n2      64     A\n3      75     B\n4      87     B",
    "Static report — Seaborn: four points with colored groups and a legend; export as PNG or PDF.\n"
    "Interactive dashboard — Altair: the same four points and group colors; hovering at (3, 75) "
    "shows hours=3, score=75, group=B.\n"
    "In both versions: x = hours, y = score, color = group.",
)


def coaching_for(source_key, topic, answer, explanation):
    name, key = source_key.split(":", 1)
    scenario = CASES[name]
    if source_key == "Seaborn:alternative-1-written":
        return (
            SEABORN_COMPARISON.scenario, SEABORN_COMPARISON.data,
            "Start with the deliverable. Which audience needs a fixed figure, and which needs to inspect individual points in a browser?",
            SEABORN_COMPARISON.output,
            "Recommend Seaborn for the static report and Altair for the interactive dashboard. "
            "Explain the rendering target and interaction requirements, and mention that both can encode the same data.",
            "Seaborn builds on Matplotlib and fits a static plotting workflow. Altair describes field encodings "
            "and tooltip interactions declaratively. Both tools can produce the basic scatter plot, so the output requirements drive the choice.",
        )

    if source_key == "Seaborn:alternative-0-written":
        return (
            scenario.scenario, scenario.data,
            "Ask whether you need high-level statistical defaults or detailed control over individual axes and artists.",
            scenario.output,
            "Choose Seaborn for a quick grouped box plot from the tidy table. Choose Matplotlib directly if you need "
            "precise control over the axes, labels, and individual plot elements. Both can show medians of 12 and 20.",
            "Seaborn supplies statistical defaults on top of Matplotlib, while direct Matplotlib code offers lower-level control.",
        )
    elif key.startswith("api-"):
        api_example = API_CASES.get((name, topic))
        if api_example:
            scenario = api_example
        if key.endswith("-sequence"):
            hint = f"For {topic}, name an input assumption you can check and one property you would verify in the result."
            if api_example:
                answer = f"Before using {topic}, make sure the input fits this case:\n{scenario.data}\n\nAfterward, check:\n{scenario.output}"
        elif key.endswith("-identify"):
            hint = "Underline the action in the prompt. Eliminate choices that describe a different stage, such as loading, transforming, or displaying."
        else:
            hint = f"For {topic}, describe what goes in and what changes or comes out."
        if not api_example:
            scenario = Example(f"Related library example: {scenario.scenario}", scenario.data, scenario.output)
    elif key.startswith("pitfall-"):
        hint = "Describe what can go wrong, what evidence would reveal it, and one check that would prevent it."
    elif key.startswith("alternative-") or key == "choose":
        hint = "Start with what the deliverable must do. Compare output format, scale, performance, or integration as relevant."
    elif key in {"package", "import"}:
        hint = "Distinguish the name used to install the package from the module name and any alias used in Python code."
    elif key == "level":
        hint = "Think about the prerequisites you would want before attempting the example. The prompt asks for the library’s level in this curriculum."
    elif key == "category":
        hint = "Classify the type of work demonstrated by the sample, such as plotting, numerical processing, or model training."
    else:
        hint = "Start with the sample input, describe the operation, and say how you would recognize a useful result."
    return scenario.scenario, scenario.data, hint, scenario.output, answer, explanation
