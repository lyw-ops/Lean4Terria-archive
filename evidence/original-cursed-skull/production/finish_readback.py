"""Validate and serialize an already completed native read-back, without rerunning it."""
from contextlib import contextmanager
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import readback as m
from safeio import ROOT,checked,exclusive
run=max((p for p in ROOT.glob('readback-*') if p.is_dir() and (p/'result.bin').is_file()),key=lambda p:p.stat().st_mtime)
@contextmanager
def completed(_):
 yield run
m.private_run=completed
m.make_host=lambda _:run/'host'
m.native_process=lambda host,run,commands:((run/'result.bin').read_bytes(),(run/'trace.txt').read_text())
def reuse(path,data):
 if path.exists():assert checked(path).read_bytes()==data
 else:exclusive(path,data)
m.exclusive=reuse
m.main()
print('completed native run:',run)
