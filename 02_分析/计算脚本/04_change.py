# -*- coding: utf-8 -*-
"""
题目G —— 第三步：变更单 CR-G-01 响应（v2）
作者：毕鑫宇（学号：202471002）
变更一：并入 TikTokShop-UK 2026-12~2027-02 增量（含铺货期 0 销量）
变更二：GBP 单月波动 >8%（2027-01 月末 9.1→10.101，+11%）
变更三：退款归属由“退款发生月”改为“原订单下单月”
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "01_数据" / "清洗后数据"
MID = ROOT / "02_分析" / "中间结果"
BASE_PKG = ROOT.parent / "_extract"
INC = BASE_PKG / "期末大作业交付包_24级电商（商务智能方向）班" / "24级电商（商务智能方向）班" \
      / "02_教师分阶段发放" / "题目G_第三步增量数据"

products = pd.read_csv(CLEAN / "products_clean.csv", encoding="utf-8-sig", parse_dates=["launch_date"])
fx_base = pd.read_csv(CLEAN / "fx_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
sales_base = pd.read_csv(CLEAN / "sales_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
returns = pd.read_csv(CLEAN / "returns_clean.csv", encoding="utf-8-sig",
                      parse_dates=["order_date", "return_date"])

# ---------- 变更一：合并增量销售与增量汇率 ----------
sales_ext = pd.read_csv(INC / "sales_daily_tiktok_ext.csv", encoding="utf-8-sig", parse_dates=["date"])
fx_ext = pd.read_csv(INC / "fx_rates_ext.csv", encoding="utf-8-sig", parse_dates=["date"])
assert sales_ext["sale_id"].isin(sales_base["sale_id"]).sum() == 0
# 增量沿用同款异码映射
sales_ext["product_id_raw"] = sales_ext["product_id"]
sales_ext["product_id"] = sales_ext["product_id"].replace({"P005B": "P005"})
# 铺货期 0 销量单独标记
sales_ext["is_stockout"] = (sales_ext["units"] == 0).astype(int)
sales_ext["ramp_zero"] = (sales_ext["units"] == 0).astype(int)
sales_base["ramp_zero"] = 0
sales_all = pd.concat([sales_base, sales_ext], ignore_index=True)
fx_all = pd.concat([fx_base, fx_ext], ignore_index=True)

# ---------- 统一折算（下单日汇率） ----------
s = sales_all.merge(fx_all, on=["date", "currency"], how="left")
assert s["rate_to_cny"].isna().sum() == 0
s["gmv_cny"] = s["revenue_local"] * s["rate_to_cny"]
s["ad_cny"] = s["ad_spend_local"] * s["rate_to_cny"]
s = s.merge(products[["product_id", "category", "cost_cny", "product_name"]], on="product_id", how="left")
s["cogs_cny"] = s["units"] * s["cost_cny"]
s["ym"] = s["date"].dt.to_period("M").astype(str)

# ---------- 退货封顶（同 02 逻辑） ----------
unit_val = s[["sale_id", "gmv_cny", "units"]].copy()
unit_val["unit_gmv_cny"] = np.where(unit_val["units"] > 0,
                                    unit_val["gmv_cny"] / unit_val["units"], 0)
returns["platform"] = returns["sale_id"].map(sales_all.set_index("sale_id")["platform"])
cap = sales_all.set_index("sale_id")["units"]
r = returns.merge(unit_val[["sale_id", "unit_gmv_cny"]], on="sale_id", how="left")
raw_cum = r.groupby("sale_id")["units"].sum()
factor = (cap.reindex(raw_cum.index, fill_value=0) / raw_cum).clip(upper=1).fillna(0)
r["cap_factor"] = r["sale_id"].map(factor)
r["units"] = r["units"] * r["cap_factor"]
r["return_cny"] = r["units"] * r["unit_gmv_cny"]
r["category"] = r["product_id"].map(products.set_index("product_id")["category"])
r["return_cost_cny"] = r["units"] * r["product_id"].map(
    products.set_index("product_id")["cost_cny"])
r["order_ym"] = r["order_date"].dt.to_period("M").astype(str)
r["return_ym"] = r["return_date"].dt.to_period("M").astype(str)

# ---------- 变更三：v2 按下单月归属聚合 ----------
def monthly(basis):
    rcol = "return_ym" if basis == "return_month" else "order_ym"
    rg = r.groupby(["platform", "product_id", rcol]).agg(
        return_units=("units", "sum"), return_cny=("return_cny", "sum")).reset_index()
    rg = rg.rename(columns={rcol: "ym"})
    g = s.groupby(["platform", "product_id", "ym"]).agg(
        units=("units", "sum"), gmv_cny=("gmv_cny", "sum"), ad_cny=("ad_cny", "sum"),
        cogs_cny=("cogs_cny", "sum")).reset_index()
    g = g.merge(rg, on=["platform", "product_id", "ym"], how="left").fillna(
        {"return_units": 0, "return_cny": 0})
    cm = products.set_index("product_id")["cost_cny"]
    g["net_gmv_cny"] = g["gmv_cny"] - g["return_cny"]
    g["return_rate"] = np.where(g["units"] > 0, g["return_units"] / g["units"], np.nan)
    g["ad_ratio"] = np.where(g["gmv_cny"] > 0, g["ad_cny"] / g["gmv_cny"], np.nan)
    g["gross_profit_cny"] = g["net_gmv_cny"] - g["ad_cny"] - (
        g["cogs_cny"] - g["return_units"] * g["product_id"].map(cm))
    g["gross_margin"] = np.where(g["net_gmv_cny"] > 0,
                                 g["gross_profit_cny"] / g["net_gmv_cny"], np.nan)
    return g

mpp_v2 = monthly("order_month")
mpp_v2.to_csv(MID / "monthly_product_platform_v2.csv", index=False, encoding="utf-8-sig")
s.to_csv(MID / "sales_enriched_v2.csv", index=False, encoding="utf-8-sig")

# ---------- v2 平台汇总（仅对比同口径全期，含新增3个月） ----------
def slr(by):
    g = s.groupby(by).agg(units=("units", "sum"), gmv_cny=("gmv_cny", "sum"),
                          ad_cny=("ad_cny", "sum"), cogs_cny=("cogs_cny", "sum")).reset_index()
    rg = r.groupby(by).agg(return_units=("units", "sum"), return_cny=("return_cny", "sum"),
                           return_cost=("return_cost_cny", "sum")).reset_index()
    g = g.merge(rg, on=by, how="left").fillna(0)
    g["net_gmv_cny"] = g["gmv_cny"] - g["return_cny"]
    g["return_rate"] = g["return_units"] / g["units"]
    g["ad_ratio"] = g["ad_cny"] / g["gmv_cny"]
    g["gross_profit_cny"] = g["net_gmv_cny"] - g["ad_cny"] - (g["cogs_cny"] - g["return_cost"])
    g["gross_margin"] = g["gross_profit_cny"] / g["net_gmv_cny"]
    return g

plat_v2 = slr(["platform"])
plat_v2.to_csv(MID / "platform_summary_v2.csv", index=False, encoding="utf-8-sig")

# ---------- 变更二：GBP 波动量化（2027-01） ----------
g_jan = fx_all[(fx_all["currency"] == "GBP") & (fx_all["date"].dt.to_period("M") == "2027-01")]
g_dec_end = fx_all[(fx_all["currency"] == "GBP") & (fx_all["date"] == "2026-12-31")]["rate_to_cny"].iloc[0]
g_jan_end = g_jan[g_jan["date"] == "2027-01-31"]["rate_to_cny"].iloc[0]
g_jan_avg = g_jan["rate_to_cny"].mean()
tiktok_jan = s[(s["platform"] == "TikTokShop-UK") & (s["ym"] == "2027-01")]
gmv_order = tiktok_jan["gmv_cny"].sum()
gmv_dec_rate = (tiktok_jan["revenue_local"] * g_dec_end).sum()
gmv_jan_end_rate = (tiktok_jan["revenue_local"] * g_jan_end).sum()
fx_quant = pd.DataFrame([{
    "项目": "GBP汇率2027-01", "月末汇率": round(g_jan_end, 4), "月初/上月末": round(g_dec_end, 4),
    "月内均值": round(g_jan_avg, 4), "单月波动": f"{(g_jan_end/g_dec_end-1)*100:.2f}%",
    "TikTok1月GMV_下单日口径": round(gmv_order, 2),
    "按上月末汇率折算": round(gmv_dec_rate, 2),
    "按1月末汇率折算": round(gmv_jan_end_rate, 2)}])
fx_quant.to_csv(MID / "gbp_volatility_quant.csv", index=False, encoding="utf-8-sig")

# ---------- 退款归属口径调整前后差异（P003切片示例 + 全期月度） ----------
mpp_v1 = pd.read_csv(MID / "monthly_product_platform_v1.csv", encoding="utf-8-sig")
cmp_m = mpp_v1[["platform", "product_id", "ym", "return_rate", "net_gmv_cny"]].merge(
    mpp_v2[["platform", "product_id", "ym", "return_rate", "net_gmv_cny"]],
    on=["platform", "product_id", "ym"], suffixes=("_v1", "_v2"))
cmp_m["退款率差pp"] = (cmp_m["return_rate_v2"] - cmp_m["return_rate_v1"]) * 100
cmp_m["净GMV差"] = cmp_m["net_gmv_cny_v2"] - cmp_m["net_gmv_cny_v1"]
cmp_m.to_csv(MID / "return_basis_diff.csv", index=False, encoding="utf-8-sig")

print("=== v2 平台汇总 ===")
print(plat_v2[["platform", "gmv_cny", "return_rate", "ad_ratio", "gross_margin"]].round(4).to_string(index=False))
print("\n=== GBP 波动量化 ===")
print(fx_quant.T.to_string())
print("\n铺货期0销量行数:", int(sales_ext["ramp_zero"].sum()))
print("退款归属调整：月度退款率最大变化 %.2f pp" % cmp_m["退款率差pp"].abs().max())
