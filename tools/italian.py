"""Italian translation of Disney's Aladdin (DOS, GOG build).

Takes the cracked English ALADDIN.EXE (see patch_exe.py) and writes the Italian one: story texts,
menus, level names, credits, pause and key screens. Also builds the Italian CSET.XUN (story font
with accented capitals). The pictures with text are handled by italian_pics.py.

Offsets are file offsets in ALADDIN.EXE. Data segment 226e starts at file 0x12EE0, code segment
1318 at 0x3980 (see NOTES.md).
"""
import struct

SEG_DATA = 0x226E0 - 0x10000 + 0x800   # file offset of 226e:0000
SEG_CODE = 0x800 + 0x3180              # file offset of 1318:0000

# Story font (CSET.XUN): accented capitals drawn over glyph slots the game never prints.
ACCENT_SLOT = {'Ù': '[', 'È': '\\', 'À': ']', 'Ì': '<', 'Ò': '>', 'É': '='}
CSET_ORDER = '!"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]'
GRAVE = ["..c8....", "...b8..."]
ACUTE = ["....8c..", "...8b..."]
BODY = {   # 5-row bodies of the capitals, shadow row included
    'A': ["...8c8..", "..9b.c8.", "..bcccc.", ".8c..8c9", ".8b...8c"],
    'E': [".8bccb98", "..8c....", ".89bcb8.", "..89cc98", "..88888."],
    'I': ["...9bb..", "....8c..", "....8b..", "....89..", "....88.."],
    'O': ["..8bccb.", ".8c...8c", ".8b8..b9", "..89bb9.", "...888.."],
    'U': [".8c...8c", ".8c...9c", ".89b..b9", "..89bbb9", "...8888."],
}

