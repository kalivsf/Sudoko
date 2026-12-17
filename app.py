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
    page_title="Sudoku Pro",
    page_icon="🧩",
    layout="centered",
    initial_sidebar_state="collapsed",
)

RECORD_FILE = "sudoku_record.json"
MAX_ERRORS = 3
MAX_HINTS = 3

# ==========================================
# ESTILO CSS (OTIMIZADO PARA MOUSE E MOBILE TOUCH)
# ==========================================
st.markdown(
    """
    <style>
        .main .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            max-width: 520px;
        }
        /* Cabeçalho de métricas */
        .metric-box {
            background-color: #f0f2f6;
            border-radius: 10px;
            padding: 8px 12px;
            text-align: center;
            border: 1px solid #d1d5db;
            margin-bottom: 10px;
        }
        .metric-label {
            font-size: 0.75rem;
            color: #4b5563;
            font-weight: 600;
            text-transform: uppercase;
        }
        .metric-value {
            font-size: 1.15rem;
            font-weight: 800;
            color: #111827;
        }
        /* Ajuste de botões para touch */
        div[data-testid="stButton"] > button {
            width: 100%;
            min-height: 44px;
            padding: 0px !important;
            font-size: 1.1rem !important;
            font-weight: 700 !important;
            border-radius: 6px !important;
            transition: transform 0.08s ease;
        }
        div[data-testid="stButton"] > button:active {
            transform: scale(0.95);
        }
        /* Espaçamento compacto do grid */
        div[data-testid="column"] {
            padding: 1.5px !important;
        }
        /* Destaque da grade 3x3 (separadores visuais) */
        .row-gap {
            height: 8px;
        }
        /* Mensagens de status */
        .error-cell-banner {
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #ef4444;
            border-radius: 8px;
            padding: 8px;
            text-align: center;
            font-weight: 600;
            margin: 8px 0;
        }
        .record-banner {
            background-color: #dcfce7;
            color: #166534;
            border: 2px solid #22c55e;
            border-radius: 10px;
            padding: 14px;
            text-align: center;
            font-size: 1.25rem;
            font-weight: 800;
            margin: 12px 0;
        }
        .gameover-banner {
            background-color: #fee2e2;
            color: #991b1b;
            border: 2px solid #ef4444;
            border-radius: 10px;
            padding: 14px;
            text-align: center;
            font-size: 1.25rem;
            font-weight: 800;
            margin: 12px 0;
        }
        .numpad-title {
            text-align: center;
            font-size: 0.9rem;
            font-weight: 600;
            color: #374151;
            margin-top: 12px;
            margin-bottom: 4px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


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
    total = int(seconds)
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
    """
    Gera um Sudoku 9x9 completo e remove células garantindo que
    NENHUMA das 9 grades (blocos 3x3) comece completa.
    """
    solution = [[0 for _ in range(9)] for _ in range(9)]
    solve_board(solution)
    puzzle = copy.deepcopy(solution)

    # Garante que nenhuma grade 3x3 comece completa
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
# INICIALIZAÇÃO E REINÍCIO DE ESTADO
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
    st.session_state.status = "playing"  # playing | won | gameover
    st.session_state.new_record = False
    st.session_state.last_msg = ""

    if "best_time" not in st.session_state:
        st.session_state.best_time = load_record()


if "board" not in st.session_state:
    init_game()


# ==========================================
# AÇÕES DO JOGO
# ==========================================
def select_cell(r, c):
    if st.session_state.status != "playing":
        return
    if not st.session_state.fixed[r][c]:
        st.session_state.selected = (r, c)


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
        st.session_state.last_msg = "Selecione uma célula vazia primeiro."
        return

    r, c = st.session_state.selected
    if st.session_state.fixed[r][c]:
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
                f"Erro! O número {num} não cabe nesta célula. "
                f"Restam {remaining} erro(s)."
            )


def use_hint():
    if st.session_state.status != "playing":
        return
    if st.session_state.hints_left <= 0:
        st.session_state.last_msg = "Você não tem mais dicas disponíveis."
        return

    # Prioriza a célula selecionada se estiver vazia/errada
    target = None
    if st.session_state.selected is not None:
        sr, sc = st.session_state.selected
        if (
            not st.session_state.fixed[sr][sc]
            and st.session_state.board[sr][sc] != st.session_state.solution[sr][sc]
        ):
            target = (sr, sc)

    # Se não houver célula selecionada válida, escolhe uma aleatória vazia/errada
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
    st.session_state.selected = None
    st.session_state.last_msg = f"Dica aplicada na linha {r + 1}, coluna {c + 1}."

    if check_victory():
        finish_victory()


# ==========================================
# INTERFACE PRINCIPAL
# ==========================================
st.markdown(
    "<h2 style='text-align: center; margin-bottom: 0.2rem;'>🧩 Sudoku</h2>",
    unsafe_allow_html=True,
)
st.markdown(
    "<p style='text-align: center; color: #6b7280; font-size: 0.85rem; margin-top: 0;'>"
    "Toque ou clique em uma célula vazia e escolha o número (1 a 9).</p>",
    unsafe_allow_html=True,
)

# Painel de métricas
elapsed_now = (
    st.session_state.end_time - st.session_state.start_time
    if st.session_state.end_time is not None
    else time.time() - st.session_state.start_time
)
errors_left = max(0, MAX_ERRORS - st.session_state.errors)

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown(
        f"<div class='metric-box'><div class='metric-label'>Tempo</div>"
        f"<div class='metric-value'>{format_time(elapsed_now)}</div></div>",
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        f"<div class='metric-box'><div class='metric-label'>Recorde</div>"
        f"<div class='metric-value'>{format_time(st.session_state.best_time)}</div></div>",
        unsafe_allow_html=True,
    )
with m3:
    st.markdown(
        f"<div class='metric-box'><div class='metric-label'>Erros Rest.</div>"
        f"<div class='metric-value' style='color: {'#dc2626' if errors_left <= 1 else '#111827'};'>"
        f"{errors_left}/{MAX_ERRORS}</div></div>",
        unsafe_allow_html=True,
    )
with m4:
    st.markdown(
        f"<div class='metric-box'><div class='metric-label'>Dicas</div>"
        f"<div class='metric-value'>{st.session_state.hints_left}/{MAX_HINTS}</div></div>",
        unsafe_allow_html=True,
    )

# Banners de Fim de Jogo / Novo Recorde
if st.session_state.status == "gameover":
    st.markdown(
        "<div class='gameover-banner'>❌ Fim de jogo! Você ultrapassou o limite de 3 erros.</div>",
        unsafe_allow_html=True,
    )
elif st.session_state.status == "won":
    if st.session_state.new_record:
        st.markdown(
            f"<div class='record-banner'>🏆 Novo recorde! Tempo: {format_time(elapsed_now)}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='record-banner'>🎉 Parabéns! Você completou em {format_time(elapsed_now)}</div>",
            unsafe_allow_html=True,
        )
elif st.session_state.last_msg:
    if "Erro!" in st.session_state.last_msg:
        st.markdown(
            f"<div class='error-cell-banner'>{st.session_state.last_msg}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.info(st.session_state.last_msg)

# Renderização do Tabuleiro 9x9
for r in range(9):
    if r in (3, 6):
        st.markdown("<div class='row-gap'></div>", unsafe_allow_html=True)

    # Adiciona colunas espaçadoras finas para destacar as 9 grades 3x3
    cols = st.columns([1, 1, 1, 0.18, 1, 1, 1, 0.18, 1, 1, 1])
    col_indices = [0, 1, 2, 4, 5, 6, 8, 9, 10]

    for c in range(9):
        val = st.session_state.board[r][c]
        is_fixed = st.session_state.fixed[r][c]
        is_error = st.session_state.errors_map[r][c]
        is_selected = st.session_state.selected == (r, c)

        # Rótulo visual com destaque para erro (vermelho) e seleção
        if val == 0:
            label = " "
        elif is_error:
            label = f"🔴 {val}"
        elif is_selected:
            label = f"[{val}]"
        else:
            label = str(val)

        if is_selected and val == 0:
            label = "▪"

        with cols[col_indices[c]]:
            btn_type = "primary" if is_selected else "secondary"
            st.button(
                label,
                key=f"cell_{r}_{c}",
                type=btn_type,
                disabled=(is_fixed or st.session_state.status != "playing"),
                on_click=select_cell,
                args=(r, c),
            )

# Teclado numérico touch-friendly (1 a 9 + Limpar)
st.markdown("<div class='numpad-title'>Teclado Numérico</div>", unsafe_allow_html=True)
n_cols1 = st.columns(5)
for i, num in enumerate(range(1, 6)):
    with n_cols1[i]:
        st.button(
            str(num),
            key=f"num_{num}",
            disabled=(st.session_state.status != "playing"),
            on_click=place_number,
            args=(num,),
        )

n_cols2 = st.columns(5)
for i, num in enumerate(range(6, 10)):
    with n_cols2[i]:
        st.button(
            str(num),
            key=f"num_{num}",
            disabled=(st.session_state.status != "playing"),
            on_click=place_number,
            args=(num,),
        )
with n_cols2[4]:
    st.button(
        "⌫",
        key="num_clear",
        help="Apagar célula selecionada",
        disabled=(st.session_state.status != "playing"),
        on_click=place_number,
        args=(0,),
    )

# Controles inferiores: Dica e Reiniciar
st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
c_hint, c_reset = st.columns(2)
with c_hint:
    st.button(
        f"💡 Dica ({st.session_state.hints_left})",
        key="btn_hint",
        disabled=(
            st.session_state.status != "playing"
            or st.session_state.hints_left <= 0
        ),
        on_click=use_hint,
    )
with c_reset:
    st.button(
        "🔄 Reiniciar Jogo",
        key="btn_reset",
        type="primary",
        on_click=init_game,
    )
