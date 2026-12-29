#!/usr/bin/env python3
"""Solver for The Shifting Transmission (standard library only)."""

# Plates exactly as they appear in the video, row by row. '.' = erased cell.
PLATES = {
    'G9': "Z..W. .E... G...C ..... .B...",
    'M1': "..B.. .R... C.... I...H .....",
    'W2': "..... ....N ..... ....L ..XVK",
    'Q3': "...O. ...T. .X.V. .P... L....",
    'H5': "..B.. ...A. C..G. .T..M ...Z.",
    'K6': "...N. ..... ...C. .E... ..ZF.",
    'F2': ".Z... ..... ...QP ...D. ...B.",
    'B7': "..... M..I. ..... S.... ..B.V",
    'C3': "O.... .E... Z.... ...V. ...YN",
    'D8': "....Z ....U .V... S.... ....F",
}
PLATES = {name: text.split() for name, text in PLATES.items()}
NOTCH_TOP_LEFT = {'D8'}
NOTCH_BOTTOM_LEFT = {'G9', 'Q3', 'F2'}

CIPHERTEXT = "QYUOYXOFOFROXOGFXPSKNFYFOIFWCNKEUFUOVAKN"
WORD_LENGTHS = (5, 8, 5, 8, 7, 3, 4)


def rotate(grid):
    """Rotate 90 degrees clockwise."""
    return [''.join(grid[4 - r][c] for r in range(5)) for c in range(5)]


def mirror(grid):
    """Flip left to right."""
    return [row[::-1] for row in grid]


def orientations(name):
    """Every way the plate could originally have been oriented."""
    grid = PLATES[name]
    if name in NOTCH_TOP_LEFT:
        return [('rot0', grid)]
    if name in NOTCH_BOTTOM_LEFT:          # bring the notch back to top-left
        return [('rot90', rotate(grid)), ('flip-vertical', grid[::-1])]
    result = []
    for quarter in range(4):               # no notch: try all 8
        result.append((f'rot{quarter * 90}', grid))
        result.append((f'rot{quarter * 90}+mirror', mirror(grid)))
        grid = rotate(grid)
    return result


def build_states():
    """state[i] = which master row sits in display row i."""
    states = [[0, 1, 2, 3, 4]]
    for top in (0, 1, 2, 3, 0, 1, 2):      # the seven adjacent row swaps
        rows = states[-1][:]
        rows[top], rows[top + 1] = rows[top + 1], rows[top]
        states.append(rows)
    return states


STATES = build_states()


def place(grid, rows, letter_at, position_of):
    """Merge a plate into the partial master grid. Return None on conflict."""
    letter_at, position_of = dict(letter_at), dict(position_of)
    for r in range(5):
        for c in range(5):
            letter = grid[r][c]
            if letter == '.':
                continue
            cell = (rows[r], c)
            if (position_of.get(letter, cell) != cell
                    or letter_at.get(cell, letter) != letter):
                return None
            position_of[letter] = cell
            letter_at[cell] = letter
    return letter_at, position_of


def search(state=0, chosen=(), letter_at={}, position_of={}):
    """Depth-first search: give each of the 8 states its own plate."""
    if state == 8:
        yield chosen, letter_at, position_of
        return
    used = {name for name, _, _ in chosen}
    for name in PLATES:
        if name in used:
            continue
        for label, grid in orientations(name):
            merged = place(grid, STATES[state], letter_at, position_of)
            if merged:
                yield from search(state + 1, chosen + ((name, label, grid),), *merged)


def shift(text, step, letter_at, position_of):
    """step = -1 decrypts, step = +1 encrypts."""
    out = ''
    for i, letter in enumerate(text):
        rows = STATES[(i // 5) % 8]
        master_row, c = position_of[letter]
        r = rows.index(master_row)
        out += letter_at[(rows[(r + step) % 5], (c + step) % 5)]
    return out


def main():
    solutions = list(search())
    print('solutions found:', len(solutions))
    chosen, letter_at, position_of = solutions[0]

    print('\nmaster grid:')
    for r in range(5):
        print('  ', ' '.join(letter_at.get((r, c), '?') for c in range(5)))

    plain = shift(CIPHERTEXT, -1, letter_at, position_of)
    print('\nstate  plate  orientation  rows   cipher -> plain')
    for i, (name, label, _) in enumerate(chosen):
        rows = ''.join(str(x + 1) for x in STATES[i])
        print(f'  {i + 1}    {name}     {label:<11}  {rows}  '
              f'{CIPHERTEXT[5 * i:5 * i + 5]} -> {plain[5 * i:5 * i + 5]}')

    print('\nrejected plates (fewest clashing letters in any state/orientation):')
    used = {name for name, _, _ in chosen}
    for name in PLATES:
        if name not in used:
            best = min(
                sum(grid[r][c] not in ('.', letter_at[(rows[r], c)])
                    for r in range(5) for c in range(5))
                for _, grid in orientations(name) for rows in STATES)
            print(f'   {name}: {best}')

    assert shift(plain, +1, letter_at, position_of) == CIPHERTEXT
    words, i = [], 0
    for n in WORD_LENGTHS:
        words.append(plain[i:i + n].lower())
        i += n
    print('\nFLAG: BYPASS_CTF{' + '_'.join(words) + '}')


if __name__ == '__main__':
    main()