# --- story (cutscene) texts -------------------------------------------------------------------
# Each block keeps its line grid: one Italian line per original text item, at most as wide.
STORY = {
    0x187CA: ["JAFAR, NON L'HAI", "ANCORA TROVATO?", "QUANTO ANCORA", "DOVRÒ CORRERE", "SU QUESTO",
              "AFFARE?"],
    0x18859: ["ZITTO, IAGO!", "DEVO SAPERE CHI", "PUÒ ENTRARE NELLA", "CAVERNA!"],
    0x188BE: ["AH. UN LADRUNCOLO.", "GLI FAREMO AVERE", "UN INVITO A", "PALAZZO."],
    0x1891B: ["C'È UNA CAVERNA,", "RAGAZZO...", "UNA CAVERNA DELLE", "MERAVIGLIE, PIENA DI",
              "TESORI CHE POSSONO", "REALIZZARE TUTTI I", "TUOI SOGNI!"],
    0x189D1: ["PER TROVARLA DEVI", "UNIRE LE DUE METÀ DI", "UNO SCARABEO MAGICO.", "LA PRIMA METÀ È",
              "PERSA NEL DESERTO..."],
    0x18A4F: ["BEN FATTO,", "STRACCIONE!", "LA SECONDA METÀ", "DELLO SCARABEO È AD",
              "AGRABAH, NELLE MANI", "DI UN LADRO MOLTO", "ASTUTO..."],
    0x18AFF: ["STAVOLTA NON MI", "SFUGGIRAI, LADRO!"],
    0x18B38: ["TI ASPETTANO LE", "SEGRETE DEL SULTANO!"],
    0x18B6F: ["LASCIATELO ANDARE", "PER ORDINE DELLA", "PRINCIPESSA!"],
    0x18BBF: ["SPIACENTE, ALTEZZA,", "DOVRETE PARLARNE", "CON JAFAR..."],
    0x18C0B: ["DAMMI LO SCARABEO,", "STRACCIONE, E TI", "MOSTRERÒ LA STRADA", "PER LA CAVERNA DELLE",
              "MERAVIGLIE."],
    0x18C89: ["VAI, RAGAZZO.", "NON PRENDERE NULLA", "TRANNE LA LAMPADA,", "POI POTRAI TORNARE",
              "PER IL TESORO."],
    0x18D0D: ["JAFAR, TI VUOI", "SBRIGARE?", "QUI DENTRO SI MUORE!"],
    0x18D59: ["È MOLTO PIÙ FACILE", "RUBARE LA LAMPADA A", "UNO STRACCIONE CHE", "ALLA CAVERNA."],
    0x18DBE: ["INFEDELI!"],
    0x18DD8: ["AVETE TOCCATO", "IL TESORO", "PROIBITO!!!", "ORA NON VEDRETE", "MAI PIÙ LA LUCE",
              "DEL GIORNO!"],
    0x18E59: ["LIBERATO DALLA LAMPADA, IL", "GENIO AIUTA ALADDIN A FUGGIRE",
              "DALLA CAVERNA DELLE MERAVIGLIE"],
    0x18EC4: ["CON LA LAMPADA IN MANO,", "ALADDIN TORNA DI CORSA AL", "PALAZZO DI AGRABAH...",
              "E DALLA PRINCIPESSA JASMINE."],
    0x18F50: ["BEL LAVORO, IAGO!", "ORA CHE HO LA", "LAMPADA, NULLA MI", "IMPEDIRÀ DI",
              "GOVERNARE TUTTA", "AGRABAH!"],
    0x18FDF: ["AD AGRABAH, TERRA DI VENTO E", "SABBIA, UN GIOVANE STRACCIONE",
              "DI NOME ALADDIN RUBA PER VIVERE.", "NEL FRATTEMPO JAFAR, CONSIGLIERE",
              "DEL SULTANO, TRAMA PER PRENDERE IL", "REGNO RUBANDO UNA LAMPADA MAGICA",
              "DALLA CAVERNA DELLE MERAVIGLIE.", "TUTTO INIZIA IN UNA NOTTE BUIA..."],
    0x19115: ["SFUGGITO ALLE GUARDIE, ALADDIN", "VIENE AVVICINATO DA UN VECCHIO", "MENDICANTE..."],
    0x1918B: ["DISTRATTO DA IAGO, ALADDIN SI", "RIPRENDE E SCOPRE CHE LA LAMPADA", "È SPARITA..."],
    0x191FE: ["CON LE DUE METÀ DELLO SCARABEO,", "ALADDIN CADE IN UN'IMBOSCATA",
              "DELLE GUARDIE DEL PALAZZO."],
    0x19271: ["GETTATO NELLE SEGRETE DEL SULTANO,", "ALADDIN PENSA SOLO A JASMINE, LA",
              "RAGAZZA DEL MERCATO.", "AVREBBE MAI UNA POSSIBILITÀ CON", "UNA PRINCIPESSA?"],
    0x19330: ["UN ATTIMO PRIMA DELLA LIBERTÀ, LA", "BOCCA DELLA CAVERNA DELLE",
              "MERAVIGLIE CROLLA, INTRAPPOLANDO", "ALADDIN E ABU ALL'INTERNO.",
              "QUANDO ALADDIN ESAMINA IL SUO", "BOTTINO, VIENE RISUCCHIATO IN UN",
              "MONDO STRANO DENTRO LA LAMPADA."],
}
STORY_END = 0x1943D

# --- big font (ALPHA.XUN) texts ---------------------------------------------------------------
# Big font glyphs are picked by (char & 0x0f) below 'A': write . , ' ! as ; < = >.
BIG = str.maketrans({'.': ';', ',': '<', "'": '=', '!': '>'})

# Every big letter on screen is a sprite and the game hangs past about 63 of them: no screen may
# show many more letters than the English one did (options 60, credits 43, level names 15;
# the level title screen was tested with 17).
# Menus: (column, y, text); column*8-7 is the x of the first letter (16 px letters, 10 px spaces).
MAIN_MENU = [(16, 0x70, "GIOCA"), (14, 0x88, "OPZIONI"), (11, 0xA0, "ESCI AL DOS")]
OPTIONS_MENU = [(16, 0x2A, "TASTI"), (4, 0x43, "DIFFICOLTA'"), (5, 0x5C, "COMANDI"),
                (11, 0x75, "MUSICA"), (10, 0x8E, "EFFETTI"), (17, 0xA7, "ESCI")]
DIFFICULTY = (28, 0x43, ["BASSA", "MEDIA", "ALTA"], 8)          # (column, y, values, record size)
CONTROLS = (21, 0x5C, ["TASTIERA", "JOYSTICK", "JOY OPZ2", "JOY OPZ3"], 12)
MUSIC = (25, 0x75, ["NO", "SI'"], 8)
SFX = (26, 0x8E, ["NO", "SI'"], 8)

