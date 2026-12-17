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
        is_editable = not st.session_state.fixed[sr][sc]
        is_wrong = st.session_state.board[sr][sc] != st.session_state.solution[sr][sc]
        if is_editable and is_wrong:
            target = (sr, sc)

    if target is None:
        candidates = [
            (r, c)
            for r in range(9)
            for c in range(9)
            if (not st.session_state.fixed[r][c]) and (
                st.session_state.board[r][c] != st.session_state.solution[r][c]
            )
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


css_lines = [
    "<style>",
    f".stApp {{ background-color: {t['bg']}; color: {t['text']}; }}",
    ".main .block-container { padding-top: 1.1rem; padding-bottom: 2rem; max-width: 500px; }",
    f".header-wrap {{ background-color: {t['card']}; border: 1px solid {t['border_card']}; border-radius: 12px; padding: 10px 14px; margin-bottom: 10px; }}",
    f".game-title {{ font-size: 1.4rem; font-weight: 800; color: {t['text']}; margin: 0; line-height: 1.2; }}",
    f".game-sub {{ font-size: 0.8rem; color: {t['muted']}; margin: 2px 0 0 0; }}",
    f".stat-box {{ background-color: {t['card']}; border: 1px solid {t['border_card']}; border-radius: 10px; padding: 7px 6px; text-align: center; }}",
    f".stat-label {{ font-size: 0.68rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: {t['muted']}; }}",
    f".stat-val {{ font-size: 1.05rem; font-weight: 800; color: {t['text']}; margin-top: 2px; }}",
    f".board-frame {{ background-color: {t['grid_outer']}; padding: 4px; border-radius: 10px; margin: 10px 0 12px 0; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.14); }}",
    ".board-row-gap { height: 5px; }",
    f"div[data-testid='stButton'] > button {{ width: 100%; min-height: 44px; padding: 2px 4px !important; font-size: 1rem !important; font-weight: 700 !important; border-radius: 8px !important; background-color: {t['btn_bg']} !important; color: {t['text']} !important; border: 1px solid {t['border_card']} !important; }}",
    f"div[data-testid='stButton'] > button:hover {{ background-color: {t['btn_hover']} !important; }}",
    f"div[data-testid='stButton'] > button[kind='primary'] {{ background-color: {t['accent']} !important; color: {t['accent_text']} !important; border-color: {t['accent']} !important; }}",
    "div[data-testid='stHorizontalBlock'].sudoku-row { gap: 2px !important; margin-bottom: 2px !important; }",
    "div[data-testid='stHorizontalBlock'].sudoku-row div[data-testid='column'] { padding: 0px !important; }",
    "div[data-testid='stHorizontalBlock'].sudoku-row div[data-testid='column']:nth-child(3), div[data-testid='stHorizontalBlock'].sudoku-row div[data-testid='column']:nth-child(6) { margin-right: 5px !important; }",
    "div[data-testid='stHorizontalBlock'].sudoku-row button { aspect-ratio: 1 / 1 !important; min-height: 36px !important; height: 100% !important; padding: 0px !important; border-radius: 4px !important; font-size: clamp(0.95rem, 3.6vw, 1.3rem) !important; }",
    "div[data-testid='stColumn'] { padding: 2px !important; }",
    f".banner-ok {{ background-color: {t['banner_ok_bg']}; color: {t['banner_ok_text']}; border: 1px solid {t['banner_ok_text']}; border-radius: 10px; padding: 12px; text-align: center; font-weight: 800; margin: 10px 0; }}",
    f".banner-err {{ background-color: {t['banner_err_bg']}; color: {t['banner_err_text']}; border: 1px solid {t['banner_err_text']}; border-radius: 10px; padding: 12px; text-align: center; font-weight: 800; margin: 10px 0; }}",
    f".section-caption {{ font-size: 0.82rem; font-weight: 700; color: {t['muted']}; margin: 6px 0 4px 0; text-align: center; }}",
    "</style>",
]
st.markdown("\n".join(css_lines), unsafe_allow_html=True)

h_left, h_right = st.columns([2.2, 1.3])
with h_left:
    st.markdown(
        "<div class='header-wrap'><div class='game-title'>🧩 Sudoku</div>"
        "<div class='game-sub'>Clique ou toque na célula e escolha o número abaixo</div></div>",
        unsafe_allow_html=True,
    )
with h_right:
    st.selectbox(
        "Tema",
        options=["Claro", "Escuro"],
        key="theme_select",
        label_visibility="collapsed",
    )


@st.fragment(run_every=1)
def live_metrics_bar():
    cur_theme = THEMES[st.session_state.theme_select]
    if st.session_state.end_time is not None:
        elapsed = st.session_state.end_time - st.session_state.start_time
    else:
        elapsed = time.time() - st.session_state.start_time

    errors_left = max(0, MAX_ERRORS - st.session_state.errors)
    err_color = cur_theme["error_text"] if errors_left <= 1 else cur_theme["text"]

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Tempo</div><div class='stat-val'>{format_time(elapsed)}</div></div>",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Recorde</div><div class='stat-val'>{format_time(st.session_state.best_time)}</div></div>",
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Erros Rest.</div><div class='stat-val' style='color:{err_color};'>{errors_left}/{MAX_ERRORS}</div></div>",
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Dicas</div><div class='stat-val'>{st.session_state.hints_left}/{MAX_HINTS}</div></div>",
            unsafe_allow_html=True,
        )


