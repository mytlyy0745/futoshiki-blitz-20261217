# Futoshiki Blitz

Fast Futoshiki solver (Python 3, standard library only).

## Usage

Stdin mode:

```sh
python3 main.py < sample.txt
```

File mode: if stdin is empty, every `/input/<id>.in` is solved and
written to `/output/<id>.out`.

## Input format

```
T
N K
<N lines: grid, 0 = empty, otherwise 1..N>
<K lines: r1 c1 r2 c2 meaning grid[r1][c1] < grid[r2][c2]>
... (repeated T times)
```

Rows and columns of each solution contain `1..N` exactly once.
Coordinates are 0-based (1-based input is also detected when a
coordinate equals `N`, with a 1-based retry if 0-based solving fails).

## Output format

For each puzzle, `N` lines of space-separated values. Consecutive
puzzles are printed back to back with no blank lines.

## Method

Bitmask domains with constraint propagation — singleton elimination,
inequality arc consistency, hidden singles, and naked pairs — plus
minimum-remaining-values branching with inequality-aware value
ordering. No third-party dependencies.

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/mytlyy0745/futoshiki-blitz-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/mytlyy0745/futoshiki-blitz-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