LEVELS = ["MERCATO DI AGRABAH", "ABU AD AGRABAH", "IL DESERTO", "TETTI DI AGRABAH",
          "SEGRETE DEL SULTANO", "LA CAVERNA", "ABU NELLA CAVERNA", "LA FUGA", "TAPPETO VOLANTE",
          "DENTRO LA LAMPADA", "PALAZZO DEL SULTANO", "STANZE DI JAFAR", "PALAZZO DI JAFAR",
          "SCHERMATA TITOLO"]

# End credits: lines, None = gap. The second page starts at "DISNEY'S".
CREDITS = ["BRAVO", "GIOVANE PRINCIPE", None, "GRAZIE", "PER AVER GIOCATO", None,
           "DISNEY'S", "ALADDIN", None, None, "COPYRIGHT", "1994", "VIRGIN", "INTERACTIVE",
           "ENTERTAINMENT", None, None, "PROGRAMMATO", "DA", "SPONTANEOUS", "CONFUSION", None, None,
           "MUSICA E SUONI", "DI", "DENS DESIGN", None, None, "COORDINATO", "DA", "JAGUAR",
           "SOFTWARE", None, None, "GRAFICA", "DI", "HUGH RILEY", None, None,
           "PRODOTTO", "DA", "SACHA TAIT", None, None, "COLLAUDATO", "DA", "TONY HINDS", None, None,
           "GRAZIE A", "SCOTT WALSH", "JOHN TWIDDY", "SPIKE", None, None, "VERSIONE", "ORIGINALE",
           "DI", "DAVE PERRY", None]

# --- small font texts in the code segment -----------------------------------------------------
# Redefine keys prompts: (column, y, text), right-aligned on column 18 like the English ones.
# This font takes lower case letters, like the English strings.
PROMPTS = [(9, 0x46, "sinistra:"), (11, 0x52, "destra:"), (15, 0x5E, "su:"), (14, 0x6A, "giÙ:"),
           (12, 0x76, "spada:"), (11, 0x82, "lancio:"), (12, 0x8E, "salto:"),
           (14, 0xAA, "ok (s/n)?")]


def check(d, off, old):
    if bytes(d[off:off + len(old)]) != old:
        raise SystemExit(f"ALADDIN.EXE at {off:#x}: expected {old.hex()}, found "
                         f"{bytes(d[off:off + len(old)]).hex()}")


def put(d, off, new, end=None):
    if end is not None and off + len(new) > end:
        raise SystemExit(f"text at {off:#x} is {off + len(new) - end} bytes too long")
    d[off:off + len(new)] = new


def small(text):
    """Encode for the 8x8 font: accented capitals go to their glyph slots."""
    return ''.join(ACCENT_SLOT.get(c, c) for c in text).encode('ascii')


def big(text):
    return text.translate(BIG).encode('ascii')


def data_ptr(off):
    return off - SEG_DATA


def patch_word(d, off, old, new):
    check(d, off, struct.pack('<H', old))
    d[off:off + 2] = struct.pack('<H', new)


# --- story -------------------------------------------------------------------------------------
def parse_block(d, i):
    """Original block -> list of ('t', text) / ('op', bytes); returns items and end offset."""
    items = []
    while d[i]:
        if d[i] >= 0x80:
            items.append(('op', bytes(d[i:i + 2])))
            i += 2
        else:
            j = i
            while d[j] and d[j] < 0x80:
                j += 1
            items.append(('t', bytes(d[i:j]).decode('ascii')))
            i = j
    return items, i + 1


def fit(line, width, box):
    """Pad an Italian line to the original width, centred in the original text box if it fits."""
    lo, hi = box
    if len(line) > hi - lo:
        lo, hi = 0, width
    if len(line) > width:
        raise SystemExit(f"story line too long ({len(line)} > {width}): {line}")
    lead = lo + (hi - lo - len(line)) // 2
    return ' ' * lead + line + ' ' * (width - lead - len(line))


