from flask import Flask, jsonify, render_template
import random
from collections import deque

app = Flask(__name__)

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)

# ------------------ HELPERS ------------------

def get_neighbors(state):
    neighbors = []
    blank = state.index(0)
    row, col = divmod(blank, 3)

    moves = [(-1, 0, 'Up'), (1, 0, 'Down'), (0, -1, 'Left'), (0, 1, 'Right')]

    for dr, dc, direction in moves:
        nr, nc = row + dr, col + dc
        if 0 <= nr < 3 and 0 <= nc < 3:
            new_state = list(state)
            swap_idx = nr * 3 + nc
            moved_tile = new_state[swap_idx]

            new_state[blank], new_state[swap_idx] = new_state[swap_idx], new_state[blank]

            neighbors.append((tuple(new_state), direction, moved_tile))

    return neighbors


def is_solvable(state):
    tiles = [t for t in state if t != 0]
    inversions = sum(
        1 for i in range(len(tiles))
        for j in range(i + 1, len(tiles))
        if tiles[i] > tiles[j]
    )
    return inversions % 2 == 0


# ------------------ BFS ------------------

def bfs(start):
    start = tuple(start)

    queue = deque([start])
    visited_set = set([start])

    parent = {start: None}
    move_info = {start: None}

    visited_order = []

    while queue:
        current = queue.popleft()
        visited_order.append(list(current))

        if current == GOAL:
            path, moves = [], []
            node = current

            while node is not None:
                path.append(list(node))
                moves.append(move_info[node])
                node = parent[node]

            path.reverse()
            moves.reverse()

            return {
                "path": path,
                "moves": moves,
                "visited": visited_order,
                "solved": True,
                "stats": {
                    "visited_count": len(visited_order),
                    "path_length": len(path) - 1
                }
            }

        for neighbor, direction, tile in get_neighbors(current):
            if neighbor not in visited_set:
                visited_set.add(neighbor)
                queue.append(neighbor)
                parent[neighbor] = current
                move_info[neighbor] = {"dir": direction, "tile": tile}

    return {"solved": False, "visited": visited_order}


# ------------------ ROUTES ------------------

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/new-puzzle')
def new_puzzle():
    while True:
        state = list(range(9))
        random.shuffle(state)
        if is_solvable(state) and tuple(state) != GOAL:
            break

    return jsonify({
        "state": state,
        "goal": list(GOAL)
    })


@app.route('/api/solve-bfs/<path:state_str>')
def solve_bfs(state_str):
    try:
        state = list(map(int, state_str.split(',')))

        if len(state) != 9 or set(state) != set(range(9)):
            return jsonify({"error": "Invalid state"}), 400

        if not is_solvable(state):
            return jsonify({"error": "Puzzle not solvable"}), 400

        result = bfs(state)
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ------------------ RUN ------------------

if __name__ == '__main__':
    app.run(debug=True)