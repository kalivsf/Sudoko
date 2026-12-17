import copy
import json
import os
import random
import time
import streamlit as st

st.set_page_config(
    page_title="Sudoku Clássico",
    page_icon="🧩",
    layout="centered",
    initial_sidebar_state="collapsed",
)

RECORD_FILE = "sudoku_record.json"
MAX_ERRORS = 3
MAX_HINTS = 3

THEMES = {
    "Claro": {
        "bg": "#f8fafc",
        "card": "#ffffff",
        "border_card": "#cbd5e1",
        "text": "#0f172a",
        "muted": "#475569",
        "grid_outer": "#0f172a",
        "btn_bg": "#ffffff",
        "btn_hover": "#f1f5f9",
        "accent": "#2563eb",
        "accent_text": "#ffffff",
        "error_text": "#b91c1c",
        "banner_ok_bg": "#dcfce7",
        "banner_ok_text": "#166534",
        "banner_err_bg": "#fee2e2",
        "banner_err_text": "#991b1b",
    },
    "Escuro": {
        "bg": "#0b1120",
        "card": "#111827",
        "border_card": "#334155",
        "text": "#f8fafc",
        "muted": "#94a3b8",
        "grid_outer": "#e2e8f0",
        "btn_bg": "#1e293b",
        "btn_hover": "#334155",
        "accent": "#3b82f6",
        "accent_text": "#ffffff",
        "error_text": "#fca5a5",
        "banner_ok_bg": "#052e16",
        "banner_ok_text": "#86efac",
        "banner_err_bg": "#450a0a",
        "banner_err_text": "#fca5a5",
    },
}


def load_record():
    if os.path.exists(RECORD_FILE):
        try:
            with open(RECORD_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("best_time")
        except Exception:
            return None
    return None


def save_record(seconds: float):
    try:
        with open(RECORD_FILE, "w", encoding="utf-8") as f:
            json.dump({"best_time": seconds}, f)
    except Exception:
        pass


def format_time(seconds: float | None) -> str:
    if seconds is None:
        return "--:--"
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def is_valid(board, row, col, num):
    if num in board[row]:
        return False
    if any(board[r][col] == num for r in range(9)):
        return False
    start_r, start_c = (row // 3) * 3, (col // 3) * 3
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


def generate_puzzle(empty_per_box_min=3, empty_per_box_max=5):
    solution = [[0 for _ in range(9)] for _ in range(9)]
    solve_board(solution)
    puzzle = copy.deepcopy(solution)

    for box_r in range(0, 9, 3):
        for box_c in range(0, 9, 3):
            cells = [
                (r, c)
                for r in range(box_r, box_r + 3)
                for c in range(box_c, box_c + 3)
            ]
            random.shuffle(cells)
            to_remove = random.randint(empty_per_box_min, empty_per_box_max)
            for i in range(to_remove):
                r, c = cells[i]
                puzzle[r][c] = 0

    return puzzle, solution


def init_game():
    puzzle, solution = generate_puzzle(empty_per_box_min=3, empty_per_box_max=5)
    st.session_state.puzzle = puzzle
    st.session_state.solution = solution
    st.session_state.board = copy.deepcopy(puzzle)
    st.session_state.fixed = [
        [puzzle[r][c] != 0 for c in range(9)] for r in range(9)
    ]
    st.session_state.errors_map = [[False for _ in range(9)] for _ in range(9)]
    st.session_state.errors = 0
    st.session_state.hints_left = MAX_HINTS
    st.session_state.selected = None
    st.session_state.start_time = time.time()
    st.session_state.end_time = None
    st.session_state.status = "playing"
    st.session_state.new_record = False
    st.session_state.last_msg = ""

    if "best_time" not in st.session_state:
        st.session_state.best_time = load_record()


if "theme_select" not in st.session_state:
    st.session_state.theme_select = "Claro"

if "board" not in st.session_state:
    init_game()

t = THEMES[st.session_state.theme_select]


def select_cell(r: int, c: int):
    if st.session_state.status != "playing":
        return
    if not st.session_state.fixed[r][c]:
        st.session_state.selected = (r, c)
        st.session_state.last_msg = ""


def check_victory():
    for r in range(9):
        for c in range(9):
            if st.session_state.board[r][c] != st.session_state.solution[r][c]:
                return False
    return True


def finish_victory():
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


def place_number(num: int):
    if st.session_state.status != "playing":
        return
    if st.session_state.selected is None:
        st.session_state.last_msg = "Clique ou toque em uma célula vazia primeiro."
        return

    r, c = st.session_state.selected
    if st.session_state.fixed[r][c]:
        st.session_state.last_msg = "Essa célula é fixa e não pode ser alterada."
        return

    if num == 0:
        st.session_state.board[r][c] = 0
        st.session_state.errors_map[r][c] = False
        st.session_state.last_msg = ""
        return

    if num == st.session_state.solution[r][c]:
        st.session_state.board[r][c] = num
        st.session_state.errors_map[r][c] = False
        st.session_state.last_msg = ""
        if check_victory():
            finish_victory()
    else:
        st.session_state.board[r][c] = num
        st.session_state.errors_map[r][c] = True
        st.session_state.errors += 1
        remaining = MAX_ERRORS - st.session_state.errors
        if st.session_state.errors >= MAX_ERRORS:
            st.session_state.status = "gameover"
            st.session_state.end_time = time.time()
            st.session_state.last_msg = ""
        else:
            st.session_state.last_msg = (
                f"Erro na célula ({r + 1}, {c + 1})! Número {num} incorreto. "
                f"Restam {remaining} erro(s)."
            )


def use_hint():
    if st.session_state.status != "playing":
        return
    if st.session_state.hints_left <= 0:
        st.session_state.last_msg = "Sem dicas restantes."
        return

    target = None
    if st.session_state.selected is not None:
        sr, sc = st.session_state.selected
        if (
            
