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
            max-width: 520px;
            padding-top: 1.1rem;
            padding-bottom: 2rem;
        }
        .rosa-banner {
            background-color: #ffffff;
            border: 2px solid #f472b6;
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 12px;
            text-align: center;
            box-shadow: 0 3px 10px rgba(219, 39, 119, 0.08);
        }
        .rosa-banner h1 {
            color: #831843;
            font-size: 1.5rem;
            font-weight: 800;
            margin: 0;
        }
        .rosa-banner p {
            color: #9d174d;
            font-size: 0.85rem;
            margin: 4px 0 0 0;
        }
        .rosa-stat {
            background-color: #ffffff;
            border: 1.5px solid #f472b6;
            border-radius: 12px;
            padding: 8px 6px;
            text-align: center;
        }
        .rosa-stat-lbl {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            color: #9d174d;
            letter-spacing: 0.04em;
        }
        .rosa-stat-num {
            font-size: 1.1rem;
            font-weight: 800;
            color: #4a0e2e;
            margin-top: 2px;
        }
        .rosa-alert-err {
            background-color: #ffe4e6;
            border: 2px solid #e11d48;
            color: #9f1239;
            border-radius: 12px;
            padding: 10px 14px;
            font-weight: 700;
            text-align: center;
            margin: 10px 0;
        }
        .rosa-alert-ok {
            background-color: #fce7f3;
            border: 2px solid #db2777;
            color: #831843;
            border-radius: 12px;
            padding: 12px 14px;
            font-weight: 800;
            text-align: center;
            margin: 10px 0;
        }
        .rosa-label {
            text-align: center;
            font-size: 0.85rem;
            font-weight: 700;
            color: #831843;
            margin: 10px 0 6px 0;
        }
        div[data-testid="stButton"] > button {
            width: 100%;
            min-height: 44px;
            font-weight: 700;
            font-size: 1rem;
            border-radius: 9px;
            border: 1.5px solid #f472b6;
            background-color: #ffe4ef;
            color: #4a0e2e;
            transition: all 0.1s ease;
        }
        div[data-testid="stButton"] > button:hover:not(:disabled) {
            background-color: #fbcfe8;
            border-color: #db2777;
        }
        div[data-testid="stButton"] > button[kind="primary"] {
            background-color: #db2777;
            color: #ffffff;
            border-color: #be185d;
        }
        div[data-testid="stButton"] > button[kind="primary"]:hover:not(:disabled) {
            background-color: #be185d;
        }
        div[data-testid="stColumn"] {
            padding: 2px !important;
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
                best = data.get("best_time")
                if isinstance(best, (int, float)) and best > 0:
                    return float(best)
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
        st.session_state.message = "Clique ou toque em uma célula vazia antes de escolher um número."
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
        else:
            st.session_state.message = (
                f"Erro na célula ({r + 1}, {c + 1})! Restam {restantes} erro(s)."
            )


def apply_hint():
    if st.session_state.status != "playing":
        return
    if st.session_state.hints_left <= 0:
        st.session_state.message = "Você já usou todas as 3 dicas."
        return

    target = None
    if st.session_state.selected is not None:
        sr, sc = st.session_state.selected
        if (not st.session_state.fixed[sr][sc]) and (
            st.session_state.board[sr][sc] != st.session_state.solution[sr][sc]
        ):
            target = (sr, sc)

    if target is None:
        empty_or_wrong = [
            (r, c)
            for r in range(9)
            for c in range(9)
            if (not st.session_state.fixed[r][c])
            and (st.session_state.board[r][c] != st.session_state.solution[r][c])
        ]
        if not empty_or_wrong:
            return
        target = random.choice(empty_or_wrong)

    r, c = target
    st.session_state.board[r][c] = st.session_state.solution[r][c]
    st.session_state.error_cells[r][c] = False
    st.session_state.fixed[r][c] = True
    st.session_state.hints_left -= 1
    st.session_state.selected = (r, c)
    st.session_state.message = f"Dica aplicada em Linha {r + 1}, Coluna {c + 1}."

    if is_board_solved():
        handle_win()


st.markdown(
    """
    <div class="rosa-banner">
        <h1>🌸 Sudoku Rosa</h1>
        <p>9 grades de 3×3 • Toque ou clique na célula e escolha de 1 a 9 abaixo</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.session_state.end_time is not None:
    elapsed_sec = st.session_state.end_time - st.session_state.start_time
else:
    elapsed_sec = time.time() - st.session_state.start_time

errors_remaining = max(0, MAX_ERRORS - st.session_state.errors)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"<div class='rosa-stat'><div class='rosa-stat-lbl'>Tempo</div><div class='rosa-stat-num'>{format_time(elapsed_sec)}</div></div>",
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"<div class='rosa-stat'><div class='rosa-stat-lbl'>Recorde</div><div class='rosa-stat-num'>{format_time(st.session_state.best_time)}</div></div>",
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"<div class='rosa-stat'><div class='rosa-stat-lbl'>Erros Rest.</div><div class='rosa-stat-num'>{errors_remaining}/{MAX_ERRORS}</div></div>",
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"<div class='rosa-stat'><div class='rosa-stat-lbl'>Dicas</div><div class='rosa-stat-num'>{st.session_state.hints_left}/{MAX_HINTS}</div></div>",
        unsafe_allow_html=True,
    )

if st.session_state.status == "gameover":
    st.markdown(
        "<div class='rosa-alert-err'>❌ Fim de jogo! Você atingiu o limite de 3 erros.</div>",
        unsafe_allow_html=True,
    )
elif st.session_state.status == "won":
    if st.session_state.new_record:
        st.markdown(
            f"<div class='rosa-alert-ok'>🏆 Novo recorde! Tempo: {format_time(elapsed_sec)}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='rosa-alert-ok'>🎉 Sudoku completo! Tempo: {format_time(elapsed_sec)}</div>",
            unsafe_allow_html=True,
        )
elif st.session_state.message:
    if st.session_state.message.startswith("Erro"):
        st.markdown(
            f"<div class='rosa-alert-err'>{st.session_state.message}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.info(st.session_state.message)

st.write("")

for r in range(9):
    if r in (3, 6):
        st.write("")
    grid_cols = st.columns([1, 1, 1, 0.25, 1, 1, 1, 0.25, 1, 1, 1])
    col_map = [0, 1, 2, 4, 5, 6, 8, 9, 10]

    for c in range(9):
        val = st.session_state.board[r][c]
        fixed = st.session_state.fixed[r][c]
        err = st.session_state.error_cells[r][c]
        sel = st.session_state.selected == (r, c)

        if val == 0:
            txt = "🌸" if sel else "·"
        elif err:
            txt = f"🔴 {val}"
        elif sel:
            txt = f"[{val}]"
        else:
            txt = str(val)

        with grid_cols[col_map[c]]:
            st.button(
                txt,
                key=f"cell_{r}_{c}",
                type="primary" if sel else "secondary",
                disabled=(fixed or st.session_state.status != "playing"),
                on_click=select_cell,
                args=(r, c),
            )

st.markdown(
    "<div class='rosa-label'>Escolha um número (1 a 9) ou apagar (⌫) na barra abaixo:</div>",
    unsafe_allow_html=True,
)
bar = st.columns(10)
for n in range(1, 10):
    with bar[n - 1]:
        st.button(
            str(n),
            key=f"num_{n}",
            disabled=(st.session_state.status != "playing"),
            on_click=put_number,
            args=(n,),
        )
with bar[9]:
    st.button(
        "⌫",
        key="num_clear",
        disabled=(st.session_state.status != "playing"),
        on_click=put_number,
        args=(0,),
    )

st.write("")
b_hint, b_reset = st.columns(2)
with b_hint:
    st.button(
        f"💡 Dica ({st.session_state.hints_left})",
        key="btn_hint",
        disabled=(st.session_state.status != "playing" or st.session_state.hints_left <= 0),
        on_click=apply_hint,
    )
with b_reset:
    st.button(
        "🔄 Reiniciar",
        key="btn_reset",
        type="primary",
        on_click=init_game,
    )
