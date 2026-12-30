"""Measure move quality against exact minimax values on small boards."""
import argparse
import random
from functools import lru_cache
from time import perf_counter

from board import Position, Rules
from search import search


@lru_cache(maxsize=100_000)
def solve(board):
    """Exact outcome from the current player's perspective, for small boards."""
    if board.rules.width * board.rules.height > 16:
        raise ValueError("exact solver limited to 16 cells")
    result = board.result()
    if result is not None:
        return result
    best = -1
    for move in board.moves():
        best = max(best, -solve(board.play(move)))
        if best == 1:
            break
    return best


def sample(count, seed):
    rng = random.Random(seed)
    cases = {}
    for _ in range(200 * count):
        board = Position(Rules(4, 4, 3))
        for _ in range(rng.randint(2, 10)):
            if board.result() is not None:
                break
            board = board.play(rng.choice(board.moves()))
        if board in cases or board.result() is not None:
            continue
        outcomes = {move: -solve(board.play(move)) for move in board.moves()}
        # All choices are equally good on some boards. They would inflate agreement.
        if len(set(outcomes.values())) > 1:
            cases[board] = outcomes
        if len(cases) == count:
            return cases
    raise ValueError("not enough distinct positions for this sample size")


def benchmark(cases, budget, seed, tactical):
    optimal, loss = 0, 0
    start = perf_counter()
    for i, (board, outcomes) in enumerate(cases.items()):
        move = search(board, budget, seed + i, tactical)["column"] - 1
        regret = max(outcomes.values()) - outcomes[move]
        optimal += regret == 0
        loss += regret
    return optimal, loss / len(cases), 1000 * (perf_counter() - start) / len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, default=100)
    parser.add_argument("--budgets", type=int, nargs="+", default=[8, 64])
    parser.add_argument("--seed", type=int, default=23)
    args = parser.parse_args()
    if not 1 <= args.cases <= 1000 or min(args.budgets) < 1:
        parser.error("choose 1 to 1000 cases and positive budgets")
    positions = sample(args.cases, args.seed)
    print(f"4x4, target 3 | {len(positions)} decision positions | seed {args.seed}")
    print("Policy     Rollouts  Optimal moves  Mean regret  ms/position")
    for budget in args.budgets:
        for tactical in (False, True):
            name = "tactical" if tactical else "plain"
            hits, regret, ms = benchmark(positions, budget, args.seed, tactical)
            print(f"{name:9} {budget:9} {hits:7}/{len(positions):<5} {regret:12.3f} {ms:12.2f}")


if __name__ == "__main__":
    main()