live_metrics_bar()

final_elapsed = (
    st.session_state.end_time - st.session_state.start_time
    if st.session_state.end_time is not None
    else time.time() - st.session_state.start_time
)

if st.session_state.status == "gameover":
    st.markdown(
        "<div class='banner-err'>❌ Fim de jogo! Você atingiu o limite de 3 erros.</div>",
        unsafe_allow_html=True,
    )
elif st.session_state.status == "won":
    if st.session_state.new_record:
        st.markdown(
            f"<div class='banner-ok'>🏆 Novo recorde! Concluído em {format_time(final_elapsed)}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='banner-ok'>🎉 Parabéns! Concluído em {format_time(final_elapsed)}</div>",
            unsafe_allow_html=True,
        )
elif st.session_state.last_msg:
    if "Erro" in st.session_state.last_msg:
        st.markdown(
            f"<div class='banner-err'>{st.session_state.last_msg}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.info(st.session_state.last_msg)

st.markdown("<div class='board-frame'>", unsafe_allow_html=True)
for r in range(9):
    if r in (3, 6):
        st.markdown("<div class='board-row-gap'></div>", unsafe_allow_html=True)

    row_cols = st.columns(9)
    for c in range(9):
        val = st.session_state.board[r][c]
        is_fixed = st.session_state.fixed[r][c]
        is_error = st.session_state.errors_map[r][c]
        is_selected = st.session_state.selected == (r, c)

        if val == 0:
            label = "•" if is_selected else " "
        elif is_error:
            label = f"🔴{val}"
        else:
            label = str(val)

        with row_cols[c]:
            st.button(
                label,
                key=f"cell_{r}_{c}",
                type="primary" if is_selected else "secondary",
                disabled=(is_fixed or st.session_state.status != "playing"),
                on_click=select_cell,
                args=(r, c),
            )
st.markdown("</div>", unsafe_allow_html=True)

sel_text = (
    f"Célula ativa: Linha {st.session_state.selected[0] + 1}, Coluna {st.session_state.selected[1] + 1}"
    if st.session_state.selected
    else "Nenhuma célula vazia selecionada"
)
st.markdown(f"<div class='section-caption'>{sel_text}</div>", unsafe_allow_html=True)

bar_cols = st.columns(10)
for n in range(1, 10):
    with bar_cols[n - 1]:
        st.button(
            str(n),
            key=f"bar_num_{n}",
            disabled=(st.session_state.status != "playing"),
            on_click=place_number,
            args=(n,),
        )
with bar_cols[9]:
    st.button(
        "⌫",
        key="bar_clear",
        help="Limpar célula selecionada",
        disabled=(st.session_state.status != "playing"),
        on_click=place_number,
        args=(0,),
    )

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
a1, a2 = st.columns(2)
with a1:
    st.button(
        f"💡 Dica ({st.session_state.hints_left})",
        key="btn_hint_main",
        disabled=(
            st.session_state.status != "playing"
            or st.session_state.hints_left <= 0
        ),
        on_click=use_hint,
    )
with a2:
    st.button(
        "🔄 Reiniciar Jogo",
        key="btn_reset_main",
        type="primary",
        on_click=init_game,
    )
