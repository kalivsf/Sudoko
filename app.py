import copy
import json
import os
import random
import time
import streamlit as st

# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================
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
        "grid_inner": "#94a3b8",
        "cell_bg": "#ffffff",
        "fixed_bg": "#e2e8f0",
        "fixed_text": "#0f172a",
        "player_text": "#1d4ed8",
        "selected_bg": "#bfdbfe",
        "selected_border": "#2563eb",
        "error_bg": "#fee2e2",
        "error_text": "#b91c1c",
        "error_border": "#dc2626",
        "btn_bg": "#ffffff",
        "btn_hover": "#f1f5f9",
        "accent": "#2563eb",
        "accent_text": "#ffffff",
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
        "grid_inner": "#475569",
        "cell_bg": "#0f172a",
        "fixed_bg": "#1e293b",
        "fixed_text": "#f8fafc",
        "player_text": "#60a5fa",
        "selected_bg": "#1e3a8a",
        "selected_border": "#93c5fd",
        "error_bg": "#450a0a",
        "error_text": "#fca5a5",
        "error_border": "#ef4444",
        "btn_bg": "#1e293b",
        "btn_hover": "#334155",
        "accent": "#3b82f6",
        "accent_text": "#ffffff",
        "banner_ok_bg": "#052e16",
        "banner_ok_text": "#86efac",
        "banner_err_bg": "#450a0a",
        "banner_err_text": "#fca5a5",
    },
}


# ==========================================
# PERSISTÊNCIA DE RECORDE
# ==========================================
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


# ==========================================
# GERADOR DE SUDOKU VÁLIDO
# ==========================================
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
    """Gera um Sudoku 9x9 válido garantindo que nenhuma grade 3x3 comece completa."""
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


# ==========================================
# INICIALIZAÇÃO E ESTADO
# ==========================================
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


# ==========================================
# AÇÕES DO JOGO
# ==========================================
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
            not st.session_state.fixed[sr][sc]
            and st.session_state.board[sr][sc] != st.session_state.solution[sr][sc]
        ):
            target = (sr, sc)

    if target is None:
        candidates = [
            (r, c)
            for r in range(9)
            for c in range(9)
            if not st.session_state.fixed[r][c]
            and st.session_state.board[r][c] != st.session_state.solution[r][c]
        ]
        if not candidates:
            return
        target = random.choice(candidates)

    r, c = target
    st.session_state.board[r][c] = st.session_state.solution[r][c]
    st.session_state.errors_map[r][c] = False
    st.session_state.fixed[r][c] = True
    st.session_state.hints_left -= 1
    st.session_state.selected = (r, c)
    st.session_state.last_msg = f"Dica aplicada em Linha {r + 1}, Coluna {c + 1}."

    if check_victory():
        finish_victory()


# ==========================================
# CSS TEMÁTICO (CLARO / ESCURO + TOUCH)
# ==========================================
css_template = """
<style>
    .stApp {
        background-color: __BG__;
        color: __TEXT__;
    }
    .main .block-container {
        padding-top: 1.1rem;
        padding-bottom: 2rem;
        max-width: 500px;
    }
    .header-wrap {
        background-color: __CARD__;
        border: 1px solid __BORDER_CARD__;
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }
    .game-title {
        font-size: 1.4rem;
        font-weight: 800;
        color: __TEXT__;
        margin: 0;
        line-height: 1.2;
    }
    .game-sub {
        font-size: 0.8rem;
        color: __MUTED__;
        margin: 2px 0 0 0;
    }
    .stat-box {
        background-color: __CARD__;
        border: 1px solid __BORDER_CARD__;
        border-radius: 10px;
        padding: 7px 6px;
        text-align: center;
    }
    .stat-label {
        font-size: 0.68rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: __MUTED__;
    }
    .stat-val {
        font-size: 1.05rem;
        font-weight: 800;
        color: __TEXT__;
        margin-top: 2px;
    }
    .board-frame {
        background-color: __GRID_OUTER__;
        padding: 4px;
        border-radius: 10px;
        margin: 10px 0 12px 0;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.14);
    }
    .board-row-gap {
        height: 5px;
    }
    div[data-testid="stButton"] > button {
        width: 100%;
        min-height: 44px;
        padding: 2px 4px !important;
        font-size: 1rem !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
        background-color: __BTN_BG__ !important;
        color: __TEXT__ !important;
