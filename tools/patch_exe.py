"""Patches ALADDIN.EXE (GOG build, 156024 bytes) so the game starts without the manual word check.

    python tools/patch_exe.py <ALADDIN.EXE in> <ALADDIN.EXE out>

The GOG build still shows the copy protection screen (page, paragraph and word number of the manual) and waits
for a word; GOG had already made the comparison always succeed (1318:1B57 and 1318:1B6B are JMPs). The patch
jumps from the start of the question loop (1318:1A46, after the font and buffers are set up) straight to the
success path (1318:1B94: clears the screen, prints "loading", returns AX = 0).
"""
import hashlib
import sys

GOG_MD5 = "25b3f939803d8195874c61a486aadf68"
HEADER = 0x800                      # MZ header size (128 paragraphs)
SEG_1318 = HEADER + 0x318 * 16      # file offset of segment 1318
PATCHES = [
    # (segment offset, original bytes, new bytes, what)
    (0x1A46, bytes.fromhex("e8a501"), bytes.fromhex("e94b01"), "call 1BEE (draw question) -> jmp 1B94 (success)"),
]


def patch_file(src, dst):
    data = bytearray(open(src, "rb").read())
    if hashlib.md5(data).hexdigest() != GOG_MD5:
        sys.exit(f"{src}: not the GOG ALADDIN.EXE (MD5 {hashlib.md5(data).hexdigest()})")
    for off, old, new, what in PATCHES:
        pos = SEG_1318 + off
        if data[pos:pos + len(old)] != old:
            sys.exit(f"1318:{off:04X}: unexpected bytes {data[pos:pos + len(old)].hex()}")
        data[pos:pos + len(new)] = new
        print(f"ALADDIN.EXE 1318:{off:04X} {what}")
    open(dst, "wb").write(data)


def main():
    patch_file(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
