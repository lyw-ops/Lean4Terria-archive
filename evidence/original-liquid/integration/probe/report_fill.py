"""Fill the __TABLE__ / __TIMING__ / __PERF__ placeholders of ../REPORT.md from ../compare.json."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(H, "..", "compare.json")))
ZH = {"idle": "无编辑，读档后的全图队列", "pond_a_shaft": "池塘 A（x 2013–2033, y 308–317）底下挖 3×4 竖井",
      "pond_b_breach": "池塘 B（x 2327–2342, y 321–325）从洞穴挖 7 格隧道进入", "lava_meadow": "地表草地（x 2060–2063）倒一桶岩浆",
      "rejected_pond_b_y322": "被弃用的 B 挖法：y 322（连带钟乳石、土堆）", "rejected_pond_b_y324": "被弃用的 B 挖法：y 324（支撑两格石笋）"}
order = ["idle", "pond_a_shaft", "pond_b_breach", "lava_meadow", "rejected_pond_b_y322", "rejected_pond_b_y324"]
rows.sort(key=lambda r: order.index(r["name"]) if r["name"] in order else 99)
t = ["| 夹具 | 内容 | 记录 | 结果 | 核对格 | 队列与缓冲槽 | 逐刻改动格 | 游戏随机抽取 | Lean 每刻中位 / p95 / 最大 |", "|---|---|---:|---|---:|---:|---:|---:|---|"]
for r in rows:
    res = "全部一致" if r["match"] else "首次分歧：%s [%s]" % (r["first_divergence"]["tag"], r["first_divergence"]["field"])
    tm = r["timing"]
    t.append("| `%s` | %s | %d | %s | %s | %s | %s | %d | %d / %d / %d µs |" % (r["name"], ZH.get(r["name"], ""), r["records"], res,
             format(r["cells_compared"], ","), format(r["queue_and_buffer_slots_compared"], ","), format(r["tick_changed_cells"], ","),
             r["rng_draws_play"], tm["tick_us_median"], tm["tick_us_p95"], tm["tick_us_max"]))
t.append("")
t.append("记录 = 6 个读档和编辑阶段（raw、quickwater、watercheck1、settle、watercheck2、edits）+ 每刻 1 条。每条依次核对改动格、完整队列（x、y、kill、delay）、缓冲、7 个静态量和随机抽取次数。")
main = [r for r in rows if r["name"] in ("pond_a_shaft", "pond_b_breach")]
timing = "；".join("%s 中位 %d µs、p95 %d µs、最大 %d µs" % (r["name"], r["timing"]["tick_us_median"], r["timing"]["tick_us_p95"], r["timing"]["tick_us_max"]) for r in main)
tm = main[0]["timing"]
perf = "\n".join([
    "- 测量环境：本机 Apple Silicon，Lean 编译版 `replay/.lake/build/bin/liquid-int`。每刻计时包含一次 `UpdateLiquid` 和把改动写回 RLE 的 `takeChanges`。一刻相当于 2 个游戏帧（60 帧/秒时为 33.3 ms）。",
    "- " + timing + "。`idle` 读档后队列为空，每刻约 0 µs。",
    "- 读档（只计液体初始化）：解码 `.wld` 约 %d ms；`QuickWater` %d ms、第一次 `WaterCheck` %d ms、沉降与第二次 `WaterCheck` %d ms，共约 %d ms。`QuickWater` 对 28 万个液体格逐个执行 `SettleWaterAt`，经覆盖层读写，是可以继续优化的部分。" % (
        tm["decode_ms"], tm["quickwater_ms"], tm["watercheck1_ms"], tm["settle_and_watercheck2_ms"], tm["load_liquids_ms"]),
    "- 运行结束时覆盖层只剩约 %d 个格（流动中的液体和队列标记）。其余格都已写回 RLE。" % tm["overlay_cells_end"],
    "- 原版宿主每个夹具（读档两次 + 300 刻全图差异导出）约 10 秒。"])
p = os.path.join(H, "..", "REPORT.md"); s = open(p).read()
s = s.replace("__TABLE__", "\n".join(t)).replace("__TIMING__", timing).replace("__PERF__", perf)
open(p, "w").write(s); print("filled")
