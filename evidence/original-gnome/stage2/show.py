import re, sys
f, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
for line in open(f):
    m = re.match(r"IL_([0-9a-f]+):", line)
    if m and a <= int(m.group(1), 16) <= b:
        print(re.sub(r"(Microsoft\.Xna\.Framework\.|System\.|Terraria\.)", "", line.rstrip()))
