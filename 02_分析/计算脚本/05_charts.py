# -*- coding: utf-8 -*-
"""
题目G —— 可视化出图（6 张，150dpi，宽≥1200px）
作者：毕鑫宇（学号：202471002）
口径：全部金额为下单日汇率折算的人民币；图注写明口径与时间范围。
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

ROOT = Path(__file__).resolve().parents[2]
MID = ROOT / "02_分析" / "中间结果"
OUT = MID / "charts"
OUT.mkdir(exist_ok=True)

plat = pd.read_csv(MID / "platform_summary.csv", encoding="utf-8-sig")
cat = pd.read_csv(MID / "category_summary.csv", encoding="utf-8-sig")
lc = pd.read_csv(MID / "lifecycle_stage.csv", encoding="utf-8-sig")
sc = pd.read_csv(MID / "product_scorecard.csv", encoding="utf-8-sig")
enr = pd.read_csv(MID / "sales_enriched.csv", encoding="utf-8-sig")
C1, C2, C3 = "#4472C4", "#ED7D31", "#70AD47"
NOTE = "口径：下单日汇率折算人民币；时间范围 2025-06 至 2026-11"

# ---------- 图1 三平台 GMV 对比 ----------
fig, ax = plt.subplots(figsize=(9, 5.2))
b = ax.bar(plat["platform"], plat["gmv_cny"] / 10000, color=[C1, C3, C2], width=0.55)
ax.bar_label(b, fmt="%.1f", padding=3)
ax.set_ylabel("GMV（万元人民币）"); ax.set_xlabel("销售平台")
ax.set_title("图1 三平台 GMV 对比（人民币口径）")
ax.set_ylim(0, plat["gmv_cny"].max() / 10000 * 1.15)
fig.text(0.01, 0.01, NOTE, fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图1_三平台GMV对比.png"); plt.close()

# ---------- 图2 月度 GMV 趋势 ----------
m = enr.groupby(["ym", "platform"])["gmv_cny"].sum().unstack().fillna(0) / 10000
fig, ax = plt.subplots(figsize=(10.5, 5.2))
for p, c in zip(plat["platform"], [C1, C3, C2]):
    ax.plot(m.index, m[p], marker="o", ms=3.5, lw=1.6, label=p, color=c)
ax.set_ylabel("月度 GMV（万元人民币）"); ax.set_xlabel("月份")
ax.set_title("图2 三平台月度 GMV 趋势")
ax.tick_params(axis="x", rotation=45); ax.legend(); ax.grid(alpha=.25)
fig.text(0.01, 0.01, NOTE, fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图2_月度GMV趋势.png"); plt.close()

# ---------- 图3 生命周期阶段分布 ----------
order = ["成长期", "成熟期", "衰退期", "导入期"]
vc = lc["stage"].value_counts().reindex(order).fillna(0)
fig, ax = plt.subplots(figsize=(8.5, 5.2))
b = ax.bar(vc.index, vc.values, color=[C3, C1, "#C0504D", "#A5A5A5"], width=0.55)
ax.bar_label(b, fmt="%.0f", padding=3)
ax.set_ylabel("商品数量（个）"); ax.set_xlabel("生命周期阶段")
ax.set_title("图3 商品生命周期阶段分布（共 60 个商品，2026-11 快照）")
ax.set_ylim(0, vc.max() * 1.18)
fig.text(0.01, 0.01, "规则：近3月均GMV较前3月增长≥15%为成长期，下降≥15%且低于峰值80%为衰退期",
         fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图3_生命周期阶段分布.png"); plt.close()

# ---------- 图4 退款率与广告占比对比 ----------
fig, ax = plt.subplots(figsize=(9.5, 5.2))
x = np.arange(len(plat)); w = 0.34
b1 = ax.bar(x - w/2, plat["return_rate"] * 100, w, label="退款率", color=C1)
b2 = ax.bar(x + w/2, plat["ad_ratio"] * 100, w, label="广告占比", color=C2)
ax.bar_label(b1, fmt="%.2f%%", padding=3, fontsize=9)
ax.bar_label(b2, fmt="%.2f%%", padding=3, fontsize=9)
ax.set_xticks(x, plat["platform"]); ax.set_ylabel("比率（%）"); ax.set_xlabel("销售平台")
ax.set_title("图4 三平台退款率与广告占比对比")
ax.legend(); ax.set_ylim(0, max(plat["return_rate"].max(), plat["ad_ratio"].max()) * 100 * 1.35)
fig.text(0.01, 0.01, NOTE + "；退款率为件数口径", fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图4_退款率与广告占比对比.png"); plt.close()

# ---------- 图5 品类 GMV 与毛利率 ----------
fig, ax = plt.subplots(figsize=(9.5, 5.2))
b = ax.bar(cat["category"], cat["gmv_cny"] / 10000, color=C1, width=0.55, label="GMV（万元）")
ax.bar_label(b, fmt="%.0f", padding=3, fontsize=9)
ax2 = ax.twinx()
ax2.plot(cat["category"], cat["gross_margin"] * 100, color=C2, marker="o", lw=1.8, label="毛利率")
for xi, yi in zip(cat["category"], cat["gross_margin"] * 100):
    ax2.annotate(f"{yi:.1f}%", (xi, yi), textcoords="offset points", xytext=(0, 8),
                 ha="center", fontsize=9, color=C2)
ax.set_ylabel("GMV（万元人民币）"); ax2.set_ylabel("毛利率（%）")
ax.set_xlabel("品类"); ax.set_title("图5 各品类 GMV 与毛利率对比")
ax2.set_ylim(cat["gross_margin"].min() * 100 * 0.9, cat["gross_margin"].max() * 100 * 1.08)
fig.text(0.01, 0.01, NOTE, fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图5_品类GMV与毛利率.png"); plt.close()

# ---------- 图6 Top10 选品评分 ----------
top = sc.sort_values("score", ascending=False).head(10).iloc[::-1]
labels = top["platform"] + " " + top["product_id"]
fig, ax = plt.subplots(figsize=(9.5, 5.6))
b = ax.barh(labels, top["score"], color=C1, height=0.6)
ax.bar_label(b, fmt="%.1f", padding=3, fontsize=9)
ax.set_xlabel("选品综合评分（满分100）"); ax.set_ylabel("平台 × 商品")
ax.set_title("图6 选品综合评分 Top10（商品×平台）")
ax.set_xlim(0, 108)
fig.text(0.01, 0.01, "评分=规模20+毛利30+退款20+广告效率15+周转15；无库存快照SKU周转项按0处理",
         fontsize=8, color="#555")
plt.tight_layout(rect=[0, 0.03, 1, 1]); plt.savefig(OUT / "图6_Top10选品评分.png"); plt.close()

print("6 张图已输出至", OUT)
for f in sorted(OUT.glob("*.png")):
    print(" ", f.name, f.stat().st_size // 1024, "KB")
