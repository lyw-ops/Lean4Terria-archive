#!/usr/bin/env python3
"""Private host and read-back helpers derived from the validated desktop opening probe."""
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
probe = root.parent / "original-angry-bones" / "probe"
sys.path[:0] = [str(root), str(probe), str(probe / "tools")]
from cil_probe import Assembly, T_METHOD, T_TYPEREF, find_method
from fullworld import GUC0, LOAD_SEED
from droplib import client_init
from craftlib import sets
from forestlib import CStream, WHO, bstr, cells2, npc_reg, player_reg, regf, regidx, regstr, regval, rng_capture, sf2reg
from placelib import draws_between
from safeio import TEMPLATE, WORLD, copy_tree, exclusive, native_process, private_run, regular, sha
from wld_probe import R, parse_file_header, parse_world_header

MARK_MAX = -140012
MARK_RANGE = -140013
RESOURCES = Path("Probe.app/Contents/Resources")
CLOCK = dict(time="f64", dayTime="bool", moonPhase="i32",
             raining="bool", bloodMoon="bool", eclipse="bool", slimeRain="bool", invasionType="i32")
SEED42_SHA = "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652"


def parse_world(data):
    reader = R(data)
    fmt = parse_file_header(reader)
    assert reader.p == fmt["section_offsets_raw"][0]
    header, offsets = parse_world_header(reader)
    assert reader.p == fmt["section_offsets_raw"][1]
    return fmt, header, offsets


SOURCE_IMAGE="Terraria.exe"

def make_host(run):
    private = run / "host"
    copy_tree(TEMPLATE / "host", private, template=True)
    target = private / RESOURCES / "TerrariaServer.exe"
    from safeio import RESOURCES as INSTALLED_RESOURCES
    target.unlink()
    exclusive(target,regular(INSTALLED_RESOURCES/SOURCE_IMAGE).read_bytes())
    exclusive(run/"original-source.exe",regular(INSTALLED_RESOURCES/SOURCE_IMAGE).read_bytes())
    return private


def snapshot(s, label, register, attributes):
    for name, kind in attributes.items():
        register(s)
        regf(s, name)
        if kind == "f64":
            s.b += bytes([82, 6])
            s.plan.append((f"{label}.{name}", "<Q"))
        else:
            regval(s, f"{label}.{name}", kind)


def scan(s, label):
    player_reg(s)
    s.callm2(label + ".scan", "reg", "UpdateSceneMetrics", [])
    player_reg(s)
    s.callm2(label + ".metrics", "reg", "get_SceneMetrics", [], ret="reg")
    s.callm2(label + ".town", "reg", "get_TownNPCCount", [], ret="i32")


def clock(s, prefix):
    for name, kind in CLOCK.items():
        s.gets(f"{prefix}.{name}", "Terraria.Main", name, kind)
