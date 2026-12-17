# py-maze-shortest-path

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/xieerbtanm-ship-it/py-maze-shortest-path/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/xieerbtanm-ship-it/py-maze-shortest-path/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Fastest Python 3.13 maze shortest-path solver for the make.fun bounty
"Fastest Python 3.13 Maze Shortest-Path Solver".

Reads the only `/input/<id>.in` file (one or more mazes separated by a
single empty line) and writes one answer per maze to `/output/<id>.out`:
the fewest 4-directional moves from `S` to `E`, or `-1` if unreachable.
Grid edges act as walls; moves never wrap around.

## Approach

Two engines, chosen per maze by wall density and structure:

- **Bitset bidirectional BFS** — the grid is packed into one Python int
  (one bit per byte of maze text; newline bytes are wall padding, so
  left/right shifts can never wrap into the next row). Each BFS level is
  a few C-speed big-int shifts and ANDs. Best on open, random-wall, and
  lattice grids where the path is short relative to the area.
- **Cell bidirectional BFS** — expands the smaller frontier cell by cell,
  with distances encoded in the state list (positive from `S`, negative
  from `E`). Best on perfect, serpentine, and dense mazes where the path
  is many thousands of moves through narrow corridors.

The bitset engine aborts to the cell engine if its frontier stays
corridor-narrow or the path runs past the crossover point, so a
misclassified maze costs only bounded wasted work.

Python 3.13 standard library only, no network. Run as
`python3 -P -s main.py`.

## License

MIT
