import json

# Open the JSON file and parse it into Python dictionaries.
# This assumes logic.json is in the same folder as this script.
with open("logic.json", encoding="utf-8") as f:
    tree = json.load(f)

# The JSON has node IDs (such as "A" and "B") at its top level,
# so the tree dictionary itself is the node lookup.
nodes = tree

# ID of the node where path exploration begins.
start = "A"

# These lists collect completed paths and problems found during traversal.
errors = []
paths = []


def walk(node_id, path, active):
    """Explore every answer path starting from node_id.

    Args:
        node_id: The ID of the node to inspect.
        path: A list of readable steps taken to reach this node.
        active: A set of node IDs already visited on this route.
                It is used to detect cycles.
    """
    # Check that a node with this ID exists in the JSON.
    if node_id not in nodes:
        errors.append(f"Missing node: {node_id!r}")
        return

    # If this node is already on the current route, following it again
    # would create a loop. Stop this route and report the cycle.
    if node_id in active:
        errors.append(f"Cycle detected: {node_id}")
        return

    # Get this node's full data, including its text and answers.
    node = nodes[node_id]
    answers = node.get("answers")

    # Each node is expected to have an "answers" dictionary.
    if not isinstance(answers, dict):
        errors.append(f"Node {node_id} has no valid 'answers' dictionary")
        return

    # A node with "finish" directly inside "answers" is treated as
    # a terminal node. Record the path and stop exploring this route.
    if "finish" in answers:
        paths.append(
            " ".join(path + [f"{node_id} --finish--> {answers['finish']}"])
        )
        return

    # Add this node to the set of nodes on the current route.
    # The | operator creates a new set, so another branch can have
    # its own set of active nodes.
    active = active | {node_id}

    # Explore each answer in this node, such as "yes" and "no".
    # "choice" is the answer label; "outcome" is its associated dictionary.
    for choice, outcome in answers.items():
        # Make a new path list with this answer step added.
        branch = path + [f"{node_id} --{choice}-->"]

        # Each answer is expected to be a dictionary.
        if not isinstance(outcome, dict):
            errors.append(
                f"Node {node_id}, answer {choice!r} is not a dictionary"
            )

        # If this answer ends the route, record it as finished.
        elif "finish" in outcome:
            # This records a generic label. To include the actual finish
            # value, replace "finished" with str(outcome["finish"]).
            paths.append(" ".join(branch + ["finished"]))

        # If this answer points to another node, explore that node.
        elif "next" in outcome:
            walk(outcome["next"], branch, active)

        # If the answer has neither destination nor finish information,
        # the JSON branch is incomplete or malformed.
        else:
            errors.append(
                f"Node {node_id}, answer {choice!r} "
                "has neither 'next' nor 'finish'"
            )


# Start exploring from node "A", with an empty path and no visited nodes.
walk(start, [], set())

# Display all routes that ended normally.
print("Paths:")
for path in paths:
    print(" -", path)

# Display any problems found. If there are none, print a success message.
print("\nIssues:")
if errors:
    for error in errors:
        print(" -", error)
else:
    print("No missing options, dangling references, or cycles found.")
