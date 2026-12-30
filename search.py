"""Compare UCT and tactical UCT on the same gravity alignment position."""
import argparse
import json
import math
import random
from dataclasses import dataclass, field

from board import Position, Rules, replay


def choices(board, tactical):
    moves = board.moves()
    if not tactical or not moves:
        return moves
    # A win this turn takes priority over blocking. If there are two opposing
    # threats, blocking either one still loses, so leave all moves available.
    cells = board.next_cells()
    wins, blocks = [], []
    for move in moves:
        cell = cells & board.rules.columns[move]
        if board.rules.has_line(board.current | cell):
            wins.append(move)
        if board.rules.has_line(board.previous | cell):
            blocks.append(move)
    return wins or (blocks if len(blocks) == 1 else moves)


@dataclass
class Node:
    board: Position
    untried: list
    children: dict = field(default_factory=dict)
    visits: int = 0
    total: int = 0

    @property
    def mean(self):
        return self.total / self.visits

    def select(self):
        bonus = 2 * math.log(self.visits)
        # The child stores its own player's value, which is bad for the parent.
        return max(self.children.values(), key=lambda c: -c.mean + math.sqrt(bonus / c.visits))


def rollout(board, rng, tactical):
    sign = 1
    while True:
        outcome = board.result()
        if outcome is not None:
            return sign * outcome
        board = board.play(rng.choice(choices(board, tactical)))
        sign = -sign


def search(board, budget=500, seed=42, tactical=True):
    if budget < 1:
        raise ValueError("budget must be positive")
    if board.result() is not None:
        raise ValueError("there is no move in a terminal position")
    rng = random.Random(seed)
    root = Node(board, choices(board, tactical))
    for _ in range(budget):
        node = root
        path = [node]
        while not node.untried and node.children:
            node = node.select()
            path.append(node)
        if node.untried:
            move = node.untried.pop(rng.randrange(len(node.untried)))
            child = node.board.play(move)
            node.children[move] = Node(child, choices(child, tactical))
            node = node.children[move]
            path.append(node)
        value = rollout(node.board, rng, tactical)
        for ancestor in reversed(path):
            ancestor.visits += 1
            ancestor.total += value
            value = -value
    # Break visit ties by value, then prefer the leftmost column.
    best = max(root.children, key=lambda m: (root.children[m].visits, -root.children[m].mean, -m))
    stats = [{"column": col + 1, "visits": child.visits, "value": round(-child.mean, 4)}
             for col, child in sorted(root.children.items())]
    return {"column": best + 1, "budget": budget, "seed": seed, "tactical": tactical,
            "candidates": stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--moves", type=int, nargs="*", default=[3, 4, 3, 4],
                        help="one-based column numbers, or no numbers for the empty board")
    parser.add_argument("--width", type=int, default=6)
    parser.add_argument("--height", type=int, default=5)
    parser.add_argument("--target", type=int, default=4)
    parser.add_argument("--budget", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--plain", action="store_true", help="disable one-ply tactics")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        board = replay(args.moves, Rules(args.width, args.height, args.target))
        result = search(board, args.budget, args.seed, not args.plain)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print("X to move\n")
    print(board.render())
    print("\nColumn  Visits   Mean return for X")
    for row in result["candidates"]:
        print(f"{row['column']:>6}  {row['visits']:>6}   {row['value']:+.4f}")
    print(f"\nPlay column {result['column']}")


if __name__ == "__main__":
    main()
