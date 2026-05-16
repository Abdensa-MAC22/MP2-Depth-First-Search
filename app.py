from flask import Flask, jsonify, render_template
from flask_cors import CORS
import random

app = Flask(__name__)
# Enable CORS so your frontend can communicate seamlessly with your API
CORS(app)

GOAL_STATE = (1, 2, 3, 4, 5, 6, 7, 8, 0)

def get_manhattan_distance(state):
    """Calculates the Manhattan Distance heuristic for the state."""
    distance = 0
    for i, val in enumerate(state):
        if val != 0:
            goal_idx = GOAL_STATE.index(val)
            curr_row, curr_col = divmod(i, 3)
            goal_row, goal_col = divmod(goal_idx, 3)
            distance += abs(curr_row - goal_row) + abs(curr_col - goal_col)
    return distance

def get_neighbors(state):
    """Generates valid moves from the current board state."""
    neighbors = []
    blank_idx = state.index(0)
    row, col = divmod(blank_idx, 3)
    
    # Possible moves: (row_offset, col_offset, direction_name)
    moves = [
        (-1, 0, 'up'),
        (1, 0, 'down'),
        (0, -1, 'left'),
        (0, 1, 'right')
    ]
    
    for dr, dc, direction in moves:
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < 3 and 0 <= new_col < 3:
            new_blank_idx = new_row * 3 + new_col
            new_state = list(state)
            new_state[blank_idx], new_state[new_blank_idx] = new_state[new_blank_idx], new_state[blank_idx]
            neighbors.append((tuple(new_state), direction))
            
    return neighbors

def is_solvable(state):
    """Checks if an 8-puzzle configuration is solvable using inversion count."""
    state_list = [x for x in state if x != 0]
    inversions = 0
    for i in range(len(state_list)):
        for j in range(i + 1, len(state_list)):
            if state_list[i] > state_list[j]:
                inversions += 1
    return inversions % 2 == 0

def dfs_solver(start_state, max_depth=200):
    """
    Solves the 8-puzzle using Depth-First Search (DFS).
    Uses a depth-limited approach to prevent searching infinitely 
    on deep or complex pathways.
    """
    # Stack stores: (current_state, path_taken, moves_directions_taken, current_depth)
    stack = [(start_state, [start_state], [], 0)]
    visited_order = []
    visited_set = set()

    while stack:
        curr_state, path, moves, depth = stack.pop()
        
        if curr_state in visited_set:
            continue
            
        visited_set.add(curr_state)
        visited_order.append(list(curr_state))
        
        # Check if Goal State is reached
        if curr_state == GOAL_STATE:
            # Format moves list to match your JS client structure: { dir: "up/down/etc" }
            formatted_moves = [{"dir": m} for m in moves]
            # First element of path has no prior move
            formatted_moves.insert(0, None) 
            
            return {
                "solved": True,
                "path": [list(s) for s in path],
                "moves": formatted_moves,
                "visited": visited_order,
                "stats": {
                    "visited_count": len(visited_order),
                    "path_length": len(path) - 1
                }
            }
            
        # Stop digging deeper if the depth limit is reached
        if depth >= max_depth:
            continue
            
        # Add unvisited neighbors to the stack (reversing prioritizes conventional execution)
        for neighbor, direction in reversed(get_neighbors(curr_state)):
            if neighbor not in visited_set:
                stack.append((
                    neighbor, 
                    path + [neighbor], 
                    moves + [direction], 
                    depth + 1
                ))
                
    return {"solved": False}

@app.route('/')
def index():
    """Serves the main HTML visualizer page."""
    return render_template('index.html')

@app.route('/api/new-puzzle', methods=['GET'])
def new_puzzle():
    """Generates a random solvable 8-puzzle state."""
    while True:
        state_list = list(GOAL_STATE)
        random.shuffle(state_list)
        state_tuple = tuple(state_list)
        # Ensure we don't start at the goal and that the puzzle is solvable
        if state_tuple != GOAL_STATE and is_solvable(state_tuple):
            heuristic = get_manhattan_distance(state_tuple)
            # Standard DFS gets stuck or reaches limits quickly if starting from very far.
            # We filter for states with h <= 12 to ensure real-time visualizer responsiveness.
            if heuristic <= 12:
                return jsonify({
                    "state": list(state_tuple),
                    "heuristic": heuristic
                })

@app.route('/api/solve-bfs/<string:state_str>', methods=['GET'])
def solve_puzzle_api(state_str):
    """Parses incoming state string and runs DFS."""
    try:
        start_state = tuple(map(int, state_str.split(',')))
        if len(start_state) != 9:
            raise ValueError("State must contain exactly 9 values.")
    except Exception as e:
        return jsonify({"error": f"Invalid state input: {str(e)}"}), 400

    result = dfs_solver(start_state, max_depth=35)
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True, port=5000)