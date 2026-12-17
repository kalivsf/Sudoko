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
        "selected_bg": "#dbeafe",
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
        "selected_bg": "#1d4ed8",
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


if "theme_name" not in st.session_state:
    st.session_state.theme_name = "Claro"

if "board" not in st.session_state:
    init_game()

# Captura clique ou toque direto em uma célula via query_params (?cell=r_c)
if "cell" in st.query_params:
    raw_cell = st.query_params["cell"]
    st.query_params.clear()
    try:
        r_str, c_str = raw_cell.split("_")
        r_idx, c_idx = int(r_str), int(c_str)
        if (
            st.session_state.status == "playing"
            and 0 <= r_idx < 9
            and 0 <= c_idx < 9
            and not st.session_state.fixed[r_idx][c_idx]
        ):
            st.session_state.selected = (r_idx, c_idx)
            st.session_state.last_msg = ""
    except ValueError:
        pass

t = THEMES[st.session_state.theme_name]


# ==========================================
# CSS TEMÁTICO (CLARO / ESCURO + TOUCH)
# ==========================================
st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: {t["bg"]};
            color: {t["text"]};
        }}
        .main .block-container {{
            padding-top: 1.1rem;
            padding-bottom: 2rem;
            max-width: 500px;
        }}
        .header-wrap {{
            background-color: {t["card"]};
            border: 1px solid {t["border_card"]};
            border-radius: 12px;
            padding: 10px 14px;
            margin-bottom: 10px;
        }}
        .game-title {{
            font-size: 1.4rem;
            font-weight: 800;
            color: {t["text"]};
            margin: 0;
            line-height: 1.2;
        }}
        .game-sub {{
            font-size: 0.8rem;
            color: {t["muted"]};
            margin: 2px 0 0 0;
        }}
        .stat-box {{
            background-color: {t["card"]};
            border: 1px solid {t["border_card"]};
            border-radius: 10px;
            padding: 7px 6px;
            text-align: center;
        }}
        .stat-label {{
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {t["muted"]};
        }}
        .stat-val {{
            font-size: 1.05rem;
            font-weight: 800;
            color: {t["text"]};
            margin-top: 2px;
        }}
        .board-shell {{
            background-color: {t["grid_outer"]};
            padding: 4px;
            border-radius: 10px;
            margin: 10px 0 12px 0;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.14);
        }}
        .board-grid {{
            display: grid;
            grid-template-columns: repeat(9, 1fr);
            background-color: {t["grid_inner"]};
            gap: 1px;
            border: 2px solid {t["grid_outer"]};
        }}
        .cell-link {{
            text-decoration: none !important;
            display: block;
            width: 100%;
            height: 100%;
        }}
        .cell-box {{
            aspect-ratio: 1 / 1;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: clamp(1rem, 3.8vw, 1.35rem);
            user-select: none;
            background-color: {t["cell_bg"]};
            color: {t["player_text"]};
            font-weight: 600;
            cursor: pointer;
        }}
        .cell-box:hover {{
            filter: brightness(0.95);
        }}
        .cell-fixed {{
            background-color: {t["fixed_bg"]};
            color: {t["fixed_text"]};
            font-weight: 800;
            cursor: default;
        }}
        .cell-selected {{
            background-color: {t["selected_bg"]} !important;
            outline: 2px solid {t["selected_border"]};
            outline-offset: -2px;
            z-index: 2;
        }}
        .cell-error {{
            background-color: {t["error_bg"]} !important;
            color: {t["error_text"]} !important;
            outline: 2px solid {t["error_border"]};
            outline-offset: -2px;
            font-weight: 800;
            z-index: 3;
        }}
        .b-right-thick {{
            border-right: 3px solid {t["grid_outer"]} !important;
        }}
        .b-bottom-thick {{
            border-bottom: 3px solid {t["grid_outer"]} !important;
        }}
        /* Barra única numérica logo abaixo do tabuleiro */
        div[data-testid="stButton"] > button {{
            width: 100%;
            min-height: 44px;
            padding: 2px 4px !important;
            font-size: 1rem !important;
            font-weight: 700 !important;
            border-radius: 8px !important;
            background-color: {t["btn_bg"]} !important;
            color: {t["text"]} !important;
            border: 1px solid {t["border_card"]} !important;
        }}
        div[data-testid="stButton"] > button:hover {{
            background-color: {t["btn_hover"]} !important;
        }}
        div[data-testid="stButton"] > button[kind="primary"] {{
            background-color: {t["accent"]} !important;
            color: {t["accent_text"]} !important;
            border-color: {t["accent"]} !important;
        }}
        div[data-testid="column"] {{
            padding: 2px !important;
        }}
        .banner-ok {{
            background-color: {t["banner_ok_bg"]};
            color: {t["banner_ok_text"]};
            border: 1px solid {t["banner_ok_text"]};
            border-radius: 10px;
            padding: 12px;
            text-align: center;
            font-weight: 800;
            margin: 10px 0;
        }}
        .banner-err {{
            background-color: {t["banner_err_bg"]};
            color: {t["banner_err_text"]};
            border: 1px solid {t["banner_err_text"]};
            border-radius: 10px;
            padding: 12px;
            text-align: center;
            font-weight: 800;
            margin: 10px 0;
        }}
        .section-caption {{
            font-size: 0.82rem;
            font-weight: 700;
            color: {t["muted"]};
            margin: 6px 0 4px 0;
            text-align: center;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# AÇÕES DO JOGO
# ==========================================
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
# CABEÇALHO + SELETOR DE TEMA
# ==========================================
h_left, h_right = st.columns([2.2, 1.3])
with h_left:
    st.markdown(
        "<div class='header-wrap'>"
        "<div class='game-title'>🧩 Sudoku</div>"
        "<div class='game-sub'>Clique ou toque na célula e escolha o número abaixo</div>"
        "</div>",
        unsafe_allow_html=True,
    )
with h_right:
    chosen_theme = st.selectbox(
        "Tema",
        options=["Claro", "Escuro"],
        index=0 if st.session_state.theme_name == "Claro" else 1,
        label_visibility="collapsed",
    )
    if chosen_theme != st.session_state.theme_name:
        st.session_state.theme_name = chosen_theme
        st.rerun()


# ==========================================
# PAINEL EM TEMPO REAL (TEMPO A CADA 1s)
# ==========================================
@st.fragment(run_every=1)
def live_metrics_bar():
    cur_theme = THEMES[st.session_state.theme_name]
    if st.session_state.end_time is not None:
        elapsed = st.session_state.end_time - st.session_state.start_time
    else:
        elapsed = time.time() - st.session_state.start_time

    errors_left = max(0, MAX_ERRORS - st.session_state.errors)
    err_color = cur_theme["error_text"] if errors_left <= 1 else cur_theme["text"]

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Tempo</div>"
            f"<div class='stat-val'>{format_time(elapsed)}</div></div>",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Recorde</div>"
            f"<div class='stat-val'>{format_time(st.session_state.best_time)}</div></div>",
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Erros Rest.</div>"
            f"<div class='stat-val' style='color:{err_color};'>{errors_left}/{MAX_ERRORS}</div></div>",
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f"<div class='stat-box'><div class='stat-label'>Dicas</div>"
            f"<div class='stat-val'>{st.session_state.hints_left}/{MAX_HINTS}</div></div>",
            unsafe_allow_html=True,
        )


live_metrics_bar()

# ==========================================
# AVISOS DE STATUS / FIM DE JOGO / RECORDE
# ==========================================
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

# ==========================================
# TABULEIRO CLICÁVEL / TOUCH 9x9
# ==========================================
cells_html = []
for r in range(9):
    for c in range(9):
        val = st.session_state.board[r][c]
        is_fixed = st.session_state.fixed[r][c]
        is_error = st.session_state.errors_map[r][c]
        is_selected = st.session_state.selected == (r, c)

        classes = ["cell-box"]
        if is_fixed:
            classes.append("cell-fixed")
        if is_selected:
            classes.append("cell-selected")
        if is_error:
            classes.append("cell-error")
        if c in (2, 5):
            classes.append("b-right-thick")
        if r in (2, 5):
            classes.append("b-bottom-thick")

        display_char = str(val) if val != 0 else ("•" if is_selected else "&nbsp;")
        box_html = f"<div class='{' '.join(classes)}'>{display_char}</div>"

        if not is_fixed and st.session_state.status == "playing":
            cells_html.append(
                f"<a class='cell-link' href='?cell={r}_{c}' target='_self'>{box_html}</a>"
            )
        else:
            cells_html.append(box_html)

st.markdown(
    f"<div class='board-shell'><div class='board-grid'>{''.join(cells_html)}</div></div>",
    unsafe_allow_html=True,
)

# ==========================================
# BARRA ÚNICA DE NÚMEROS LOGO ABAIXO DO JOGO
# ==========================================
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

# ==========================================
# AÇÕES INFERIORES: DICA E REINICIAR
# ==========================================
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
