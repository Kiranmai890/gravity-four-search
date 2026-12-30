"""Gravity alignment positions, stored as two integers and an immutable ruleset."""
from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class Rules:
    width: int = 6
    height: int = 5
    target: int = 4

    def __post_init__(self):
        if not (2 <= self.width <= 10 and 2 <= self.height <= 10):
            raise ValueError("width and height must be between 2 and 10")
        if not 2 <= self.target <= max(self.width, self.height):
            raise ValueError("line length does not fit the board")

    @cached_property
    def columns(self):
        # An unused bit above each column stops shifts from wrapping into the next one.
        return tuple(((1 << self.height) - 1) << (x * (self.height + 1))
                     for x in range(self.width))

    @cached_property
    def floor(self):
        return sum(col & -col for col in self.columns)

    @cached_property
    def playable(self):
        return sum(self.columns)

    def has_line(self, stones):
        stride = self.height + 1
        for shift in (1, stride, stride - 1, stride + 1):
            ends = stones
            for distance in range(1, self.target):
                ends &= stones >> (distance * shift)
                if not ends:
                    break
            if ends:
                return True
        return False


@dataclass(frozen=True)
class Position:
    rules: Rules = Rules()
    # These are always relative to the player about to move.
    current: int = 0
    previous: int = 0

    def next_cells(self):
        occupied = self.current | self.previous
        return (occupied + self.rules.floor) & self.rules.playable

    def result(self):
        if self.rules.has_line(self.previous):
            return -1
        if not self.next_cells():
            return 0
        return None

    def moves(self):
        if self.result() is not None:
            return []
        cells = self.next_cells()
        return [i for i, col in enumerate(self.rules.columns) if cells & col]

    def play(self, column):
        if not 0 <= column < self.rules.width:
            raise ValueError("column out of range")
        if self.result() is not None:
            raise ValueError("the position is already terminal")
        cell = self.next_cells() & self.rules.columns[column]
        if not cell:
            raise ValueError("column is full")
        return Position(self.rules, self.previous, self.current | cell)

    def render(self):
        lines = []
        for y in reversed(range(self.rules.height)):
            row = []
            for x in range(self.rules.width):
                cell = 1 << (x * (self.rules.height + 1) + y)
                row.append("X" if cell & self.current else "O" if cell & self.previous else ".")
            lines.append(" ".join(row))
        return "\n".join(lines + [" ".join(str(i + 1) for i in range(self.rules.width))])


def replay(columns, rules=Rules()):
    board = Position(rules)
    for number in columns:
        board = board.play(number - 1)
    return board
