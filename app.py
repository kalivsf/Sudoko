import random
import time
import streamlit as st

st.set_page_config(
    page_title="Sudoku Rosa",
    page_icon="🌸",
    layout="centered",
    initial_sidebar_state="collapsed",
)

MAX_ERRORS = 3
MAX_HINTS = 3


def is_valid_placement(board: list[list[int]], row: int, col: int, val: int) -> bool:
    if any(board[row][c] == val for c in range(9)):
        return False
    if any(board[r][col] == val for r in range(9)):
        return False
    br, bc = 3 * (row // 3), 3 * (col // 3)
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if board[r][c] == val:
                return False
    return True


def generate_full_board() -> list[list[int]]:
    board = [[0] * 9 for _ in range(9)]
    nums = list(range(1, 10))

    def backtrack(idx: int = 0) -> bool:
        if idx == 81:
            return True
        r, c = divmod(idx, 9)
        candidates = nums[:]
        random.shuffle(candidates)
        for val in candidates:
            if is_valid_placement(board, r, c, val):
                board[r][c] = val
                if backtrack(idx + 1):
                    return True
                board[r][c] = 0
        return False

    backtrack()
    return board


def box_filled_count(grid: list[list[int]], box_idx: int) -> int:
    br, bc = 3 * (box_idx // 3), 3 * (box_idx % 3)
    return sum(1 for r in range(br, br + 3) for c in range(bc, bc + 3) if grid[r][c] != 0)


def create_puzzle(clues_target: int = 38) -> tuple[list[list[int]], list[list[int]]]:
    solution = generate_full_board()
    puzzle = [[0] * 9 for _ in range(9)]

    cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(cells)

    placed = 0
    for r, c in cells:
        if placed >= clues_target:
            break
        box_idx = 3 * (r // 3) + (c // 3)
        # Nenhuma grade 3x3 começa completa (máximo 8 pistas por bloco)
        if box_filled_count(puzzle, box_idx) < 8:
            puzzle[r][c] = solution[r][c]
            placed += 1

    for box_idx in range(9):
        if box_filled_count(puzzle, box_idx) == 0:
            br, bc = 3 * (box_idx // 3), 3 * (box_idx % 3)
            puzzle[br + random.randrange(3)][bc + random.randrange(3)] = solution[
                br + random.randrange(3)
            ][bc + random.randrange(3)]

    return puzzle, solution


def fmt_time(seconds: float | None) -> str:
    if seconds is None or seconds < 0:
        return "--:--"
    mins, secs = divmod(int(seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def init_game(reset_best: bool = False) -> None:
    if reset_best or "best_time" not in st.session_state:
        st.session_state.best_time = None

    puzzle, solution = create_puzzle()
    st.session_state.puzzle = puzzle
    st.session_state.solution = solution
    st.session_state.board = [row[:] for row in puzzle]
    st.session_state.error_cells: list[tuple[int, int]] = []
    st.session_state.selected: tuple[int, int] = (0, 0)
    st.session_state.errors = 0
    st.session_state.hints_left = MAX_HINTS
    st.session_state.start_time = time.time()
    st.session_state.final_time: float | None = None
    st.session_state.status = "playing"  # playing | gameover | victory
    st.session_state.new_record = False
    st.session_state.msg = ""


if "board" not in st.session_state:
    init_game()


def current_elapsed() -> float:
    if st.session_state.final_time is not None:
        return st.session_state.final_time
    return time.time() - st.session_state.start_time


def check_win() -> None:
    board = st.session_state.board
    sol = st.session_state.solution
    if all(board[r][c] == sol[r][c] for r in range(9) for c in range(9)):
        elapsed = time.time() - st.session_state.start_time
        st.session_state.final_time = elapsed
        st.session_state.status = "victory"
        if st.session_state.best_time is None or elapsed < st.session_state.best_time:
            st.session_state.best_time = elapsed
            st.session_state.new_record = True
        else:
            st.session_state.new_record = False


def place_number(num: int) -> None:
    if st.session_state.status != "playing":
        return
    r, c = st.session_state.selected
    if st.session_state.puzzle[r][c] != 0:
        st.session_state.msg = "Essa célula já veio preenchida e não pode ser alterada."
        return

    expected = st.session_state.solution[r][c]
    st.session_state.board[r][c] = num

    if num == expected:
        st.session_state.error_cells = [
            cell for cell in st.session_state.error_cells if cell != (r, c)
        ]
        st.session_state.msg = ""
        check_win()
    else:
        if (r, c) not in st.session_state.error_cells:
            st.session_state.error_cells.append((r, c))
        st.session_state.errors += 1
        restantes = MAX_ERRORS - st.session_state.errors
        if st.session_state.errors > MAX_ERRORS or restantes < 0:
            st.session_state.final_time = time.time() - st.session_state.start_time
            st.session_state.status = "gameover"
            st.session_state.msg = "Você ultrapassou o limite de 3 erros! Fim de jogo."
        else:
            st.session_state.msg = f"Valor incorreto! Erros restantes: {restantes}"


def apply_hint() -> None:
    if st.session_state.status != "playing" or st.session_state.hints_left <= 0:
        return
    r, c = st.session_state.selected
    if (
        st.session_state.puzzle[r][c] != 0
        or st.session_state.board[r][c] == st.session_state.solution[r][c]
    ):
        candidates = [
            (rr, cc)
            for rr in range(9)
            for cc in range(9)
            if st.session_state.puzzle[rr][cc] == 0
            and st.session_state.board[rr][cc] != st.session_state.solution[rr][cc]
        ]
        if not candidates:
            return
        r, c = random.choice(candidates)

    st.session_state.selected = (r, c)
    st.session_state.board[r][c] = st.session_state.solution[r][c]
    st.session_state.error_cells = [
        cell for cell in st.session_state.error_cells if cell != (r, c)
    ]
    st.session_state.hints_left -= 1
    st.session_state.msg = f"Dica aplicada na linha {r + 1}, coluna {c + 1}!"
    check_win()


st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #fff0f6 0%, #ffe3ec 100%);
            color: #4a0e2e;
        }
        .box-card {
            background: #ffffff;
            border: 2px solid #f783ac;
            border-radius: 12px;
            padding: 8px;
            text-align: center;
        }
        .box-title {
            font-size: 0.72rem;
            font-weight: 700;
            color: #a61e4d;
            text-transform: uppercase;
        }
        .box-value {
            font-size: 1.15rem;
            font-weight: 800;
            color: #4a0e2e;
        }
        .board-wrap {
            display: grid;
            grid-template-columns: repeat(9, 1fr);
            max-width: 420px;
            margin: 12px auto;
            border: 3px solid #a61e4d;
            border-radius: 10px;
            overflow: hidden;
            background: #fff5f8;
        }
        .cell-box {
            aspect-ratio: 1 / 1;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: clamp(0.95rem, 3.8vw, 1.35rem);
            font-weight: 700;
            border: 1px solid #f8bbd0;
            color: #862e9c;
        }
        .cell-fixed {
            background: #ffe3ec;
            color: #4a0e2e;
            font-weight: 800;
        }
        .cell-selected {
            background: #f783ac !important;
            color: #ffffff !important;
        }
        .cell-error {
            background: #ff4d4f !important;
            color: #ffffff !important;
        }
        .b-right { border-right: 3px solid #a61e4d !important; }
        .b-bottom { border-bottom: 3px solid #a61e4d !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("## 🌸 Sudoku Rosa")

c1, c2, c3, c4 = st.columns(4)
c1.markdown(
    f'<div class="box-card"><div class="box-title">Tempo</div><div class="box-value">{fmt_time(current_elapsed())}</div></div>',
    unsafe_allow_html=True,
)
c2.markdown(
    f'<div class="box-card"><div class="box-title">Recorde</div><div class="box-value">{fmt_time(st.session_state.best_time)}</div></div>',
    unsafe_allow_html=True,
)
c3.markdown(
    f'<div class="box-card"><div class="box-title">Erros Restantes</div><div class="box-value">{max(0, MAX_ERRORS - st.session_state.errors)}/{MAX_ERRORS}</div></div>',
    unsafe_allow_html=True,
)
c4.markdown(
    f'<div class="box-card"><div class="box-title">Dicas</div><div class="box-value">{st.session_state.hints_left}/{MAX_HINTS}</div></div>',
    unsafe_allow_html=True,
)

if st.session_state.status == "gameover":
    st.error(f"💔 FIM DE JOGO — Limite de {MAX_ERRORS} erros ultrapassado.")
    if st.button("🔄 Reiniciar", use_container_width=True):
        init_game(reset_best=False)
        st.rerun()
elif st.session_state.status == "victory":
    if st.session_state.new_record:
        st.success(f"🏆 NOVO RECORDE! Concluído em {fmt_time(st.session_state.final_time)}.")
    else:
        st.success(f"🎉 Parabéns! Concluído em {fmt_time(st.session_state.final_time)}.")
    if st.button("🌸 Jogar Novamente", use_container_width=True):
        init_game(reset_best=False)
        st.rerun()

if st.session_state.msg:
    st.info(st.session_state.msg)

# Renderização visual das 9 grades 3x3
sr, sc = st.session_state.selected
html_cells = ['<div class="board-wrap">']
for r in range(9):
    for c in range(9):
        val = st.session_state.board[r][c]
        classes = ["cell-box"]
        if st.session_state.puzzle[r][c] != 0:
            classes.append("cell-fixed")
        if (r, c) == (sr, sc):
            classes.append("cell-selected")
        if (r, c) in st.session_state.error_cells:
            classes.append("cell-error")
        if c in (2, 5):
            classes.append("b-right")
        if r in (2, 5):
            classes.append("b-bottom")
        txt = str(val) if val != 0 else ""
        html_cells.append(f'<div class="{" ".join(classes)}">{txt}</div>')
html_cells.append("</div>")
st.markdown("".join(html_cells), unsafe_allow_html=True)

# Seleção de Linha e Coluna (Mouse & Touch)
col_r, col_c = st.columns(2)
with col_r:
    new_r = st.selectbox(
        "Linha (1–9)",
        options=list(range(1, 10)),
        index=sr,
        key="sel_row",
        disabled=(st.session_state.status != "playing"),
    )
with col_c:
    new_c = st.selectbox(
        "Coluna (1–9)",
        options=list(range(1, 10)),
        index=sc,
        key="sel_col",
        disabled=(st.session_state.status != "playing"),
    )
st.session_state.selected = (new_r - 1, new_c - 1)

# Teclado numérico 1 a 9
num_cols = st.columns(9)
for n in range(1, 10):
    with num_cols[n - 1]:
        if st.button(
            str(n),
            key=f"num_{n}",
            use_container_width=True,
            disabled=(st.session_state.status != "playing"),
        ):
            place_number(n)
            st.rerun()

# Dica e Reiniciar
act1, act2 = st.columns(2)
with act1:
    if st.button(
        f"💡 Dica ({st.session_state.hints_left})",
        use_container_width=True,
        disabled=(st.session_state.status != "playing" or st.session_state.hints_left <= 0),
    ):
        apply_hint()
        st.rerun()
with act2:
    if st.button("🔄 Reiniciar Partida", use_container_width=True):
        init_game(reset_best=False)
        st.rerun()
