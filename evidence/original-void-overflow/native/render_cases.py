#!/usr/bin/env python3
"""work/case_*.json -> ../1.4.5.8/cases.md : per case, the frames where GrabItems acted, as GetItem before | after columns."""
import json, glob
def fmt_store(lst, n=None):
    return ", ".join("%d:%d×%d%s" % (e[0], e[1], e[2], "".join(" " + x for x in e[3:] if isinstance(x, str))) for e in lst) or "—"
def diff(a, b):
    da = {x[0]: x for x in a}; db = {x[0]: x for x in b}
    ks = [k for k in sorted(set(da) | set(db)) if da.get(k) != db.get(k)]
    return [da.get(k) for k in ks if da.get(k)], [db.get(k) for k in ks if db.get(k)], ks
L = ["# 拾取溢出逐帧对照（原版 1.4.5.8，GetItem 前后分栏）", "",
     "每行一帧（或一次帧间直接调用 `PickupItem`）。**前**＝该帧 `Player.Update` 之前的快照，**后**＝`Update` 之后、`UpdateWorld_Items` 之前。",
     "`latch` 为 `IsVoidVaultEnabled`（后一列是本帧 `GrabItems` 实际使用的值），`uvb` 为 `useVoidBag()`。",
     "背包/虚空保险库只列有变化的格子（`槽:物品×数量`）。`ItemSpace` 为后一列快照对仍在地上的物品重算的结果（物品已被拾取时不列）。", ""]
for path in sorted(glob.glob("work/case_*.json")):
    c = json.load(open(path))
    L += ["## %s" % c["case"], "", c["note"] + ("（可达性：%s）" % c["reachability"] if c["reachability"] != "normal play" else ""), "",
          "| 帧 | 列 | latch 前→后 | uvb 前 | 背包 前 | 背包 后 | 保险库 前 | 保险库 后 | 地上 前 | 地上 后 | ItemSpace 后 | 被吸 |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in c["ticks"]:
        cols = ([("直接 PickupItem", t["direct_pickup"]["pre"], t["direct_pickup"]["post"])] if "direct_pickup" in t else []) + [("帧", t["pre"], t["post"])]
        for name, pre, post in cols:
            ia, ib, ik = diff(pre["inventory"], post["inventory"]); va, vb, vk = diff(pre["bank4"], post["bank4"])
            ground_changed = pre["world_items"] != post["world_items"]
            grabbed = [post.get("w%d" % i, {}).get("beingGrabbed") for i in t.get("watched_world_items", [0]) if any(x[0] == i for x in post["world_items"])]
            if not (ik or vk or ground_changed or any(grabbed) or t.get("events_before") or pre["IsVoidVaultEnabled"] != post["IsVoidVaultEnabled"]): continue
            isp = "; ".join("%s/%s" % ("T" if post["w%d" % i]["ItemSpace"]["CanTakeItem"] else "F", "V" if post["w%d" % i]["ItemSpace"]["ItemIsGoingToVoidVault"] else "-")
                            for i in t.get("watched_world_items", [0]) if any(x[0] == i for x in post["world_items"])) or "—"
            ev = (" ← " + "；".join(t["events_before"])) if t.get("events_before") and name == "帧" else ""
            L.append("| %d%s | %s | %s→%s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t["t"], ev, name, "T" if pre["IsVoidVaultEnabled"] else "F", "T" if post["IsVoidVaultEnabled"] else "F", "T" if pre["useVoidBag"] else "F",
                fmt_store(ia), fmt_store(ib), fmt_store(va), fmt_store(vb),
                ", ".join("%d:%d×%d" % tuple(x) for x in pre["world_items"]) or "—", ", ".join("%d:%d×%d" % tuple(x) for x in post["world_items"]) or "—",
                isp, ",".join("是" if g else "否" for g in grabbed) or "—"))
    L.append("")
open("../1.4.5.8/cases.md", "w").write("\n".join(L) + "\n")
print(len(L), "lines")
