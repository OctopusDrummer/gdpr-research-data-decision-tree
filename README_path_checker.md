# JSON Logic Path Checker

This Python script reads `logic.json`, starts at node `"A"`, and explores all answer paths it can reach. It prints completed paths and reports certain structural problems, such as missing node IDs, invalid `answers` data, and cycles.

## Requirements

- Python 3
- A `logic.json` file in the same folder as the script

The script uses Python’s built-in `json` module, so no additional package installation is required.

## Expected JSON structure

Node IDs must be top-level keys. A question node contains an `"answers"` object; each answer should contain either a `"next"` node ID or a `"finish"` value.

```json
{
  "A": {
    "type": "question",
    "text": "Do you process personal data?",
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
    "text": "Does another question apply?",
    "answers": {
      "yes": {
        "finish": "Result one"
      },
      "no": {
        "finish": "Result two"
      }
    }
  }
}
```

A terminal node can instead have `"finish"` directly inside its `"answers"` object:

```json
{
  "C": {
    "answers": {
      "finish": "Process complete"
    }
  }
}
```

## Configuration

The script reads `logic.json` and uses the parsed data as its node lookup. Change this line to use another starting node:

```python
start = "A"
```

The starting ID must match a top-level key in the JSON file.

## How it works

The `walk` function begins at the start node and examines each answer:

- If an answer has `"next"`, the function follows that node ID.
- If an answer has `"finish"`, the path is recorded as complete.
- If a referenced node is missing, the script records an error.
- If a node is encountered again on the current route, the script reports a cycle to prevent endless traversal.
- If an answer is not a dictionary, or has neither `"next"` nor `"finish"`, the script records an error.

At the end, the script prints the completed paths under **Paths** and any detected problems under **Issues**.

## Output detail

For answer-level endings, the current code prints the word `finished` rather than the value stored in `"finish"`. To print the actual finish text, replace:

```python
paths.append(" ".join(branch + ["finished"]))
```

with:

```python
paths.append(" ".join(branch + [str(outcome["finish"])]))
```

## Limitations

The checker examines only nodes reachable from the configured start node. It does not check unreachable nodes, enforce that every question has both `"yes"` and `"no"` choices, or validate every possible field in the JSON. The success message means no errors covered by this script were detected; it does not guarantee the entire JSON is correct.