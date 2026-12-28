"""Print the Markdown results table of REPORT.md from compare.json (+ the vanilla captures)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(HERE, "compare.json")))
ZH = {
    "fall_shaft": "一格满水下落 6 格，落地后在 5 格宽的地面上摊开",
    "spread_flat": "一格满水在 25 格宽的地面上摊开（2/3/4/5/7 格平均、少于 3 的偏置、蒸发）",
    "small_amounts": "地面上孤立的 1、2、12、40 份（DelWater 的 <2、<20 分支）",
    "pool_rest": "静止的 6×3 饱和水池：kill 计数与移出队列",
    "dam_break": "3×4 满水柱放入 12 格宽的空腔",
    "dam_break_reverse": "同上地形，按行优先的逆序播种（帧序与队列顺序）",
    "platform": "水穿过一排木平台，落在石头上",
    "slopes_halfbricks": "水池在石斜坡和半砖间摊开（Liquid 视为实心）",
    "actuated": "一排被促动的石块对液体不算实心",
    "create_on_254": "满水格下方是 254：下落量 1 时源格不减（凭空多 1）",
    "random_254": "三格平均取整到 254 时抽取 Next(30)",
    "lava_spread": "13 格宽地面上的岩浆：两次更新之间等待 5 次，LavaCheck",
    "honey_spread": "13 格宽地面上的蜂蜜：两次更新之间等待 10 次，HoneyCheck",
    "water_lava_contact": "水与岩浆接触：LiquidCheck 生成黑曜石 56",
    "water_honey_contact": "水与蜂蜜接触：LiquidCheck 生成蜂蜜块 229",
    "queue_slices": "curMaxLiquid 35、cycles 7：每次处理 5 项（队列分片；峰值 27，未达缓冲门槛）",
    "buffer_overflow": "curMaxLiquid 14、cycles 7：每次处理 2 项，超出 curMaxLiquid − 1 的 AddWater 转入 LiquidBuffer",
    "quick_settle": "quickSettle（cycles 1、curMaxLiquid = maxLiquid，同 Main.DoUpdate）",
    "bucket_seed": "用 WorldGen.SquareTileFrame 播种（同水桶），而非直接 AddWater",
    "underworld_evap": "地狱分界线以下的水每次更新少 2",
    "shimmer_spread": "微光：无等待，ShimmerCheck",
    "real_pond_shaft": "种子 42 真实地形：在地表水池（x 2013–2033, y 308–317）底下挖出 3×4 的空腔",
    "real_pond_channel": "种子 42 真实地形：在 y 315 挖 12 格水渠，把水池引入东侧洞穴",
}
print("| 场景 | 说明 | 液体刻 | 结果 | 逐帧一致 | 核对格 | 队列槽 | 随机抽取 | 液体总量 |")
print("|---|---|---:|---|---:|---:|---:|---:|---|")
tf = tc = tq = 0
for r in rows:
    ok = "一致" if r["match"] else "分歧：第 %d 刻 %s" % (r["first_divergence"]["tick"], r["first_divergence"]["field"])
    print("| `%s` | %s | %d | %s | %d/%d | %s | %s | %d | %d → %d |" % (
        r["name"], ZH.get(r["name"], r["note"]), r["ticks"], ok, r["frames_matched"], r["ticks"] + 1,
        format(r["cells_compared"], ","), format(r["queue_slots_compared"], ","), r["rng_draws_vanilla"], *r["liquid_total_vanilla"]))
    tf += r["frames_matched"]; tc += r["cells_compared"]; tq += r["queue_slots_compared"]
print()
print("合计：%d 个场景，%s 帧（含第 0 刻），%s 个格状态，%s 个队列槽。" % (len(rows), format(tf, ","), format(tc, ","), format(tq, ",")))
