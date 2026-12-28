from capture import *
M = ("px", 33000, 4650)
o = run("pilot_voidlens", [(0, 4131, 1)], [("settle", (), M, 5), ("use", {"MouseLeft"}, M, 1), ("idle", (), M, 70)], slots=(0,), interact=[(0, "VoidLens")])
show(o, every=10)
