"""Print the original executed AI instructions for one captured NPC update."""
from pathlib import Path
import argparse
import json
import re

BASE = Path(__file__).resolve().parent


def route(record):
    style = record["before"]["aiStyle"]
    file = BASE / "il" / ("NPC.AI_002_FloatingEye.il" if style == 2 else "NPC.AI_003_Fighters.il")
    instructions = []
    for line in file.read_text().splitlines():
        match = re.match(r"\s+IL_([0-9a-f]+) (\S+)(.*)", line)
        if match:
            addr, op, operand = match.groups()
            instructions.append((int(addr, 16), op, operand, line))
    blocks = {0}
    for i, (address, op, operand, _) in enumerate(instructions[:-1]):
        targets = re.findall(r"IL_([0-9a-f]+)", operand)
        if targets:
            blocks.update(int(a, 16) for a in targets)
            if op != "br" and op != "br.s" and not op.startswith("leave"):
                blocks.add(instructions[i + 1][0])
    parts = {}
    for addr, op, operand, line in instructions:
        if addr in blocks:
            part = parts.setdefault(addr, [])
        part.append((addr, op, operand, line))
    return [line for b in [0] + record["blocks"] for line in parts[b]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("tick", type=int)
    parser.add_argument("--slot", type=int)
    parser.add_argument("--writes", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.native.read_bytes())
    frame = next(r for r in data["rows"] if r["tick"] == args.tick)
    npc = next(n for n in frame["npcs"] if args.slot is None or n["before"]["whoAmI"] == args.slot)
    for _, op, operand, line in route(npc):
        if not args.writes or op.startswith(("stfld", "stelem", "call")):
            print(line)
