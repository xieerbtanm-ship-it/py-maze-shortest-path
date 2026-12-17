"""Fastest maze shortest-path solver.

Reads the only /input/<id>.in file (1+ mazes separated by one empty line)
and writes one answer per maze to /output/<id>.out: the fewest
4-directional moves from S to E, or -1 when unreachable.

Two engines, chosen per maze by wall density / structure:

* Bitset bidirectional BFS -- the whole grid is one Python int (one bit per
  byte of the maze text, newline bytes act as wall padding so moves never
  wrap).  A BFS level is a handful of C-speed shifts/ands on that int.
  Wins on open / random-wall / lattice grids where the path is short
  relative to the grid area.
* Cell bidirectional BFS -- expands the smaller frontier cell by cell,
  with distances encoded in the state list itself (positive = from S,
  negative = from E).  Wins on perfect / serpentine / dense mazes where
  the path is many thousands of moves but the open area is narrow.

The bitset engine also aborts to the cell engine if its frontier stays
tiny (a corridor it misjudged) or the path runs far past the point where
cell search would have been cheaper, so a misclassification costs only a
bounded amount of wasted work.
"""

import os
import sys

# Table mapping maze bytes to 0/1 bytes for the cell engine.
_CELL_TBL = bytes.maketrans(b"#\n.SE", b"\x00\x00\x01\x01\x01")
# Table mapping maze bytes to ASCII '0'/'1' for int(..., 2) bit packing.
_BIT_TBL = bytes.maketrans(b"#\n.SE", b"00111")


def solve_cell(chunk, width, start, goal):
    """Bidirectional BFS over individual cells."""
    # State list: 0 = wall, 1 = open/unvisited,
    # +(d+2) = reached from S in d moves, -(d+2) = reached from E in d.
    # Padding rows of zeros above/below make vertical neighbours of the
    # first/last row safe; newline bytes (mapped to 0) block wrap-around.
    state = [0] * width + list(chunk.translate(_CELL_TBL)) + [0] * width
    s = start + width
    e = goal + width
    state[s] = 2
    state[e] = -2
    qa = [s]
    qb = [e]
    ha = hb = 0
    da = db = 0
    best = 1 << 30
    st = state
    w = width
    # Neighbour checks are unrolled (no offset-tuple loop): measured
    # ~10% faster on perfect/serpentine mazes, where this engine runs.
    while ha < len(qa) and hb < len(qb):
        if len(qa) - ha <= len(qb) - hb:
            end = len(qa)
            da += 1
            nd = da
            mark = nd + 2
            q = qa
            h = ha
            ap = q.append
            while h < end:
                p = q[h]
                h += 1
                qq = p - 1
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v < -1:
                    cand = nd - v - 2
                    if cand < best:
                        best = cand
                qq = p + 1
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v < -1:
                    cand = nd - v - 2
                    if cand < best:
                        best = cand
                qq = p - w
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v < -1:
                    cand = nd - v - 2
                    if cand < best:
                        best = cand
                qq = p + w
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v < -1:
                    cand = nd - v - 2
                    if cand < best:
                        best = cand
            ha = h
        else:
            end = len(qb)
            db += 1
            nd = db
            mark = -(nd + 2)
            q = qb
            h = hb
            ap = q.append
            while h < end:
                p = q[h]
                h += 1
                qq = p - 1
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v > 1:
                    cand = nd + v - 2
                    if cand < best:
                        best = cand
                qq = p + 1
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v > 1:
                    cand = nd + v - 2
                    if cand < best:
                        best = cand
                qq = p - w
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v > 1:
                    cand = nd + v - 2
                    if cand < best:
                        best = cand
                qq = p + w
                v = st[qq]
                if v == 1:
                    st[qq] = mark
                    ap(qq)
                elif v > 1:
                    cand = nd + v - 2
                    if cand < best:
                        best = cand
            hb = h
        # Any still-undiscovered path needs at least da+db+1 moves.
        if best <= da + db + 1:
            return best
    return best if best < (1 << 30) else -1


def solve_bitset(chunk, width, start, goal, cap):
    """Bidirectional BFS with the grid packed into big ints.

    Returns the distance, -1 if unreachable, or None to abort to the
    cell engine (frontier stayed corridor-narrow, or path too long).
    Levels expand in lockstep by distance, so the first level whose
    new frontier touches the other side's visited set gives the exact
    shortest distance da+db.
    """
    open_mask = int(chunk.translate(_BIT_TBL)[::-1], 2)
    fa = 1 << start
    fb = 1 << goal
    va = fa
    vb = fb
    rem_a = open_mask ^ fa  # open cells not yet visited from S
    rem_b = open_mask ^ fb
    da = db = 0
    w = width
    n = len(chunk)
    while fa and fb:
        if da <= db:
            da += 1
            fa = ((fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)) & rem_a
            if fa & vb:
                return da + db
            va |= fa
            rem_a ^= fa
        else:
            db += 1
            fb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & rem_b
            if fb & va:
                return da + db
            vb |= fb
            rem_b ^= fb
        total = da + db
        if total == 256:
            # A healthy open-grid frontier is hundreds of cells wide by
            # now; a corridor frontier is a handful.  Bail out early.
            if fa.bit_count() + fb.bit_count() < max(12, n // 2500):
                return None
        elif total > cap:
            return None
    return -1


def solve_maze(chunk):
    nl = chunk.find(b"\n")
    cols = nl if nl >= 0 else len(chunk)
    width = cols + 1  # stride including the newline byte
    start = chunk.find(b"S")
    goal = chunk.find(b"E")
    n = len(chunk)
    if n < 3000:
        return solve_cell(chunk, width, start, goal)
    walls = chunk.count(b"#")
    wall_frac = walls / n
    if wall_frac >= 0.42:
        return solve_cell(chunk, width, start, goal)
    if wall_frac > 0.03:
        # Structured corridors (serpentines) have almost no horizontal
        # wall/open transitions; random walls and lattices have many.
        transitions = chunk.count(b"#.") + chunk.count(b".#")
        if transitions < n * 0.02:
            return solve_cell(chunk, width, start, goal)
    # Bitset work grows with path length x grid size; cell work grows
    # with visited open cells.  Cap bitset expansions near the crossover.
    cap = int(1800 * (1.0 - wall_frac)) + 200
    sr, sc = divmod(start, width)
    er, ec = divmod(goal, width)
    manhattan = abs(sr - er) + abs(sc - ec)
    if manhattan + 400 > cap:
        cap = manhattan + 400
    ans = solve_bitset(chunk, width, start, goal, cap)
    if ans is None:
        ans = solve_cell(chunk, width, start, goal)
    return ans


def main():
    sys.set_int_max_str_digits(1000000)
    names = [name for name in os.listdir("/input") if name.endswith(".in")]
    name = names[0]
    with open(os.path.join("/input", name), "rb") as fh:
        data = fh.read()
    chunks = data.rstrip(b"\n").split(b"\n\n")
    answers = [str(solve_maze(chunk)) for chunk in chunks if chunk]
    os.makedirs("/output", exist_ok=True)
    out_path = os.path.join("/output", name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
