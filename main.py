import html as html_utils
import json
import textwrap
from pathlib import Path

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html


BASE_DIR = Path(__file__).resolve().parent
LOGIC_FILE = BASE_DIR / "logic.json"
INTRO_FILE = BASE_DIR / "intro_text.md"
START_NODE = "A"

GRAPH_HEIGHT = 440
GRAPH_WIDTH = 1100
GRAPH_COLUMNS = 3
BOX_WIDTH = 5.2
STEP_X = 6.4
NODE_TEXT_WIDTH = 24


def load_tree(path):
    """Load the decision-tree JSON file."""
    with path.open(encoding="utf-8") as file:
        tree = json.load(file)

    if not isinstance(tree, dict):
        raise ValueError("logic.json must contain a JSON object of nodes.")

    return tree


def normalize_tree(tree):
    """Normalize inconsistent fields and terminal branches."""

    # Node D uses "answer" instead of "answers".
    if "D" in tree and "answer" in tree["D"] and "answers" not in tree["D"]:
        tree["D"]["answers"] = tree["D"].pop("answer")

    # Node J stores its final text in answers.finish.
    if "J" in tree and tree["J"].get("type") == "conclusion":
        finish_text = tree["J"].get("answers", {}).get("finish")

        if not isinstance(finish_text, str) or not finish_text.strip():
            raise ValueError(
                "Conclusion node 'J' must contain a non-empty "
                "'answers.finish' value."
            )

        tree["J"] = {"type": "finish", "text": finish_text}

    # Convert terminal question branches to explicit finish nodes.
    for node_id, node in list(tree.items()):
        if node.get("type") != "question":
            continue

        answers = node.get("answers")
        if not isinstance(answers, dict):
            raise ValueError(
                f"Question node {node_id!r} must have an 'answers' object."
            )

        for answer in ("yes", "no"):
            branch = answers.get(answer)

            if not isinstance(branch, dict):
                raise ValueError(
                    f"Question node {node_id!r} is missing its "
                    f"{answer!r} branch."
                )

            if "finish" in branch:
                finish_text = branch.pop("finish")
                branch.pop("next", None)
                terminal = True
            elif "next" not in branch and "message" in branch:
                finish_text = branch.pop("message")
                terminal = True
            elif "next" in branch:
                finish_text = None
                terminal = False
            else:
                raise ValueError(
                    f"Branch {answer!r} on node {node_id!r} needs "
                    "either 'next' or terminal 'finish' text."
                )

            if terminal:
                if not isinstance(finish_text, str) or not finish_text.strip():
                    raise ValueError(
                        f"Terminal branch {answer!r} on node {node_id!r} "
                        "must have non-empty text."
                    )

                result_id = f"{node_id}_{answer}_finish"
                if result_id in tree:
                    raise ValueError(
                        f"Generated finish node ID {result_id!r} already exists."
                    )

                tree[result_id] = {
                    "type": "finish",
                    "text": finish_text,
                }
                branch["next"] = result_id

    if START_NODE not in tree:
        raise ValueError(
            f"Starting node {START_NODE!r} is missing from logic.json."
        )

    # Check that all question branches point to existing nodes.
    for node_id, node in tree.items():
        if node.get("type") != "question":
            continue

        for answer in ("yes", "no"):
            destination = node["answers"][answer].get("next")
            if not isinstance(destination, str) or destination not in tree:
                raise ValueError(
                    f"Branch {answer!r} on node {node_id!r} points to "
                    f"missing or invalid node {destination!r}."
                )


TREE = load_tree(LOGIC_FILE)
normalize_tree(TREE)


def read_intro():
    """Read optional introduction text."""
    if INTRO_FILE.exists():
        return INTRO_FILE.read_text(encoding="utf-8")
    return ""


def question_style():
    return {
        "color": "#222222",
        "fontSize": "24px",
        "width": "100%",
        "boxSizing": "border-box",
        "textAlign": "center",
    }