def patch_story(d):
    for start, lines in STORY.items():
        items, end = parse_block(d, start)
        texts = [t for k, t in items if k == 't']
        if len(texts) != len(lines):
            raise SystemExit(f"story block {start:#x}: {len(texts)} lines, {len(lines)} given")
        leads = [len(t) - len(t.lstrip(' ')) for t in texts]
        ends = [len(t.rstrip(' ')) for t in texts]
        box = (min(leads), max(ends))
        out = bytearray()
        n = 0
        for kind, val in items:
            if kind == 'op':
                out += val
            else:
                out += small(fit(lines[n], len(val), box))
                n += 1
        out += b'\0'
        assert len(out) == end - start
        d[start:end] = out
    assert parse_block(d, 0x19330)[1] == STORY_END


# --- menus, levels, pause ----------------------------------------------------------------------
def menu_items(items):
    return b''.join(bytes([0x80 + c, y]) + big(t) + b'$' for c, y, t in items)


def records(spec):
    col, y, values, size = spec
    out = bytearray()
    for i, v in enumerate(values):
        rec = bytes([0x80 + col, y]) + big(v) + b'$'
        last = i == len(values) - 1
        if len(rec) > size:
            raise SystemExit(f"menu value too long: {v}")
        out += rec if last else rec.ljust(size, b'$')
    return bytes(out)


def patch_menus(d):
    base = SEG_DATA + 0x655D
    check(d, base, b'\x8bpstart  game$')
    main = menu_items(MAIN_MENU)
    opts = menu_items(OPTIONS_MENU)
    put(d, base, main + opts, SEG_DATA + 0x65C0)
    d[base + len(main) + len(opts):SEG_DATA + 0x65C0] = b'$' * (0x65C0 - 0x655D - len(main) - len(opts))
    # mov ax,0x6583 (options list) -> new place
    patch_word(d, 0x703D, 0x6583, 0x655D + len(main))

    check(d, SEG_DATA + 0x65C0, b'\x9cCeasy$$')
    put(d, SEG_DATA + 0x65C0, records(DIFFICULTY), SEG_DATA + 0x65D7)
    put(d, SEG_DATA + 0x65D7, records(CONTROLS), SEG_DATA + 0x6607)
    # on/off lists, then the level names (relocated through their pointer table)
    music, sfx = records(MUSIC), records(SFX)
    sfx_at = 0x6607 + len(music)
    put(d, SEG_DATA + 0x6607, music + sfx)
    patch_word(d, 0x7393, 0x6614, sfx_at)
    at = sfx_at + len(sfx)
    table = 0x106F0
    for i, name in enumerate(LEVELS):
        s = big(name) + b'$'
        if sum(c != ' ' for c in name) > 17:
            raise SystemExit(f"level name too long: {name}")
        old = struct.unpack_from('<H', d, table + 2 * i)[0]
        patch_word(d, table + 2 * i, old, at)
        put(d, SEG_DATA + at, s, SEG_DATA + 0x670F)
        at += len(s)
    d[SEG_DATA + at:SEG_DATA + 0x670F] = b'$' * (0x670F - at)

    # PAUSED / ABORT GAME? / redefine keys title (big font)
    check(d, SEG_DATA + 0x6810, b'\x91xPAUSED$\x8bxABORT GAME?$redefine keys$')
    put(d, SEG_DATA + 0x6812, big("PAUSA") + b'$$')
    put(d, SEG_DATA + 0x681B, big("ABBANDONI?") + b'$$')
    put(d, SEG_DATA + 0x6827, big("CAMBIA TASTI") + b'$$')
    patch_word(d, 0x6830, 0x68, 0x70)     # PAUSED x: 104 -> 112 (80 px wide instead of 96)
    patch_word(d, 0x4F4E, 0x3E, 0x43)     # ABORT GAME? x: 62 -> 67
    # Y/N answers -> S/N
    for off in (0x4F7A, 0x724C):
        check(d, off, b'\x59')
        d[off] = ord('S')


def patch_credits(d):
    start = SEG_DATA + 0x50AA
    check(d, start, b'WELL DONE$YOUNG PRINCE$\x82')
    end = d.index(b'\x82\x00', start) + 2
    out = bytearray()
    second = None
    for line in CREDITS:
        if line == "DISNEY'S":
            second = len(out)
        out += b'\x82' if line is None else big(line) + b'$'
    out += b'\x00'
    if len(out) > end - start:
        raise SystemExit(f"credits {len(out) - (end - start)} bytes too long")
    d[start:start + len(out)] = out
    d[start + len(out):end] = b'\x00' * (end - start - len(out))
    patch_word(d, 0x6EBB, 0x50D9, 0x50AA + second)


