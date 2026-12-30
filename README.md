# Gravity Four Search

A command-line solver for a gravity-based alignment puzzle. Two players take
turns placing a stone in a column. A stone falls to the lowest free cell. The
first player to make a line of the target length wins.

**Can one move of tactical reasoning improve a search with a small budget?**
This project compares plain Monte Carlo tree search with a version that takes
an immediate win or blocks a single immediate threat. An exact solver checks
the moves on small boards.

## Run it

Python 3.11+ with the standard library. Start with a 6 by 5 position, then try
your own move sequence. Column numbers start at one. X always means the player
about to move.

```sh
python search.py
python search.py --moves 1 5 2 5 3 6 --budget 10
python search.py --moves 3 4 3 4 --plain --seed 42 --json
python benchmark.py
python -m unittest -v
```

The second command gives X three stones on the bottom row and an immediate win
in column 4. Use `--moves` without numbers for an empty board.

## One move the search misses

```text
. . . .
O . . O
X . . X
O . X O
1 2 3 4
```

X has exactly one winning move. Compare these runs with the same random seed.

```sh
python search.py --width 4 --height 4 --target 3 --moves 1 1 4 4 1 3 4 --seed 108 --budget 64
python search.py --width 4 --height 4 --target 3 --moves 1 1 4 4 1 3 4 --seed 108 --budget 500
```

At 64 simulations, the winning column gets only eight visits and an estimated
return of −0.75. The solver chooses column 2 and loses against perfect play.
At 500 simulations it visits column 3 a total of 426 times and chooses it.
More search helped on this board. It provides no guarantee on the next one.

## Results

`python benchmark.py` generates 100 distinct, nonterminal positions on a 4 by 4
board with a target of three. It skips positions where every legal move has
the same exact outcome. The results below use Python 3.11 and seed 23.

| Policy | Simulations per position | Optimal moves | Mean regret |
| --- | ---: | ---: | ---: |
| Plain | 8 | 81/100 | 0.38 |
| Tactical | 8 | 91/100 | 0.18 |
| Plain | 64 | 97/100 | 0.06 |
| Tactical | 64 | 99/100 | 0.02 |

An optimal move achieves the best possible outcome against perfect opposition.
Regret is the difference between the best and chosen outcomes, scored as
win +1, draw 0 and loss −1. The comparison holds simulation count constant.
Tactical checks cost time, so the script also prints milliseconds per position.
These positions are sampled from random play and do not measure full-size
playing strength.

## Implementation notes

- [board.py](board.py) packs each player's stones into an integer. One unused
  bit separates columns. Adding the bottom bits to the occupied cells locates
  the next empty cell in every column. Shifts test all four line directions.
- [search.py](search.py) expands an untried move, simulates play and backs up
  the outcome. The value belongs to the player about to move at each node.
  Crossing an edge flips its sign. Selection uses the negative child mean plus
  an exploration bonus. The final decision favors the most visited child.
- [benchmark.py](benchmark.py) uses cached negamax to score all legal moves.
  It limits exact search to 16 cells. The Monte Carlo solver handles larger
  boards under a specified simulation budget.
- [test_search.py](test_search.py) checks every one of the 512 stone patterns
  on a 3 by 3 board against a coordinate-based reference, along with forced
  wins, blocks, draws, visit counts and invalid moves.

## Project credit

The starting idea came from a four-in-a-row search project shared by
[DeltaGreedy](https://github.com/DeltaGreedy). This is an independent
implementation with configurable rules, bitboards and a small-board benchmark.
The selection policy follows Kocsis and Szepesvári's
[Bandit based Monte-Carlo Planning](https://cris.technion.ac.il/en/publications/bandit-based-monte-carlo-planning/).

[Interactive demo](https://kiranmai890.github.io/gravity-four-search/)
