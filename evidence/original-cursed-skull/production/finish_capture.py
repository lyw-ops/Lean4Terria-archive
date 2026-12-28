"""Serialize an already completed native run after correcting a read-back label."""
import sys
from pathlib import Path
from argparse import Namespace
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import session_capture as m
run=Path(sys.argv[1]).resolve()
world=run/'dungeon.wld'
assert run.parent==Path(__file__).resolve().parent and not (run/'native.json').exists()
m.fixture_copy=lambda run,source:(world,m.parse_world(world.read_bytes())[1])
m.make_host=lambda run:run/'host'
m.add_instrumentation=lambda run,host:None
m.native_process=lambda host,run,commands:((run/'result.bin').read_bytes(),(run/'trace.txt').read_text())
m.capture(run,Namespace(world=str(world),player=(3438,713),frames=2400))
