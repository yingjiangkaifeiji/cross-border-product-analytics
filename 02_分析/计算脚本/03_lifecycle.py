# -*- coding: utf-8 -*-
"""
题目G —— 生命周期四阶段划分（规则法，商品级）
作者：毕鑫宇（学号：202471002）
划分依据（快照：最近一个月 2026-11）：
  导入期：上架后前 3 个月（本快照下无商品落入，方法保留）
  成长期：近 3 个月均 GMV 较前 3 个月增长 g ≥ +15%
  衰退期：g ≤ −15% 且近 3 个月均 GMV 不高于历史峰值(3月滚动)的 80%
  成熟期：其余（高位平稳）
另做阈值敏感性（±5 个百分点）检验分类稳健性。
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MID = ROOT / "02_分析" / "中间结果"
products = pd.read_csv(ROOT / "01_数据" / "清洗后数据" / "products_clean.csv",
                       encoding="utf-8-sig", parse_dates=["launch_date"])
s = pd.read_csv(MID / "sales_enriched.csv", encoding="utf-8-sig", parse_dates=["date"])

m = s.groupby(["product_id", "ym"])["gmv_cny"].sum().unstack().fillna(0)
recent3 = m.iloc[:, -3:].mean(axis=1)
prior3 = m.iloc[:, -6:-3].mean(axis=1)
peak = m.T.rolling(3).mean().max(axis=0)  # 历史最高 3 月滚动均值

out = pd.DataFrame({
    "product_id": m.index,
    "recent3_gmv": recent3.values,
    "prior3_gmv": prior3.values,
    "peak3_gmv": peak.values,
})
out["growth_g"] = out["recent3_gmv"] / out["prior3_gmv"] - 1
out["vs_peak"] = out["recent3_gmv"] / out["peak3_gmv"]
out = out.merge(products[["product_id", "category", "launch_date"]], on="product_id")

snapshot = pd.Timestamp(s["date"].max())
months_since_launch = ((snapshot.year - out["launch_date"].dt.year) * 12
                       + (snapshot.month - out["launch_date"].dt.month))

def classify(g, rp, age, thr=0.15):
    if age < 3:
        return "导入期"
    if g >= thr:
        return "成长期"
    if g <= -thr and rp <= 0.8:
        return "衰退期"
    return "成熟期"

out["stage"] = [classify(g, rp, age) for g, rp, age in zip(
    out["growth_g"], out["vs_peak"], months_since_launch)]
out = out.sort_values(["stage", "product_id"])
out.to_csv(MID / "lifecycle_stage.csv", index=False, encoding="utf-8-sig")

# ---------- 阈值敏感性 ----------
rows = []
for thr in (0.10, 0.15, 0.20):
    lbl = [classify(g, rp, age, thr) for g, rp, age in zip(
        out["growth_g"], out["vs_peak"], months_since_launch)]
    vc = pd.Series(lbl).value_counts()
    rows.append({"阈值": thr,
                 "成长期": vc.get("成长期", 0), "成熟期": vc.get("成熟期", 0),
                 "衰退期": vc.get("衰退期", 0), "导入期": vc.get("导入期", 0)})
sens = pd.DataFrame(rows)
base_stage = out.set_index("product_id")["stage"]
changes = {}
for thr in (0.10, 0.20):
    lbl = pd.Series([classify(g, rp, age, thr) for g, rp, age in zip(
        out["growth_g"], out["vs_peak"], months_since_launch)], index=out["product_id"])
    changes[f"阈值{thr}翻转商品数"] = int((lbl != base_stage).sum())
sens.to_csv(MID / "lifecycle_sensitivity.csv", index=False, encoding="utf-8-sig")

print(out["stage"].value_counts().to_string())
print("\n", sens.to_string(index=False))
print("\n敏感性：", changes)
