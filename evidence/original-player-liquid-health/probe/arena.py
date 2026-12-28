"""Arena maps: a stone shelf in the sky over seed42 (x 1000.., y 100..), the player standing on it."""
def shelf(width=24, floor_row=10, features=()):
    """rows 0..floor_row+3; floor_row is stone; features: (col, row, ch) overrides"""
    rows = [["."] * width for _ in range(floor_row + 4)]
    for c in range(width):
        for r in range(floor_row, floor_row + 4): rows[r][c] = "#"
    for c, r, ch in features: rows[r][c] = ch
    return ["".join(r) for r in rows]

def basin(c0, c1, r0, r1, ch="w"):
    """cells c0..c1 x r0..r1 hold liquid ch (walls are the surrounding stone)"""
    return [(c, r, ch) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)]

ORIGIN = (1000, 100)
FLOOR = 110          # world y of the shelf top (row 10)
STAND = 1008         # player's left tile column; body covers x 1008..1009, y 107..109