def wrap_text(value, width=NODE_TEXT_WIDTH):
    """Wrap and HTML-escape text for graph annotations."""
    lines = []

    for paragraph in str(value).splitlines() or [""]:
        if paragraph.strip():
            lines.extend(textwrap.wrap(paragraph, width=width) or [""])
        else:
            lines.append("")

    return "<br>".join(html_utils.escape(line) for line in lines)


def node_text(node_id):
    node = TREE[node_id]
    return node.get("text") or node.get("message") or node_id


def graph_position(index):
    """Return a serpentine (column, row) position for a graph node."""
    row, position_in_row = divmod(index, GRAPH_COLUMNS)

    if row % 2 == 0:
        column = position_in_row
    else:
        column = GRAPH_COLUMNS - 1 - position_in_row

    return column, row


def make_tree_figure(path):
    """Create a serpentine graph of the visited path only."""
    nodes = [{
        "code": START_NODE,
        "text": node_text(START_NODE),
        "kind": "question",
    }]
    edges = []
    current_id = START_NODE

    for step in path:
        branch = TREE[current_id]["answers"][step["answer"]]
        next_id = step["to"]

        # Show branch messages as separate graph nodes.
        if branch.get("message"):
            message_index = len(nodes)
            nodes.append({
                "code": current_id,
                "text": branch["message"],
                "kind": "message",
            })
            edges.append({
                "source": message_index - 1,
                "target": message_index,
                "label": step["answer"].capitalize(),
            })
            edge_label = ""
        else:
            edge_label = step["answer"].capitalize()

        destination = TREE[next_id]
        destination_kind = (
            "question" if destination.get("type") == "question" else "finish"
        )
        destination_index = len(nodes)

        nodes.append({
            "code": next_id,
            "text": node_text(next_id),
            "kind": destination_kind,
        })
        edges.append({
            "source": len(nodes) - 2,
            "target": destination_index,
            "label": edge_label,
        })

        current_id = next_id

    row_step = GRAPH_HEIGHT / 100
    positions = []

    for index, node in enumerate(nodes):
        col, row = graph_position(index)
        wrapped = wrap_text(node["text"])
        line_count = max(1, wrapped.count("<br>") + 1)
        box_height = max(1.2, 0.55 + 0.34 * (line_count + 1))

        positions.append({
            "x": col * STEP_X,
            "y": -row * row_step,
            "row": row,
            "wrapped": wrapped,
            "line_count": line_count,
            "height": box_height,
            "kind": node["kind"],
            "code": html_utils.escape(str(node["code"])),
        })

    fig = go.Figure()

    # Draw boxes and their labels.
    for position in positions:
        x = position["x"]
        y = position["y"]
        half_height = position["height"] / 2
        kind = position["kind"]

        if kind == "question":
            fill_color, text_color = "#eaf3ff", "#222222"
        elif kind == "finish":
            fill_color, text_color = "#ff0000", "#ffffff"
        else:
            fill_color, text_color = "#fff4d6", "#222222"

        fig.add_shape(
            type="rect",
            x0=x - BOX_WIDTH / 2,
            x1=x + BOX_WIDTH / 2,
            y0=y - half_height,
            y1=y + half_height,
            line={"color": "#555555", "width": 1.5},
            fillcolor=fill_color,
            layer="below",
        )

        # Reduce text size as the number of wrapped lines increases.
        font_size = max(
            9,
            min(14, 14 - 0.6 * max(0, position["line_count"] - 3)),
        )

        fig.add_annotation(
            x=x,
            y=y,
            text=(
                f"<span style='font-size:9px'><b>{position['code']}</b></span>"
                f"<br><span style='font-size:{font_size}px'>"
                f"{position['wrapped']}</span>"
            ),
            showarrow=False,
            align="center",
            xanchor="center",
            yanchor="middle",
            font={"color": text_color},
            width=210,
        )

    # Draw arrows between consecutive visited nodes.
    for edge in edges:
        source = positions[edge["source"]]
        target = positions[edge["target"]]

        if source["row"] == target["row"]:
            # Point toward the next box, regardless of row direction.
            direction = 1 if target["x"] > source["x"] else -1
            source_x = source["x"] + direction * BOX_WIDTH / 2
            target_x = target["x"] - direction * BOX_WIDTH / 2
            source_y = source["y"]
            target_y = target["y"]
        else:
            # New rows begin below the previous row's ending node.
            source_x = source["x"]
            target_x = target["x"]
            source_y = source["y"] - source["height"] / 2
            target_y = target["y"] + target["height"] / 2

        fig.add_annotation(
            x=target_x,
            y=target_y,
            ax=source_x,
            ay=source_y,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            text=edge["label"],
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=1.5,
            arrowcolor="#1976d2",
            font={"size": 12, "color": "#1976d2"},
            bgcolor="white",
        )

    rows = max(1, (len(nodes) + GRAPH_COLUMNS - 1) // GRAPH_COLUMNS)
    max_half_height = max(position["height"] / 2 for position in positions)

    x_min = -BOX_WIDTH / 2 - 0.8
    x_max = (GRAPH_COLUMNS - 1) * STEP_X + BOX_WIDTH / 2 + 0.8
    y_top = max_half_height + 0.8
    y_bottom = -(rows - 1) * row_step - max_half_height - 0.8

    fig.update_layout(
        width=GRAPH_WIDTH,
        height=max(GRAPH_HEIGHT, rows * GRAPH_HEIGHT),
        autosize=False,
        margin={"l": 55, "r": 55, "t": 40, "b": 40},
        xaxis={
            "visible": False,
            "range": [x_min, x_max],
            "fixedrange": True,
        },
        yaxis={
            "visible": False,
            "range": [y_bottom, y_top],
            "fixedrange": True,
        },
        plot_bgcolor="white",
        paper_bgcolor="white",
    )

    return fig


def graph_style(figure):
    """Keep the graph component within its container."""
    return {
        "width": "100%",
        "height": f"{int(figure.layout.height)}px",
    }


app = Dash(__name__)
initial_figure = make_tree_figure([])

app.layout = html.Div(
    [
        dcc.Store(id="session", data={"node": START_NODE, "path": []}),

        dcc.Markdown(
            read_intro(),
            style={
                "fontSize": "18px",
                "width": "100%",
                "boxSizing": "border-box",
                "margin": "0",
            },
        ),

        html.Div(
            [
                html.Div(
                    node_text(START_NODE),
                    id="question",
                    style=question_style(),
                ),
                html.Div(id="message"),

                html.Div(
                    [
                        html.Button("Yes", id="yes-button", n_clicks=0),
                        html.Button("No", id="no-button", n_clicks=0),
                    ],
                    id="answer-buttons",
                    style={"display": "flex", "gap": "20px"},
                ),

                html.Button(
                    "Restart",
                    id="restart-button",
                    n_clicks=0,
                    style={"display": "none"},
                ),

                html.Button(
                    "Save graph as SVG",
                    id="save-graph-button",
                    n_clicks=0,
                    style={"display": "none"},
                ),
            ],
            style={
                "width": "100%",
                "boxSizing": "border-box",
                "padding": "32px",
                "border": "1px solid #cccccc",
                "borderRadius": "12px",
                "backgroundColor": "#ffffff",
                "boxShadow": "0 2px 8px rgba(0, 0, 0, 0.08)",
                "display": "flex",
                "flexDirection": "column",
                "alignItems": "center",
                "gap": "20px",
                "flex": "0 0 auto",
            },
        ),

        html.Div(
            [
                html.H3("Decision path"),
                dcc.Graph(
                    id="tree-graph",
                    figure=initial_figure,
                    config={
                        "displayModeBar": False,
                        "responsive": False,
                    },
                    style=graph_style(initial_figure),
                ),
            ],
            id="graph-scroll",
            style={
                "width": "100%",
                "height": "480px",
                "boxSizing": "border-box",
                "overflowX": "hidden",
                "overflowY": "auto",
                "flex": "0 0 auto",
            },
        ),
    ],
    style={
        "width": "100%",
        "minHeight": "100vh",
        "boxSizing": "border-box",
        "display": "flex",
        "flexDirection": "column",
        "justifyContent": "flex-start",
        "alignItems": "stretch",
        "textAlign": "center",
        "gap": "24px",
        "fontFamily": "Verdana, sans-serif",
        "padding": "24px",
    },
)


@app.callback(
    Output("question", "children"),
    Output("question", "style"),
    Output("message", "children"),
    Output("session", "data"),
    Output("tree-graph", "figure"),
    Output("tree-graph", "style"),
    Output("answer-buttons", "style"),
    Output("restart-button", "style"),
    Input("yes-button", "n_clicks"),
    Input("no-button", "n_clicks"),
    Input("restart-button", "n_clicks"),
    State("session", "data"),
    prevent_initial_call=True,
)
def advance_question(yes_clicks, no_clicks, restart_clicks, session):
    if ctx.triggered_id == "restart-button":
        initial_session = {"node": START_NODE, "path": []}
        figure = make_tree_figure([])

        return (
            node_text(START_NODE),
            question_style(),
            "",
            initial_session,
            figure,
            graph_style(figure),
            {"display": "flex", "gap": "20px"},
            {"display": "none"},
        )

    current_id = session["node"]
    current_node = TREE[current_id]

    if current_node.get("type") != "question":
        figure = make_tree_figure(session["path"])
        return (
            "Finished",
            question_style(),
            current_node.get("text", ""),
            session,
            figure,
            graph_style(figure),
            {"display": "none"},
            {"display": "inline-block"},
        )

    answer = "yes" if ctx.triggered_id == "yes-button" else "no"
    branch = current_node["answers"][answer]
    next_id = branch["next"]
    next_node = TREE[next_id]

    path = session["path"] + [
        {"from": current_id, "answer": answer, "to": next_id}
    ]
    new_session = {"node": next_id, "path": path}
    figure = make_tree_figure(path)

    if next_node.get("type") == "finish":
        question_text = "Finished"
        message_text = next_node.get("text", "")
        answer_style = {"display": "none"}
        restart_style = {"display": "inline-block"}
    else:
        question_text = node_text(next_id)
        message_text = branch.get("message", "")
        answer_style = {"display": "flex", "gap": "20px"}
        restart_style = {"display": "none"}

    return (
        question_text,
        question_style(),
        message_text,
        new_session,
        figure,
        graph_style(figure),
        answer_style,
        restart_style,
    )


@app.callback(
    Output("save-graph-button", "style"),
    Input("session", "data"),
)
def show_save_button(session):
    node = TREE.get(session.get("node", ""))

    if node and node.get("type") == "finish":
        return {"display": "inline-block"}

    return {"display": "none"}


# Export the graph in the browser as SVG. No Kaleido or server-side
# image conversion is needed.
app.clientside_callback(
    """
    function(n_clicks) {
        if (!n_clicks) {
            return window.dash_clientside.no_update;
        }

        const graph = document.querySelector(
            "#tree-graph .js-plotly-plot"
        );

        if (graph && window.Plotly) {
            window.Plotly.downloadImage(graph, {
                format: "svg",
                filename: "decision-path"
            });
        }

        return window.dash_clientside.no_update;
    }
    """,
    Output("graph-scroll", "title"),
    Input("save-graph-button", "n_clicks"),
    prevent_initial_call=True,
)


if __name__ == "__main__":
    app.run(debug=True)
