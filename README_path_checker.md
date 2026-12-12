### What the script does

It starts at node `"A"` and explores each answer branch. When an answer contains `"next"`, it follows that node ID. When it encounters `"finish"`, it records that route as complete. It also reports missing node IDs, malformed answer entries, missing `answers` dictionaries, and cycles on a route.

### Expected JSON shape

The script expects node IDs directly at the top level:

```json
{
  "A": {
    "answers": {
      "yes": {"next": "B"},
      "no": {"finish": "GDPR not applicable"}
    }
  },
  "B": {
    "answers": {
      "yes": {"finish": "Result one"},
      "no": {"finish": "Result two"}
    }
  }
}
```

A node can either have answer choices such as `"yes"` and `"no"`, or a terminal `"finish"` directly inside its `"answers"` dictionary.

### Showing the actual finish text

Currently, a finish inside an answer branch is printed as `"finished"`. For example, `{"finish": "Result one"}` produces a path ending with `finished`. To show the actual result text, change:

```python
paths.append(" ".join(branch + ["finished"]))
```

to:

```python
paths.append(" ".join(branch + [str(outcome["finish"])]))
```

The success message is also limited: the code does not specifically check that every question has both `"yes"` and `"no"` answers.
