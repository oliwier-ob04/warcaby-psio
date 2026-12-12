#!/usr/bin/env python3
"""Warcaby klasyczne 8x8 sterowane tekstowo z wizualizacją w terminalu."""

from __future__ import annotations

import ctypes
import random
import re
import sys
from dataclasses import dataclass

BOARD_SIZE = 8
FILES = "abcdefgh"
ALL_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
COORD_LINE_RE = re.compile(r"\s*[a-hA-H][1-8](?:[\s,\-xX>]+[a-hA-H][1-8])*\s*")
COORD_TOKEN_RE = re.compile(r"[a-hA-H][1-8]")
MAX_QUIET_PLIES = 30

Pos = tuple[int, int]
Board = list[list[str | None]]


@dataclass(frozen=True)
class Move:
    path: tuple[Pos, ...]
    captured: tuple[Pos, ...]

    def notation(self) -> str:
        sep = "x" if self.captured else "-"
        return sep.join(pos_to_str(p) for p in self.path)


@dataclass
class Snapshot:
    board: Board
    turn: str
    last_move: Move | None
    log: list[str]
    quiet_plies: int


class Palette:
    def __init__(self, use_color: bool, ascii_mode: bool) -> None:
        self.use_color = use_color
        self.ascii_mode = ascii_mode
        if use_color:
            _enable_windows_ansi()

    def wrap(self, text: str, code: str) -> str:
        if not self.use_color or not code:
            return text
        return f"\033[{code}m{text}\033[0m"

    def piece_glyph(self, piece: str) -> str:
        if self.ascii_mode:
            return piece
        return "◆" if piece.isupper() else "●"


def _enable_windows_ansi() -> None:
    if sys.platform != "win32":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except OSError:
        pass


def in_bounds(r: int, c: int) -> bool:
    return 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE


def pos_to_str(pos: Pos) -> str:
    r, c = pos
    return f"{FILES[c]}{BOARD_SIZE - r}"


def parse_coords(text: str) -> list[Pos] | None:
    if not COORD_LINE_RE.fullmatch(text):
        return None
    coords: list[Pos] = []
    for tok in COORD_TOKEN_RE.findall(text):
        c = FILES.index(tok[0].lower())
        r = BOARD_SIZE - int(tok[1])
        coords.append((r, c))
    return coords


