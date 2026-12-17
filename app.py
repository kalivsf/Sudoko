import copy
import json
import os
import random
import time
import streamlit as st

st.set_page_config(
    page_title="Sudoku Rosa",
    page_icon="🌸",
    layout="centered",
)

RECORD_FILE = "sudoku_record.json"
MAX_ERRORS = 3
MAX_HINTS = 3

st.markdown(
    """
    <style>
        .stApp {
            background-color: #fff0f6;
            color: #4a0e2e;
        }
        .main .block-container {
            max-width: 540px;
            padding-top: 1rem;
            padding-bottom: 2rem;
        }
        .rosa-card {
            background-color: #ffffff;
            border: 2px solid #f472b6;
            border-radius: 12px;
            padding: 10px 12px;
            margin-bottom: 10px;
            text-align: center;
        }
        .rosa-title {
            color: #831843;
            font-size: 1.5rem;
            font-weight: 800;
            margin: 0;
        }
        .rosa-sub {
            color: #9d174d;
            font-size: 0.85rem;
            margin: 4px 0 0 0;
        }
        .rosa-box {
            background-color: #ffffff;
            border: 1.5px solid #f472b6;
            border-radius: 10px;
            padding: 8px 6px;
            text-align: center;
        }
        .rosa-box-label {
            font-size: 0.7rem;
            font-weight: 700;
            color: #9d174d;
            text-transform: uppercase;
        }
        .rosa-box-val {
            font-size: 1.1rem;
            font-weight: 800;
            color: #4a0e2e;
        }
        .rosa-err {
            background-color: #ffe4e6;
            border: 2px solid #e11d48;
            color: #9f1239;
            border-radius: 10px;
            padding: 10px;
            font-weight: 700;
            text-align: center;
            margin: 8px 0;
        }
        .rosa-win {
            background-color: #fce7f3;
            border: 2px solid #db2777;
            color: #831843;
            border-radius: 10px;
            padding: 12px;
            font-weight: 800;
            text-align: center;
            margin: 8px 0;
        }
        div[data-testid="stButton"] > button {
            min-height: 42px;
            font-weight: 700;
            border-radius: 8px;
            border: 1.5px solid #f472b6;
            background-color: #ffe4ef;
            color: #4a0e2e;
        }
        div[data-testid="stButton"] > button:hover {
            background-color: #fbcfe8;
            border-color: #db2777;
        }
        div[data-testid="stButton"] > button[kind="primary"] {
            background-color: #db2777;
            color: #ffffff;
            border-color: #be185d;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_record():
    if os.path.exists(RECORD_FILE):
        try:
            with open(RECORD_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                val = data.get("best_time")
                if isinstance(val, (int, float)) and val > 0:
                    return float(val)
        except Exception:
            return None
    return None


def save_record(seconds: float):
    try:
        with open(RECORD_FILE, "w", encoding="utf-8") as f:
            json.dump({"best_time": float(seconds)}, f)
    except Exception:
        pass


def format_time(seconds):
    if seconds is None:
        return "--:--"
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def is_valid(board, row, col, num):
    if num in board[row]:
        return False
    for r in range(9):
        if board[r][col] == num:
            return False
    start_r = (row // 3) * 3
    start_c = (col // 3) * 3
    for r in range(start_r, start_r + 3):
        for c in range(start_c, start_c + 3):
            if board[r][c] == num:
                return False
    return True


def solve_board(board):
    for r in range(9):
        for c in range(9):
            if board[r][c] == 0:
                nums = list(range(1, 10))
                random.shuffle(nums)
                for n in nums:
                    if is_valid(board, r, c, n):
                        board[r][c] = n
                        if solve_board(board):
                            return True
                        board[r][c] = 0
                return False
    return True


def generate_puzzle():
    solution = [[0 for _ in range(9)] for _ in range(9)]
    solve_board(solution)
    puzzle = copy.deepcopy(solution)

    # Garante que nenhuma das 9 grades 3x3 comece completa
    for box_r in range(0, 9, 3):
        for box_c in range(0, 9, 3):
            cells = [
                (r, c)
                for r in range(box_r, box_r + 3)
                for c in range(box_c, box_c + 3)
            ]
            random.shuffle(cells)
            to_remove = random.randint(3, 5)
            for idx in range(to_remove):
                rr, cc = cells[idx]
                puzzle[rr][cc] = 0

    return puzzle, solution


def init_game():
    puzzle, solution = generate_puzzle()
    st.session_state.puzzle = puzzle
    st.session_state.solution = solution
    st.session_state.board = copy.deepcopy(puzzle)
    st.session_state.fixed = [
        [puzzle[r][c] != 0 for c in range(9)] for r in range(9)
    ]
    st.session_state.error_cells = [[False for _ in range(9)] for _ in range(9)]
    st.session_state.errors = 0
    st.session_state.hints_left = MAX_HINTS
    st.session_state.selected = None
    st.session_state.start_time = time.time()
    st.session_state.end_time = None
    st.session_state.status = "playing"
    st.session_state.new_record = False
    st.session_state.message = ""

    if "best_time" not in st.session_state:
        st.session_state.best_time = load_record()


if "board" not in st.session_state:
    init_game()


def select_cell(r, c):
    if st.session_state.status != "playing":
        return
    if not st.session_state.fixed[r][c]:
        st.session_state.selected = (r, c)
        st.session_state.message = ""


def is_board_solved():
    for r in range(9):
        for c in range(9):
            if st.session_state.board[r][c] != st.session_state.solution[r][c]:
                return False
    return True


def handle_win():
    st.session_state.status = "won"
    st.session_state.end_time = time.time()
    elapsed = st.session_state.end_time - st.session_state.start_time
    best = st.session_state.best_time
    if best is None or elapsed < best:
        st.session_state.best_time = elapsed
        st.session_state.new_record = True
        save_record(elapsed)
    else:
        st.session_state.new_record = False


def put_number(num):
    if st.session_state.status != "playing":
        return
    if st.session_state.selected is None:
        st.session_state.message = "Toque ou clique em uma célula vazia antes de escolher um número."
        return

    r, c = st.session_state.selected
    if st.session_state.fixed[r][c]:
        return

    if num == 0:
        st.session_state.board[r][c] = 0
        st.session_state.error_cells[r][c] = False
        st.session_state.message = ""
        return

    if num == st.session_state.solution[r][c]:
        st.session_state.board[r][c] = num
        st.session_state.error_cells[r][c] = False
        st.session_state.message = ""
        if is_board_solved():
            handle_win()
    else:
        st.session_state.board[r][c] = num
        st.session_state.error_cells[r][c] = True
        st.session_state.errors += 1
        restantes = MAX_ERRORS - st.session_state.errors
        if st.session_state.errors >= MAX_ERRORS:
            st.session_state.status = "gameover"
            st.session_state.end_time = time.time()
            st.session_state.message = ""
