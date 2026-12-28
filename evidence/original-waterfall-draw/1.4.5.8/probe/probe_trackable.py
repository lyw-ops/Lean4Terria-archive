"""SoundID.GetTrackableLegacySoundPath(style) for the Chester sounds (LegacySoundStyle type 42)."""
from projlib import *
s = CStream(); setup_native(s, [], 2055, 296)
for k in (251, 252, 253, 254):
    s.callm2("p%d" % k, "static", "GetTrackableLegacySoundPath", [("i32", k)], ret="str", static_type="Terraria.ID.SoundID")
res, _ = run_named("probe_trackable", s)
for t, v in res: print(t, v.get("ret") if isinstance(v, dict) else v)