def create_initial_board() -> Board:
    board: Board = [[None] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if (r + c) % 2 == 1:
                if r < 3:
                    board[r][c] = "c"
                elif r >= BOARD_SIZE - 3:
                    board[r][c] = "b"
    return board


def clone_board(board: Board) -> Board:
    return [row[:] for row in board]


def _find_captures(
    board: Board,
    r: int,
    c: int,
    piece: str,
    captured: tuple[Pos, ...],
) -> list[tuple[list[Pos], tuple[Pos, ...]]]:
    player = piece.lower()
    is_king = piece.isupper()
    results: list[tuple[list[Pos], tuple[Pos, ...]]] = []

    for dr, dc in ALL_DIRS:
        landings: list[tuple[int, int, Pos]] = []
        if not is_king:
            er, ec = r + dr, c + dc
            lr, lc = r + 2 * dr, c + 2 * dc
            if in_bounds(lr, lc):
                target = board[er][ec]
                if (
                    target is not None
                    and target.lower() != player
                    and (er, ec) not in captured
                    and board[lr][lc] is None
                ):
                    landings.append((lr, lc, (er, ec)))
        else:
            cr, cc = r + dr, c + dc
            enemy_pos: Pos | None = None
            while in_bounds(cr, cc):
                cell = board[cr][cc]
                if enemy_pos is None:
                    if cell is None:
                        cr += dr
                        cc += dc
                        continue
                    if cell.lower() == player or (cr, cc) in captured:
                        break
                    enemy_pos = (cr, cc)
                else:
                    if cell is not None:
                        break
                    landings.append((cr, cc, enemy_pos))
                cr += dr
                cc += dc

        for lr, lc, ep in landings:
            next_board = clone_board(board)
            next_board[r][c] = None
            next_board[lr][lc] = piece
            new_captured = captured + (ep,)
            tails = _find_captures(next_board, lr, lc, piece, new_captured)
            if tails:
                for tail_path, tail_cap in tails:
                    results.append(([(lr, lc)] + tail_path, tail_cap))
            else:
                results.append(([(lr, lc)], new_captured))

    return results


def get_legal_moves(board: Board, player: str) -> list[Move]:
    captures: list[Move] = []
    seen: set[tuple[tuple[Pos, ...], frozenset[Pos]]] = set()

    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            piece = board[r][c]
            if piece is None or piece.lower() != player:
                continue
            for tail_path, cap in _find_captures(board, r, c, piece, ()):
                path = ((r, c),) + tuple(tail_path)
                key = (path, frozenset(cap))
                if key not in seen:
                    seen.add(key)
                    captures.append(Move(path=path, captured=cap))

    if captures:
        max_cap = max(len(m.captured) for m in captures)
        return [m for m in captures if len(m.captured) == max_cap]

    quiet: list[Move] = []
    pawn_dr = -1 if player == "b" else 1
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            piece = board[r][c]
            if piece is None or piece.lower() != player:
                continue
            if piece.isupper():
                for dr, dc in ALL_DIRS:
                    cr, cc = r + dr, c + dc
                    while in_bounds(cr, cc) and board[cr][cc] is None:
                        quiet.append(Move(path=((r, c), (cr, cc)), captured=()))
                        cr += dr
                        cc += dc
            else:
                for dc in (-1, 1):
                    nr, nc = r + pawn_dr, c + dc
                    if in_bounds(nr, nc) and board[nr][nc] is None:
                        quiet.append(Move(path=((r, c), (nr, nc)), captured=()))
    return quiet


def apply_move(board: Board, move: Move) -> Board:
    new_board = clone_board(board)
    sr, sc = move.path[0]
    er, ec = move.path[-1]
    piece = new_board[sr][sc]
    if piece is None:
        raise ValueError("Brak bierki na polu startowym.")
    new_board[sr][sc] = None
    for cr, cc in move.captured:
        new_board[cr][cc] = None
    if piece == "b" and er == 0:
        piece = "B"
    elif piece == "c" and er == BOARD_SIZE - 1:
        piece = "C"
    new_board[er][ec] = piece
    return new_board


def count_pieces(board: Board) -> dict[str, int]:
    counts = {"b": 0, "B": 0, "c": 0, "C": 0}
    for row in board:
        for cell in row:
            if cell is not None:
                counts[cell] += 1
    return counts


def evaluate_board(board: Board, perspective: str) -> float:
    score = 0.0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            cell = board[r][c]
            if cell is None:
                continue
            owner = cell.lower()
            sign = 1.0 if owner == perspective else -1.0
            if cell.isupper():
                val = 320.0
            else:
                advance = (BOARD_SIZE - 1 - r) if owner == "b" else r
                val = 100.0 + advance * 6.0
                if (owner == "b" and r == BOARD_SIZE - 1) or (owner == "c" and r == 0):
                    val += 8.0
            if 2 <= r <= 5 and 2 <= c <= 5:
                val += 7.0
            score += sign * val
    return score


def minimax(
    board: Board,
    turn: str,
    depth: int,
    alpha: float,
    beta: float,
    root_player: str,
) -> float:
    moves = get_legal_moves(board, turn)
    if not moves:
        return -10000.0 - depth if turn == root_player else 10000.0 + depth
    if depth == 0:
        mobility = len(moves) * (2.5 if turn == root_player else -2.5)
        return evaluate_board(board, root_player) + mobility

    opponent = "c" if turn == "b" else "b"
    if turn == root_player:
        best = -1e9
        for move in moves:
            val = minimax(apply_move(board, move), opponent, depth - 1, alpha, beta, root_player)
            if val > best:
                best = val
            if best > alpha:
                alpha = best
            if beta <= alpha:
                break
        return best
    else:
        best = 1e9
        for move in moves:
            val = minimax(apply_move(board, move), opponent, depth - 1, alpha, beta, root_player)
            if val < best:
                best = val
            if best < beta:
                beta = best
            if beta <= alpha:
                break
        return best


def choose_ai_move(board: Board, ai_player: str, depth: int = 3) -> Move:
    moves = get_legal_moves(board, ai_player)
    if len(moves) == 1:
        return moves[0]
    opponent = "c" if ai_player == "b" else "b"
    scored: list[tuple[float, Move]] = []
    for move in moves:
        next_board = apply_move(board, move)
        score = minimax(next_board, opponent, depth - 1, -1e9, 1e9, ai_player)
        score += random.uniform(-1.5, 1.5)
        scored.append((score, move))
    max_score = max(s for s, _ in scored)
    best_moves = [m for s, m in scored if s >= max_score - 1.0]
    return random.choice(best_moves)


def render_screen(
    board: Board,
    turn: str,
    pal: Palette,
    last_move: Move | None,
    selected: Pos | None,
    targets: set[Pos],
    capture_required: bool,
    log: list[str],
    vs_ai: bool,
    status: str,
) -> None:
    if pal.use_color:
        print("\033[2J\033[H", end="")
    else:
        print("\n" + "=" * 68)

    counts = count_pieces(board)
    white_total = counts["b"] + counts["B"]
    black_total = counts["c"] + counts["C"]
    last_squares = set(last_move.path) if last_move else set()

    header = "     a   b   c   d   e   f   g   h  "
    top_border = "   ┌───┬───┬───┬───┬───┬───┬───┬───┐"
    mid_border = "   ├───┼───┼───┼───┼───┼───┼───┼───┤"
    bot_border = "   └───┴───┴───┴───┴───┴───┴───┴───┘"

    board_lines: list[str] = [header, top_border]
    for r in range(BOARD_SIZE):
        rank = BOARD_SIZE - r
        cells: list[str] = []
        for c in range(BOARD_SIZE):
            pos = (r, c)
            piece = board[r][c]
            is_dark = (r + c) % 2 == 1

            if pos == selected:
                bg = "48;5;31"
            elif pos in targets:
                bg = "48;5;124" if capture_required else "48;5;65"
            elif pos in last_squares:
                bg = "48;5;136"
            elif is_dark:
                bg = "48;5;130"
            else:
                bg = "48;5;223"

            if piece is not None:
                glyph = pal.piece_glyph(piece)
                fg = "1;38;5;231" if piece.lower() == "b" else "1;38;5;232"
                raw = f" {glyph} "
            elif pos in targets:
                mark = ("x" if pal.ascii_mode else "×") if capture_required else ("." if pal.ascii_mode else "·")
                fg = "1;38;5;231"
                raw = f" {mark} "
            else:
                fg = "38;5;232"
                raw = "   "

            cells.append(pal.wrap(raw, f"{fg};{bg}"))

        row_str = f" {rank} │" + "│".join(cells) + f"│ {rank}"
        board_lines.append(row_str)
        if r < BOARD_SIZE - 1:
            board_lines.append(mid_border)
    board_lines.append(bot_border)
    board_lines.append(header)

    turn_label = "BIAŁE" if turn == "b" else ("CZARNE (komputer)" if vs_ai else "CZARNE")
    w_glyph = pal.wrap(pal.piece_glyph("b"), "1;38;5;231")
    wk_glyph = pal.wrap(pal.piece_glyph("B"), "1;38;5;231")
    b_glyph = pal.wrap(pal.piece_glyph("c"), "1;38;5;236")
    bk_glyph = pal.wrap(pal.piece_glyph("C"), "1;38;5;236")

    panel: list[str] = [
        pal.wrap("WARCABY KLASYCZNE 8x8", "1;38;5;221"),
        f"Tura: {pal.wrap(turn_label, '1;38;5;117')}",
        f"Białe : {white_total:2d}  ({w_glyph} {counts['b']}  {wk_glyph} {counts['B']})",
        f"Czarne: {black_total:2d}  ({b_glyph} {counts['c']}  {bk_glyph} {counts['C']})",
        "Bicie: " + (
            pal.wrap("OBOWIĄZKOWE!", "1;38;5;203")
            if capture_required
            else pal.wrap("brak", "38;5;245")
        ),
        "",
        pal.wrap("Ostatnie ruchy:", "1;38;5;221"),
    ]
    recent = log[-6:]
    for entry in recent:
        panel.append(f"  {entry}")
    while len(panel) < len(board_lines) - 5:
        panel.append("")
    panel.extend([
        pal.wrap("Sterowanie:", "1;38;5;221"),
        "  c3 d4  — wykonaj ruch",
        "  c3     — pokaż cele bierki",
        "  ruchy  — lista legalnych",
        "  cofnij | nowa | pomoc | q",
    ])

    for i in range(max(len(board_lines), len(panel))):
        left = board_lines[i] if i < len(board_lines) else " " * 36
        right = panel[i] if i < len(panel) else ""
        print(f"{left}   {right}")

    print()
    if status:
        print(status)


def print_help() -> None:
    print(
        "\nZasady i komendy:\n"
        "  • Ruch wpisujesz przez pola, np.: c3 d4, c3-d4, c3xd4 albo c3 e5 g3.\n"
        "  • Przy biciu wielokrotnym możesz podać całą ścieżkę naraz lub krok po kroku.\n"
        "  • Wpisanie samego pola (np. c3) podświetla legalne cele tej bierki na planszy.\n"
        "  • Bicie jest obowiązkowe (także do tyłu) i obowiązuje zasada większości.\n"
        "  • Damka lata po całych przekątnych; pionek awansuje dopiero na końcu ruchu.\n"
        "  • Komendy: ruchy, cofnij, anuluj, nowa, pomoc, wyjscie (q).\n"
    )


def select_mode() -> bool:
    print("WARCABY KLASYCZNE 8x8 — wybór trybu")
    print("  1 — Dwóch graczy (Białe vs Czarne)")
    print("  2 — Gra przeciwko komputerowi (grasz Białymi)")
    while True:
        choice = input("Wybierz tryb [1/2]: ").strip()
        if choice == "1":
            return False
        if choice == "2":
            return True
        print("Wpisz 1 lub 2.")


def main() -> None:
    args = set(sys.argv[1:])
    pal = Palette(
        use_color="--no-color" not in args,
        ascii_mode="--ascii" in args,
    )
    vs_ai = select_mode()

    def new_state() -> tuple[Board, str, Move | None, list[str], int, list[Snapshot], list[Pos]]:
        return create_initial_board(), "b", None, [], 0, [], []

    board, turn, last_move, log, quiet_plies, history, partial_path = new_state()
    selected: Pos | None = None
    targets: set[Pos] = set()
    status = "Rozpoczynają Białe. Wpisz ruch (np. c3 d4) lub samo pole, aby podejrzeć cele."

    while True:
        legal = get_legal_moves(board, turn)
        counts = count_pieces(board)
        if not legal:
            render_screen(board, turn, pal, last_move, None, set(), False, log, vs_ai, "")
            winner = "CZARNE" if turn == "b" else "BIAŁE"
            print(pal.wrap(f"Koniec gry! Wygrywają {winner}.", "1;38;5;221"))
            again = input("Zagrać jeszcze raz? [t/n]: ").strip().lower()
            if again in ("t", "tak", "y", "yes"):
                board, turn, last_move, log, quiet_plies, history, partial_path = new_state()
                selected, targets = None, set()
                status = "Nowa partia! Rozpoczynają Białe."
                continue
            break

        if quiet_plies >= MAX_QUIET_PLIES:
            render_screen(board, turn, pal, last_move, None, set(), False, log, vs_ai, "")
            print(pal.wrap("Remis — zbyt wiele półruchów bez bicia i ruchu pionkiem.", "1;38;5;221"))
            break

        if vs_ai and turn == "c":
            history.append(Snapshot(clone_board(board), turn, last_move, log[:], quiet_plies))
            ai_move = choose_ai_move(board, "c", depth=3)
            moved_piece = board[ai_move.path[0][0]][ai_move.path[0][1]]
            board = apply_move(board, ai_move)
            last_move = ai_move
            log.append(f"C: {ai_move.notation()}")
            quiet_plies = 0 if (ai_move.captured or (moved_piece and moved_piece.islower())) else quiet_plies + 1
            turn = "b"
            partial_path = []
            selected, targets = None, set()
            status = f"Komputer zagrał: {ai_move.notation()}"
            continue

        capture_required = bool(legal[0].captured)
        active_moves = (
            [m for m in legal if list(m.path[: len(partial_path)]) == partial_path]
            if partial_path
            else legal
        )

        render_screen(
            board,
            turn,
            pal,
            last_move,
            selected,
            targets,
            capture_required,
            log,
            vs_ai,
            status,
        )

        prompt = (
            f"Dokończ bicie od {pos_to_str(partial_path[-1])}> "
            if partial_path
            else f"{'Białe' if turn == 'b' else 'Czarne'}> "
        )
        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nDo zobaczenia!")
            break

        if not raw:
            status = ""
            continue

        cmd = raw.lower()
        if cmd in ("q", "wyjscie", "wyjście", "exit", "quit"):
            print("Do zobaczenia!")
            break
        if cmd in ("pomoc", "help", "?"):
            print_help()
            input("Naciśnij Enter, aby wrócić do planszy...")
            continue
        if cmd == "anuluj":
            partial_path = []
            selected, targets = None, set()
            status = "Anulowano częściowy wybór ruchu."
            continue
        if cmd == "ruchy":
            listing = ", ".join(m.notation() for m in active_moves)
            status = f"Legalne ruchy ({len(active_moves)}): {listing}"
            continue
        if cmd == "nowa":
            board, turn, last_move, log, quiet_plies, history, partial_path = new_state()
            selected, targets = None, set()
            status = "Rozpoczęto nową partię."
            continue
        if cmd == "cofnij":
            partial_path = []
            selected, targets = None, set()
            if not history:
                status = "Brak ruchów do cofnięcia."
                continue
            snap = history.pop()
            while vs_ai and snap.turn != "b" and history:
                snap = history.pop()
            board, turn, last_move, log, quiet_plies = (
                clone_board(snap.board),
                snap.turn,
                snap.last_move,
                snap.log[:],
                snap.quiet_plies,
            )
            status = "Cofnięto ostatni ruch."
            continue

        coords = parse_coords(raw)
        if not coords:
            status = "Nie rozpoznano polecenia. Wpisz np. 'c3 d4', 'ruchy' albo 'pomoc'."
            continue

        if partial_path:
            candidate = partial_path[:-1] + coords if coords[0] == partial_path[-1] else partial_path + coords
        else:
            candidate = coords

        if len(candidate) == 1:
            sq = candidate[0]
            matching = [m for m in active_moves if m.path[0] == sq]
            if not matching:
                piece = board[sq[0]][sq[1]]
                if piece is None or piece.lower() != turn:
                    status = f"Na polu {pos_to_str(sq)} nie stoi Twoja bierka."
                elif capture_required:
                    must = ", ".join(sorted({pos_to_str(m.path[0]) for m in legal}))
                    status = f"Obowiązuje bicie inną bierką (dostępne z: {must})."
                else:
                    status = f"Bierka na {pos_to_str(sq)} nie ma legalnego ruchu."
                selected, targets = None, set()
            else:
                selected = sq
                targets = {m.path[1] for m in matching}
                dests = ", ".join(sorted(pos_to_str(t) for t in targets))
                status = f"Wybrano {pos_to_str(sq)}. Możliwe pola: {dests}"
            continue

        exact = [m for m in active_moves if list(m.path) == candidate]
        if exact:
            move = exact[0]
            history.append(Snapshot(clone_board(board), turn, last_move, log[:], quiet_plies))
            moved_piece = board[move.path[0][0]][move.path[0][1]]
            board = apply_move(board, move)
            last_move = move
            tag = "B" if turn == "b" else "C"
            log.append(f"{tag}: {move.notation()}")
            quiet_plies = 0 if (move.captured or (moved_piece and moved_piece.islower())) else quiet_plies + 1
            turn = "c" if turn == "b" else "b"
            partial_path = []
            selected, targets = None, set()
            status = f"Wykonano ruch: {move.notation()}"
            continue

        prefixes = [
            m
            for m in active_moves
            if len(m.path) > len(candidate) and list(m.path[: len(candidate)]) == candidate
        ]
        if prefixes:
            partial_path = candidate
            selected = candidate[-1]
            targets = {m.path[len(candidate)] for m in prefixes}
            next_list = ", ".join(sorted(pos_to_str(t) for t in targets))
            status = f"Bicie wielokrotne — podaj kolejne pole ({next_list}) albo 'anuluj'."
            continue

        if capture_required:
            sample = ", ".join(m.notation() for m in legal[:4])
            more = "..." if len(legal) > 4 else ""
            status = f"Nielegalny ruch — obowiązuje bicie maksymalne (np. {sample}{more})."
        else:
            status = "Ten ruch jest nielegalny. Wpisz 'ruchy', aby zobaczyć dostępne opcje."


if __name__ == "__main__":
    main()
