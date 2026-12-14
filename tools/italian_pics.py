"""Italian versions of the JAM pictures with English words ("Bonus Level", "Continue"...).

The words are rebuilt from letters cut out of the original pictures, so the lettering keeps the
original hand-drawn style. JAM ("XCOM") format: see NOTES.md.
"""
import struct

# --- JAM codec ---------------------------------------------------------------------------------


def jam_decode(data):
    if data[:4] != b'XCOM':
        raise SystemExit("not a JAM picture")
    size, w, h, flags, unk, palsize = struct.unpack_from('<6H', data, 4)
    i = 16 + palsize
    out = bytearray()
    while True:
        c = data[i]
        i += 1
        if c == 0:
            break
        if c & 0x80:
            n = (c & 0x7F) + 1
            out += data[i:i + n]
            i += n
        else:
            if c & 0x40:
                n = (((c << 8) | data[i]) & 0x3FFF) + 1
                i += 1
            else:
                n = c + 1
            out += bytes([data[i]]) * n
            i += 1
    px = bytearray(w * h)
    if flags & 7 == 1:            # column-major
        for k in range(w * h):
            px[(k % h) * w + k // h] = out[k]
    else:
        px[:] = out[:w * h]
    return dict(head=data[:16 + palsize], w=w, h=h, flags=flags, px=px)


def jam_encode(pic):
    w, h, px = pic['w'], pic['h'], pic['px']
    if pic['flags'] & 7 == 1:
        stream = bytes(px[(k % h) * w + k // h] for k in range(w * h))
    else:
        stream = bytes(px)
    out = bytearray()
    lit = bytearray()

    def flush():
        while lit:
            chunk = lit[:128]
            out.append(0x80 | (len(chunk) - 1))
            out.extend(chunk)
            del lit[:128]

    i = 0
    while i < len(stream):
        j = i
        while j < len(stream) and stream[j] == stream[i] and j - i < 0x4000:
            j += 1
        n = j - i
        if n >= 3:
            flush()
            if n <= 0x40:
                out += bytes([n - 1, stream[i]])
            else:
                out += bytes([0x40 | ((n - 1) >> 8), (n - 1) & 0xFF, stream[i]])
            i = j
        else:
            lit.append(stream[i])
            i += 1
    flush()
    out.append(0)
    head = bytearray(pic['head'])
    data = head + out
    if len(data) > 0xFFFF:
        raise SystemExit("JAM picture too big")
    struct.pack_into('<H', data, 4, len(data))
    return bytes(data)


# --- letters -----------------------------------------------------------------------------------
# Glyph sources: (picture, x0, y0, x1, y1, baseline). Pixels of the box that belong to small
# pieces of neighbouring letters (cut by the box) are dropped.
GLYPHS = {
    'L': ('COMPLETE', 88, 15, 123, 76, 73),
    'e': ('COMPLETE', 124, 15, 147, 76, 73),
    'v': ('COMPLETE', 148, 15, 172, 76, 73),
    'l': ('COMPLETE', 196, 15, 224, 76, 73),
    'B': ('BONLEV', 75, 43, 120, 103, 99),
    'C': ('CONTINUE', 44, 52, 90, 120, 113),
    'o': ('CONTINUE', 91, 80, 114, 120, 113),
    'n': ('CONTINUE', 115, 80, 143, 120, 113, 'keep_left'),
    't': ('CONTINUE', 132, 52, 175, 120, 113),
    'i': ('CONTINUE', 171, 52, 194, 120, 113, 'main'),
    'ce': ('CONTINUE', 252, 80, 273, 120, 113),
    'T': ('NICETRY', 173, 62, 216, 130, 126),
    'ib': ('CONTINUE', 171, 80, 194, 120, 113, 'main'),
    'Tf': ('THE_END', 55, 70, 101, 140, 134, 'main'),
    'nE': ('THE_END', 185, 98, 211, 142, 134),
}
# THE_END uses palette entries 49..63 for the same colours as 1..15 in the other pictures.
PAL_BASE = {'THE_END': 48}

# Words: list of (glyph, kerning before it). Lines: (word, baseline, x or None to centre).
PICTURES = {
    'BONLEV': dict(clear=[(70, 40, 232, 166)], lines=[
        ([('L', 0), ('i', -4), ('v', -4), ('e', 0), ('l', 0), ('l', -6), ('o', -3)], 99, None),
        ('BONUS', 161, None)]),
    'COMPLETE': dict(clear=[(84, 12, 228, 77), (248, 98, 276, 132)], lines=[
        ([('L', 0), ('i', -4), ('v', -4), ('e', 0), ('l', 0), ('l', -6), ('o', -3)], 73, None),
        ([('o', 0)], 129, 250)]),
    'CONTINUE': dict(clear=[(252, 80, 276, 120)], lines=[([('a', 0)], 113, 250)]),
    'NICETRY': dict(clear=[(44, 60, 268, 158)], lines=[
        ([('B', 0), ('e', -2), ('l', 0)], 92, None),
        ([('T', 0), ('ce', -6), ('n', -1), ('t', -13), ('a', -2), ('t', -4), ('i', -6), ('v', -4),
          ('o', -3)], 162, None)]),
    'THE_END': dict(clear=[(55, 66, 245, 145)], lines=[
        ([('F', 0), ('i', -2), ('nE', -2), ('ce', -2)], 134, None)]),
}


def load(src_dir, name, cache={}):
    if name not in cache:
        with open(f"{src_dir}/{name}.JAM", 'rb') as f:
            cache[name] = jam_decode(f.read())
    return cache[name]


def components(px, w, h):
    """8-connected components of non-zero pixels: list of pixel lists."""
    seen = set()
    out = []
    for y in range(h):
        for x in range(w):
            if px[y][x] and (x, y) not in seen:
                stack = [(x, y)]
                seen.add((x, y))
                pts = []
                while stack:
                    cx, cy = stack.pop()
                    pts.append((cx, cy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and px[ny][nx] and (nx, ny) not in seen:
                                seen.add((nx, ny))
                                stack.append((nx, ny))
                out.append(pts)
    return out


def glyph(src_dir, key):
    """-> (rows of colour indices relative to palette base 0, baseline row)."""
    if key == 'F':
        return make_f(src_dir)
    if key == 'a':
        return join(src_dir, 'o', 'ib', A_JOIN)
    spec = GLYPHS[key]
    name, x0, y0, x1, y1, base = spec[:6]
    pic = load(src_dir, name)
    off = PAL_BASE.get(name, 0)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    rows = [[max(0, pic['px'][(y0 + y) * pic['w'] + x0 + x] - off) if pic['px'][(y0 + y) * pic['w']
             + x0 + x] else 0 for x in range(w)] for y in range(h)]
    comps = components(rows, w, h)
    big = max(len(c) for c in comps)
    keep = set()
    for c in comps:
        if 'main' in spec[6:]:
            if len(c) == big or all(0 < x < w - 1 and 0 < y < h - 1 for x, y in c):
                keep.update(c)
            continue
        if len(c) >= big // 4 or len(c) >= 40:
            if 'keep_left' in spec[6:] and min(x for x, _ in c) > w // 2 and len(c) < big:
                continue
            keep.update(c)
    rows = [[v if (x, y) in keep else 0 for x, v in enumerate(r)] for y, r in enumerate(rows)]
    return rows, base - y0


A_JOIN = -9    # the 'a' is an 'o' with the stroke of a dotless 'i' on its right


def join(src_dir, left, right, kern):
    (r1, b1), (r2, b2) = glyph(src_dir, left), glyph(src_dir, right)
    top = max(b1, b2)
    h = top + max(len(r1) - b1, len(r2) - b2)
    w = len(r1[0]) + kern + len(r2[0])
    rows = [[0] * w for _ in range(h)]
    for r, b, x0 in ((r1, b1, 0), (r2, b2, len(r1[0]) + kern)):
        for y, line in enumerate(r):
            for x, v in enumerate(line):
                if v:
                    rows[top - b + y][x0 + x] = v
    return rows, top


BAR = [4, 0xC, 0xF, 0xF, 6, 5, 3, 5, 3]   # colours across the top bar of the T, top to bottom


def make_f(src_dir):
    """F: the T of "The End" with a middle bar drawn in the colours of its top bar."""
    rows, base = glyph(src_dir, 'Tf')
    h = len(rows)
    for r in rows:                       # room on the right for the bar
        r.extend([0] * 16)
    length, x0, y0 = 30, 25, 31          # bar starts inside the stem, rises a little to the right
    for k in range(length):
        trim = max(0, (k - (length - 8)) // 2)        # taper the right end
        top = y0 - k // 8
        col = BAR[trim:len(BAR) - trim] + [1, 1, 1]   # stroke, then its black shadow
        for i, v in enumerate(col):
            y, x = top + trim + i, x0 + k
            if 0 <= y < h and not rows[y][x]:
                rows[y][x] = v
    return rows, base


def render_word(src_dir, word):
    if isinstance(word, str):      # a whole word kept from the original picture
        return None
    glyphs = [(glyph(src_dir, k), kern) for k, kern in word]
    x = 0
    placed = []
    for (rows, base), kern in glyphs:
        x += kern
        placed.append((x, rows, base))
        x += len(rows[0])
    return placed, x


def build(src_dir, name):
    pic = load(src_dir, name)
    out = dict(pic, px=bytearray(pic['px']))
    w = pic['w']
    off = PAL_BASE.get(name, 0)
    spec = PICTURES[name]
    keep_words = {}
    for word, baseline, x in spec['lines']:
        if word == 'BONUS':            # keep "Bonus" from the original top line
            keep_words[word] = [(x0, y0, pic['px'][y0 * w + x0]) for y0 in range(40, 106)
                                for x0 in range(70, 232) if pic['px'][y0 * w + x0]]
    for x0, y0, x1, y1 in spec['clear']:
        for y in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                out['px'][y * w + xx] = 0
    for word, baseline, xpos in spec['lines']:
        if word == 'BONUS':
            pts = keep_words[word]
            dy = baseline - 99
            minx = min(p[0] for p in pts)
            maxx = max(p[0] for p in pts)
            dx = (w - (maxx - minx + 1)) // 2 - minx
            for x, y, v in pts:
                out['px'][(y + dy) * w + x + dx] = v
            continue
        placed, width = render_word(src_dir, word)
        left = (w - width) // 2 if xpos is None else xpos
        for x, rows, base in placed:
            for y, r in enumerate(rows):
                for xx, v in enumerate(r):
                    if v:
                        ty, tx = baseline - base + y, left + x + xx
                        if 0 <= ty < pic['h'] and 0 <= tx < w:
                            out['px'][ty * w + tx] = v + off
    return out


def translate_pictures(src_dir):
    """-> {file name: bytes} for the Italian pictures."""
    out = {f"{n}.JAM": jam_encode(build(src_dir, n)) for n in PICTURES}
    out["STALL.JAM"] = jam_encode(build_stall(src_dir))
    return out


# --- help screen (STALL.JAM) -------------------------------------------------------------------
# Small outlined lettering drawn over the scene. Its letters are cut from the picture itself, the
# English labels are removed and the background under them is rebuilt from nearby pixels.
TEXT = {0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x3E}      # letter body colours
EDGE = {0x37, 0x3F}                                     # dark red / black outline
# English labels: (box around the word, baseline)
STALL_LABELS = {
    'genie bonus': ((24, 16, 126, 32), 27), 'level1': ((50, 29, 95, 43), 39),
    'abu bonus': ((55, 49, 141, 64), 59), 'level2': ((65, 61, 111, 75), 71),
    '1 up': ((264, 37, 300, 53), 47), 'save princess': ((125, 69, 240, 82), 79),
    'jasmine': ((147, 80, 216, 97), 91), 'restart': ((235, 96, 298, 110), 107),
    'point': ((247, 109, 284, 125), 119), 'extra': ((9, 110, 60, 122), 119),
    'health': ((6, 121, 61, 135), 131), 'health meter': ((46, 169, 155, 184), 179),
    'throw': ((169, 165, 225, 178), 175), 'apples': ((177, 178, 230, 193), 187),
    'spend': ((237, 157, 286, 172), 167), 'these': ((252, 169, 297, 184), 179),
}
# Letters: (label, index of the gold piece from the left, counting i/j dots with their letter)
STALL_GLYPHS = {
    'g': ('genie bonus', 0), 'e': ('genie bonus', 1), 'n': ('genie bonus', 2),
    'i': ('genie bonus', 3), 'b': ('genie bonus', 5), 'o': ('genie bonus', 6),
    'u': ('genie bonus', 8), 's': ('genie bonus', 9), 'l': ('level1', 0), 'v': ('level1', 2),
    'a': ('abu bonus', 0), '1': ('1 up', 0), 'p': ('1 up', 2), 'r': ('save princess', 5),
    't': ('restart', 5), 'c': ('save princess', 8), 'j': ('jasmine', 0), 'm': ('jasmine', 3),
    'd': ('spend', 4), 'x': ('extra', 1),
}
# Italian labels: (text, centre x, baseline)
STALL_TEXT = [
    ("livello bonus", 75, 27), ("del genio", 84, 39), ("livello bonus", 98, 59), ("di abu", 84, 71),
    ("1 vita", 281, 47), ("salva la principessa", 194, 79), ("jasmine", 181, 91),
    ("punto di", 266, 107), ("ripresa", 265, 119), ("salute", 33, 119), ("extra", 33, 131),
    ("barra salute", 101, 179), ("lancia", 197, 175), ("mele", 204, 187), ("spendile", 262, 167),
]
LETTER_GAP, SPACE = 2, 5


def gold_pieces(pic, box):
    """Pieces of letter colour in the box, left to right; dots go with the letter below them."""
    W = pic['w']
    x0, y0, x1, y1 = box
    rows = [[pic['px'][y * W + x] if pic['px'][y * W + x] in TEXT else 0 for x in range(x0, x1 + 1)]
            for y in range(y0, y1 + 1)]
    pieces = [[(x + x0, y + y0) for x, y in c] for c in components(rows, x1 - x0 + 1, y1 - y0 + 1)
              if len(c) >= 3]
    pieces.sort(key=lambda c: min(x for x, _ in c))
    out = []
    for c in pieces:
        if len(c) <= 12 and out:          # a dot: join the piece whose columns it overlaps
            cx = sum(x for x, _ in c) / len(c)
            host = min(out, key=lambda o: abs((min(x for x, _ in o) + max(x for x, _ in o)) / 2 - cx))
            host.extend(c)
        else:
            out.append(list(c))
    return out


def near(points, r):
    s = set(points)
    return {(x + dx, y + dy) for x, y in s for dx in range(-r, r + 1) for dy in range(-r, r + 1)}


def stall_glyph(pic, key):
    label, index = STALL_GLYPHS[key]
    box, base = STALL_LABELS[label]
    pieces = gold_pieces(pic, box)
    body = pieces[index]
    others = set(p for i, c in enumerate(pieces) if i != index for p in c)
    W = pic['w']
    pts = {p: pic['px'][p[1] * W + p[0]] for p in body}
    for p in near(body, 2):
        x, y = p
        if p not in pts and p not in others and pic['px'][y * W + x] in EDGE:
            # outline pixels belong to the nearest letter
            if not others or min(abs(x - a) + abs(y - b) for a, b in body) <= \
                    min(abs(x - a) + abs(y - b) for a, b in others):
                pts[p] = pic['px'][y * W + x]
    gx0 = min(x for x, _ in body)
    gx1 = max(x for x, _ in body)
    return {(x - gx0, y - base): v for (x, y), v in pts.items()}, gx1 - gx0 + 1


def inpaint(pic, mask):
    """Fill masked pixels from nearby ones, keeping the dithering (even offsets)."""
    W, H, px = pic['w'], pic['h'], pic['px']
    todo = set(mask)
    offsets = sorted({(dx, 0) for dx in range(-16, 17, 2)} | {(0, dy) for dy in range(-12, 13, 2)}
                     | {(dx, dy) for dx in (-4, -2, 2, 4) for dy in (-4, -2, 2, 4)},
                     key=lambda o: abs(o[0]) + abs(o[1]))
    offsets.remove((0, 0))
    nb = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3) if (dx, dy) != (0, 0)]
    while todo:
        front = []
        for (x, y) in todo:
            k = sum((x + dx, y + dy) not in todo for dx, dy in nb
                    if 0 <= x + dx < W and 0 <= y + dy < H)
            if k:
                front.append((-k, y, x))
        front.sort()
        for _, y, x in front[:max(1, len(front) // 4)]:
            best, pick = -1, None
            known = [(dx, dy) for dx, dy in nb if 0 <= x + dx < W and 0 <= y + dy < H
                     and (x + dx, y + dy) not in todo]
            for ox, oy in offsets:
                sx, sy = x + ox, y + oy
                if not (0 <= sx < W and 0 <= sy < H) or (sx, sy) in todo:
                    continue
                score = 0
                for dx, dy in known:
                    tx, ty = sx + dx, sy + dy
                    if 0 <= tx < W and 0 <= ty < H and (tx, ty) not in todo and \
                            px[ty * W + tx] == px[(y + dy) * W + x + dx]:
                        score += 1
                if score > best:
                    best, pick = score, (sx, sy)
            if pick:
                px[y * W + x] = px[pick[1] * W + pick[0]]
            todo.discard((x, y))


def build_stall(src_dir):
    pic = load(src_dir, 'STALL')
    out = dict(pic, px=bytearray(pic['px']))
    W = pic['w']
    glyphs = {k: stall_glyph(pic, k) for k in STALL_GLYPHS}
    mask = set()
    for box, _ in STALL_LABELS.values():
        x0, y0, x1, y1 = box
        body = [p for c in gold_pieces(pic, box) for p in c]
        for x, y in near(body, 2) | set(body):
            if x0 <= x <= x1 and y0 <= y <= y1 and pic['px'][y * W + x] in TEXT | EDGE:
                mask.add((x, y))
    inpaint(out, mask)
    for text, cx, base in STALL_TEXT:
        width = sum(SPACE if c == ' ' else glyphs[c][1] + LETTER_GAP for c in text) - LETTER_GAP
        x = cx - width // 2
        for layer in (EDGE, TEXT):        # outlines first, then the letters over them
            xx = x
            for c in text:
                if c == ' ':
                    xx += SPACE
                    continue
                pts, w = glyphs[c]
                for (gx, gy), v in pts.items():
                    if v in layer:
                        out['px'][(base + gy) * W + xx + gx] = v
                xx += w + LETTER_GAP
    return out
