import json
import random
import time
import streamlit as st
import streamlit.components.v1 as components

# Opcional: disponível quando o ambiente local possui pygame-ce instalado
try:
    import pygame  # type: ignore  # noqa: F401
    PYGAME_CE_AVAILABLE = True
except ImportError:
    PYGAME_CE_AVAILABLE = False

st.set_page_config(
    page_title="Sudoku Rosa",
    page_icon="🌸",
    layout="centered",
    initial_sidebar_state="collapsed",
)

MAX_ERRORS = 3
MAX_HINTS = 3


def generate_full_board() -> list[list[int]]:
    """Gera um tabuleiro completo e válido de Sudoku 9x9 (1 a 9)."""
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


def is_valid_placement(board: list[list[int]], row: int, col: int, val: int) -> bool:
    """Verifica linha, coluna e bloco 3x3."""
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


def box_filled_count(grid: list[list[int]], box_idx: int) -> int:
    """Conta quantas células não-zero existem em uma das 9 grades 3x3."""
    br, bc = 3 * (box_idx // 3), 3 * (box_idx % 3)
    count = 0
    for r in range(br, br + 3):
        for c in range(bc, bc + 3):
            if grid[r][c] != 0:
                count += 1
    return count


def create_puzzle(clues_target: int = 38) -> tuple[list[list[int]], list[list[int]]]:
    """
    Cria puzzle inicial e gabarito.
    Garante que algumas células venham preenchidas, mas NENHUMA grade 3x3 comece completa (< 9).
    """
    solution = generate_full_board()
    puzzle = [[0] * 9 for _ in range(9)]

    all_cells = [(r, c) for r in range(9) for c in range(9)]
    random.shuffle(all_cells)

    placed = 0
    for r, c in all_cells:
        if placed >= clues_target:
            break
        box_idx = 3 * (r // 3) + (c // 3)
        # Regra explícita: nenhuma grade 3x3 pode começar completa (máx 8 iniciais)
        if box_filled_count(puzzle, box_idx) < 8:
            puzzle[r][c] = solution[r][c]
            placed += 1

    # Garante ao menos 1 célula preenchida por grade 3x3 para facilitar o início
    for box_idx in range(9):
        if box_filled_count(puzzle, box_idx) == 0:
            br, bc = 3 * (box_idx // 3), 3 * (box_idx % 3)
            r, c = br + random.randrange(3), bc + random.randrange(3)
            puzzle[r][c] = solution[r][c]

    return puzzle, solution


def format_time(seconds: float | None) -> str:
    if seconds is None or seconds < 0:
        return "--:--"
    total = int(seconds)
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def init_state(reset_best: bool = False) -> None:
    if reset_best or "best_time" not in st.session_state:
        st.session_state.best_time = None

    
