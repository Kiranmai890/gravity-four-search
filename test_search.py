import unittest

from benchmark import sample, solve
from board import Position, Rules, replay
from search import choices, search


def reference_line(cells, target):
    # Deliberately independent of the engine's bit masks and shifts.
    for x, y in cells:
        for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
            if all((x + d * dx, y + d * dy) in cells for d in range(1, target)):
                return True
    return False


class BoardTests(unittest.TestCase):
    def test_all_three_by_three_patterns_against_coordinates(self):
        rules = Rules(3, 3, 3)
        for bits in range(1 << 9):
            coordinates = {(i // 3, i % 3) for i in range(9) if bits & (1 << i)}
            encoded = sum(1 << (x * 4 + y) for x, y in coordinates)
            self.assertEqual(rules.has_line(encoded), reference_line(coordinates, 3))

    def test_horizontal_vertical_and_both_diagonals(self):
        rules = Rules()
        for dx, dy, start in [(1, 0, 0), (0, 1, 0), (1, 1, 0), (1, -1, 3)]:
            cells = sum(1 << (6 * i * dx + start + dy * i) for i in range(4))
            self.assertTrue(rules.has_line(cells))
            self.assertFalse(rules.has_line(cells & (cells - 1)))

    def test_full_column_does_not_spill_over(self):
        board = replay([1, 1, 1, 1, 1])
        self.assertEqual(board.moves(), [1, 2, 3, 4, 5])
        with self.assertRaisesRegex(ValueError, "full"):
            board.play(0)
        for col in (-1, 6):
            with self.assertRaises(ValueError):
                board.play(col)

    def test_win_and_replay_after_win(self):
        board = replay([1, 5, 2, 5, 3, 6, 4])
        self.assertEqual(board.result(), -1)
        self.assertEqual(board.moves(), [])
        with self.assertRaises(ValueError):
            board.play(4)
        with self.assertRaises(ValueError):
            search(board)

    def test_full_board_draw(self):
        board = replay([1, 2, 3, 1, 2, 3], Rules(3, 2, 3))
        self.assertEqual(board.result(), 0)
        self.assertEqual(solve(board), 0)


class SearchTests(unittest.TestCase):
    def test_value_is_relative_to_mover(self):
        result = search(replay([1, 5, 2, 5, 3, 6]), budget=12)
        self.assertEqual(result["candidates"], [{"column": 4, "visits": 12, "value": 1.0}])

    def test_block_or_take_own_win(self):
        self.assertEqual(choices(replay([6, 1, 6, 2, 5, 3]), True), [3])
        self.assertEqual(choices(replay([6, 1, 6, 2, 6, 3]), True), [5])

    def test_plain_search_finds_a_win_without_tactical_pruning(self):
        board = replay([1, 4, 2, 4], Rules(4, 4, 3))
        self.assertEqual(solve(board), 1)
        self.assertEqual(search(board, budget=150, tactical=False)["column"], 3)

    def test_reproducible_search_and_visit_accounting(self):
        board = replay([3, 4])
        first = search(board, 50, 77)
        self.assertEqual(first, search(board, 50, 77))
        self.assertEqual(sum(row["visits"] for row in first["candidates"]), 50)
        self.assertTrue(all(-1 <= row["value"] <= 1 for row in first["candidates"]))

    def test_oracle_and_tactics_agree_on_safe_pruning(self):
        for board, scores in sample(60, 17).items():
            best = max(scores.values())
            self.assertEqual(best, solve(board))
            self.assertEqual(max(scores[m] for m in choices(board, True)), best)

    def test_bad_budget_and_large_exact_search(self):
        with self.assertRaises(ValueError):
            search(Position(), 0)
        with self.assertRaises(ValueError):
            solve(Position())