def patch_small_texts(d):
    # Redefine keys prompts (same total length as the English ones)
    start = SEG_CODE + 0x178E
    old = b'\x8dFleft:$\x8cRright:$\x8a^look up:$\x8bjcrouch:$\x8cvslash:$\x8c\x82throw:$' \
          b'\x8d\x8ejump:$\x8e\xaaok (y/n)?$'
    check(d, start, old)
    new = b''.join(bytes([0x80 + c, y]) + small(t) + b'$' for c, y, t in PROMPTS)
    if len(new) > len(old):
        raise SystemExit("key prompts too long")
    # pad inside the last string (a trailing space before '$' shows nothing)
    new = new[:-1] + b' ' * (len(old) - len(new)) + b'$'
    put(d, start, new)
    # Key names: return/space/tab/delete -> invio/spazio/tab/canc
    k = SEG_CODE + 0x122A
    check(d, k, b'return$space$tab$delete$EMMXXXX0')
    put(d, k, b'invio$spazio$tab$canc$\0\0')
    patch_word(d, 0x72BF, 0x1231, 0x1230)   # space
    # "Wait a mo..." and "loading / please wait"
    w = SEG_CODE + 0x1292
    check(d, w, b'Wait a mo...$')
    put(d, w, small("Un attimo...") + b'$')
    l = SEG_CODE + 0x1955
    check(d, l, b'\x90dloading\x8explease wait$')
    put(d, l, b'\x8ed' + small("caricamento") + b'\x90x' + small("attendi") + b'$')


def translate_exe(src):
    d = bytearray(src)
    patch_story(d)
    patch_menus(d)
    patch_credits(d)
    patch_small_texts(d)
    assert len(d) == len(src)
    return bytes(d)


# --- CSET.XUN ----------------------------------------------------------------------------------
def rle_decode(s, total):
    out = bytearray()
    i = 0
    while len(out) < total:
        c = s[i]
        if c >= 0x80:
            n = (c & 0x7F) + 1
            out += s[i + 1:i + 1 + n]
            i += 1 + n
        else:
            out += bytes([s[i + 1]]) * (c + 1)
            i += 2
    return bytes(out), i


def rle_encode(data):
    out = bytearray()
    lit = bytearray()
    i = 0

    def flush():
        while lit:
            chunk = lit[:128]
            out.append(0x80 | (len(chunk) - 1))
            out.extend(chunk)
            del lit[:128]

    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 128:
            j += 1
        if j - i >= 3:
            flush()
            out += bytes([j - i - 1, data[i]])
            i = j
        else:
            lit.append(data[i])
            i += 1
    flush()
    return bytes(out)


def glyph_bytes(rows):
    out = bytearray()
    for r in rows:
        v = [0 if c == '.' else int(c, 16) for c in r]
        out += bytes((v[x] << 4) | v[x + 1] for x in range(0, 8, 2))
    return bytes(out)


def accent_glyph(ch):
    base = {'À': 'A', 'È': 'E', 'É': 'E', 'Ì': 'I', 'Ò': 'O', 'Ù': 'U'}[ch]
    return glyph_bytes((ACUTE if ch == 'É' else GRAVE) + ["........"] + BODY[base])


def translate_cset(src):
    hsize, count, _ = struct.unpack_from('<3H', src, 0)
    ents = [struct.unpack_from('<3H', src, 6 + 6 * i) for i in range(count)]
    raw, used = rle_decode(src[hsize:], sum(e[2] for e in ents))
    tail = src[hsize + used:]
    if count != len(CSET_ORDER) or any(e[:2] != (8, 8) for e in ents):
        raise SystemExit("CSET.XUN: unexpected layout")
    raw = bytearray(raw)
    for ch, slot in ACCENT_SLOT.items():
        i = CSET_ORDER.index(slot)
        raw[i * 32:(i + 1) * 32] = accent_glyph(ch)
    return src[:hsize] + rle_encode(bytes(raw)) + tail
