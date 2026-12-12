# GDPR Personal Data Research Flowchart DASH
# Decision Tree Dash App — Beginner’s Guide

This app presents a decision tree as a simple web page. It reads the questions and outcomes from `logic.json`, lets someone answer **Yes** or **No**, and draws the route they have taken as a graph. At the end, the user can restart or save the graph as an SVG image.

## 1. Project files

Put these files in the same folder:

```text
your-project/
├── app.py
├── logic.json
└── intro_text.md       # Optional
```

- **`app.py`** contains the Python application: it loads the tree, builds the page, handles clicks, and draws the graph.
- **`logic.json`** contains the decision-tree questions, branches, and results.
- **`intro_text.md`** is optional introductory text displayed above the decision tree.

The app looks for `logic.json` and `intro_text.md` in the same folder as `app.py`.

## 2. Install and run the app

You’ll need Python installed. Open a terminal in the project folder and install the dependencies:

```bash
python -m pip install dash plotly
```

Start the app:

```bash
python app.py
```

Dash will print a local address in the terminal. Open that address in your browser. To stop the app, return to the terminal and press **Ctrl+C**.

## 3. How `logic.json` is organized

The JSON file is an object whose keys are node IDs. The starting node is set in `app.py`:

```python
START_NODE = "A"
```

A question node has a `type`, the question `text`, and `answers` for the Yes and No branches. Each branch either points to the next node with `next`, or supplies text for a terminal result with `finish`.

For example:

```json
{
  "A": {
    "type": "question",
    "text": "Do you process personal data in your research project?",
    "answers": {
      "yes": {
        "next": "B"
      },
      "no": {
        "finish": "GDPR not applicable"
      }
    }
  },
  "B": {
    "type": "question",
    "text": "Have you clearly described the purpose for which you process personal data?",
    "answers": {
      "yes": {
        "next": "C"
      },
      "no": {
        "finish": "Processing of personal data is not allowed."
      }
    }
  }
```

In this example:

1. The app starts at node `A`.
2. A **Yes** answer shows the branch message, then goes to node `B`.
3. A **No** answer ends the decision tree with a result.
4. Either answer at `B` ends with a result.

### Branch messages

A branch can include a `message` as well as a `next` node:

```json
"yes": {
    "next": "B",
    "message": "Go to Further Processing"
}
```

The message is displayed in the app and appears as its own node in the graph. The path then continues to node `B`.

### Terminal branches and finish nodes

A branch containing `finish` is treated as a final result. The app converts it into a finish node internally, so you usually don’t need to create a separate node for every outcome.

You can also define a finish node directly:

```json
"C": {
  "type": "finish",
  "text": "Your result goes here."
}
```

The graph styles finish nodes red with white text. At the finish, the Yes/No buttons are hidden, and the **Restart** button appears.

## 4. Normalizing the JSON

Before displaying the tree, `normalize_tree()` makes a few adjustments and checks the data:

- It changes node `D`’s `answer` field to `answers` if needed.
- It converts node `J`’s `answers.finish` text into a regular finish node when `J` is marked as a conclusion.
- It converts terminal question branches that use `finish`—or a `message` with no `next`—into finish nodes.
- It checks that the starting node exists and that each Yes/No branch points to a valid node.

These adjustments are there to accommodate the JSON format described in the project. For new nodes, it’s clearest to use the standard `answers` format and either a `next` or `finish` branch.

If the app reports a missing node or branch, check that the node IDs match exactly. For example, `"next": "B"` must point to a `"B"` key in the JSON object.

## 5. Optional introduction text

Create `intro_text.md` next to `app.py` and write the introduction you want visitors to see. For example:

```markdown
## Before you begin

Answer each question to find the relevant next step.
```

If the file isn’t present, the app simply displays no introduction.

## 6. What the main parts of `app.py` do

### Configuration

The settings near the top control the starting node and graph dimensions:

```python
START_NODE = "A"

GRAPH_HEIGHT = 440
GRAPH_WIDTH = 1100
GRAPH_COLUMNS = 3
BOX_WIDTH = 5.2
STEP_X = 6.4
NODE_TEXT_WIDTH = 24
```

- `START_NODE` selects the first node.
- `GRAPH_COLUMNS` sets how many graph nodes fit in each row.
- `BOX_WIDTH` and `STEP_X` control box width and spacing.
- `NODE_TEXT_WIDTH` controls how many characters are used when wrapping graph text.
- `GRAPH_HEIGHT` and `GRAPH_WIDTH` set the graph’s base dimensions.

### Loading and preparing the tree

`load_tree()` reads and parses `logic.json`. `normalize_tree()` then prepares the tree and checks its structure. The prepared data is stored in `TREE`, which the rest of the app uses.

### Building the page

`app.layout` defines the visible page: the introduction, current question, Yes/No buttons, Restart and SVG buttons, and the decision-path graph.

The current node and the route taken so far are stored in a Dash `dcc.Store` component called `session`. This is internal app state; it is not displayed as JSON in the page.

### Handling answers

The `advance_question()` callback runs when the user clicks Yes, No, or Restart. It:

1. Finds the selected branch in the current node.
2. Updates the current node and the saved path.
3. Builds an updated graph showing the route so far.
4. Hides the answer buttons and shows Restart when the next node is a finish.

### Drawing the visited-path graph

`make_tree_figure()` builds a Plotly figure using only the nodes on the route the user has taken. It includes branch messages as separate nodes and puts each node’s ID in small text inside its box.

`graph_position()` gives each node a position in a serpentine, or “snaking,” layout:

- The first row runs left-to-right.
- The next row runs right-to-left.
- The following row runs left-to-right again.

The number of columns per row is controlled by `GRAPH_COLUMNS`.

### Saving the graph

The **Save graph as SVG** button is hidden until the user reaches a finish node. When clicked, a browser-side callback asks Plotly to download the graph as an SVG file. This avoids requiring a separate server-side image-export package.

## 7. Changing the graph layout

To put more or fewer nodes on each row, change:

```python
GRAPH_COLUMNS = 3
```

For example, setting it to `4` gives the graph four node positions per row before it wraps. The wrapping direction continues to alternate on each row.

To change how much horizontal space separates boxes, adjust `STEP_X`. Keep it larger than `BOX_WIDTH` so adjacent boxes have room between them.

## 8. Common issues

- **The app says `logic.json` is missing:** Check that it is in the same folder as `app.py`, and that its name is exactly `logic.json`.
- **The JSON won’t load:** Make sure strings use double quotes, commas are placed correctly, and there are no comments in the JSON file.
- **A branch points to a missing node:** Check that the branch’s `next` value exactly matches a node ID in `logic.json`.
- **The introduction doesn’t appear:** Confirm that `intro_text.md` is beside `app.py` and contains text.
- **The SVG button doesn’t appear:** It only becomes available after the app reaches a finish node.
