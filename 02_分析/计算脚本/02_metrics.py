# -*- coding: utf-8 -*-
"""
题目G —— 第二步：指标计算（v1 口径）
作者：__NAME__（学号：__SID__）
口径决策（详见 指标口径卡.csv）：
  1) 汇率时点：下单日即期汇率（不用月末、不用最新汇率换算全期）
  2) 退款归属 v1：退款发生月（v2 变更后改为下单月，见 04 脚本）
  3) 同款异码：P005B 已并入 P005
  4) 库存：周转只计在手 on_hand，在途 in_transit 不计入可用库存
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "01_数据" / "清洗后数据"
MID = ROOT / "02_分析" / "中间结果"
MID.mkdir(parents=True, exist_ok=True)

sales = pd.read_csv(CLEAN / "sales_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
fx = pd.read_csv(CLEAN / "fx_clean.csv", encoding="utf-8-sig", parse_dates=["date"])
products = pd.read_csv(CLEAN / "products_clean.csv", encoding="utf-8-sig", parse_dates=["launch_date"])
inventory = pd.read_csv(CLEAN / "inventory_clean.csv", encoding="utf-8-sig", parse_dates=["snapshot_date"])
returns = pd.read_csv(CLEAN / "returns_clean.csv", encoding="utf-8-sig",
                      parse_dates=["order_date", "return_date"])

# ---------- 1. 按下单日汇率折算 ----------
s = sales.merge(fx, on=["date", "currency"], how="left")
assert s["rate_to_cny"].isna().sum() == 0
s["gmv_cny"] = s["revenue_local"] * s["rate_to_cny"]
s["ad_cny"] = s["ad_spend_local"] * s["rate_to_cny"]
s = s.merge(products[["product_id", "category", "cost_cny", "product_name"]], on="product_id", how="left")
# 销售成本（人民币），断货行无销量自然为 0
s["cogs_cny"] = s["units"] * s["cost_cny"]
s["ym"] = s["date"].dt.to_period("M").astype(str)
s.to_csv(MID / "sales_enriched.csv", index=False, encoding="utf-8-sig")

# ---------- 2. 退货件数折算人民币（按原订单的单位人民币价值） ----------
sale_platform = sales.set_index("sale_id")["platform"]
returns["platform"] = returns["sale_id"].map(sale_platform)
assert returns["platform"].notna().all()
unit_val = s[["sale_id", "gmv_cny", "units"]].copy()
unit_val["unit_gmv_cny"] = np.where(unit_val["units"] > 0,
                                    unit_val["gmv_cny"] / unit_val["units"], 0)
r = returns.merge(unit_val[["sale_id", "unit_gmv_cny"]], on="sale_id", how="left")
# 按原单销量封顶：同一 sale_id 内多条退货等比缩放（0销量行 cap=0）
cap = sales.set_index("sale_id")["units"]
raw_cum = r.groupby("sale_id")["units"].sum()
factor = (cap.reindex(raw_cum.index, fill_value=0) / raw_cum).clip(upper=1).fillna(0)
r["cap_factor"] = r["sale_id"].map(factor)
r["units_raw"] = r["units"]
r["units"] = r["units"] * r["cap_factor"]
r["return_cny"] = r["units"] * r["unit_gmv_cny"]
r["order_ym"] = r["order_date"].dt.to_period("M").astype(str)
r["return_ym"] = r["return_date"].dt.to_period("M").astype(str)
r.to_csv(MID / "returns_enriched.csv", index=False, encoding="utf-8-sig")
# 防呆：封顶后退货不得超过原单销量
cum = r.groupby("sale_id")["units"].sum()
sold = sales.set_index("sale_id")["units"]
assert (cum.reindex(sold.index, fill_value=0) <= sold + 1e-9).all(), "封顶后仍存在退货超量"

# ---------- 3. 通用聚合函数（支持 v1/v2 两种退款归属） ----------
def aggregate(return_basis):
    """return_basis: 'return_month'（v1）或 'order_month'（v2）"""
    rcol = "return_ym" if return_basis == "return_month" else "order_ym"
    ret_g = r.groupby(["platform", "product_id", rcol]).agg(
        return_units=("units", "sum"), return_cny=("return_cny", "sum")).reset_index()
    ret_g = ret_g.rename(columns={rcol: "ym"})
    g = s.groupby(["platform", "product_id", "ym"]).agg(
        units=("units", "sum"), gmv_cny=("gmv_cny", "sum"),
        ad_cny=("ad_cny", "sum"), cogs_cny=("cogs_cny", "sum")).reset_index()
    g = g.merge(ret_g, on=["platform", "product_id", "ym"], how="left").fillna(
        {"return_units": 0, "return_cny": 0})
    g["net_gmv_cny"] = g["gmv_cny"] - g["return_cny"]
    g["return_rate"] = np.where(g["units"] > 0, g["return_units"] / g["units"], np.nan)
    g["ad_ratio"] = np.where(g["gmv_cny"] > 0, g["ad_cny"] / g["gmv_cny"], np.nan)
    g["gross_profit_cny"] = g["net_gmv_cny"] - g["ad_cny"] - (
        g["cogs_cny"] - g["return_units"] * g["product_id"].map(
            products.set_index("product_id")["cost_cny"]))
    g["gross_margin"] = np.where(g["net_gmv_cny"] > 0,
                                 g["gross_profit_cny"] / g["net_gmv_cny"], np.nan)
    return g

mpp = aggregate("return_month")
mpp.to_csv(MID / "monthly_product_platform_v1.csv", index=False, encoding="utf-8-sig")

# ---------- 4. 平台 / 品类 / 平台-品类 汇总 ----------
cost_map = products.set_index("product_id")["cost_cny"]
r["category"] = r["product_id"].map(products.set_index("product_id")["category"])
r["return_cost_cny"] = r["units"] * r["product_id"].map(cost_map)

def slice_summary(by):
    g = s.groupby(by, dropna=False).agg(units=("units", "sum"), gmv_cny=("gmv_cny", "sum"),
                                        ad_cny=("ad_cny", "sum"), cogs_cny=("cogs_cny", "sum")).reset_index()
    rg = r.groupby(by).agg(return_units=("units", "sum"), return_cny=("return_cny", "sum"),
                           return_cost=("return_cost_cny", "sum")).reset_index()
    g = g.merge(rg, on=by, how="left").fillna(
        {"return_units": 0, "return_cny": 0, "return_cost": 0})
    g["net_gmv_cny"] = g["gmv_cny"] - g["return_cny"]
    g["return_rate"] = g["return_units"] / g["units"]
    g["ad_ratio"] = g["ad_cny"] / g["gmv_cny"]
    # 毛利 = 净GMV − 广告 − 净销量对应成本（已剔除退货部分成本）
    g["gross_profit_cny"] = g["net_gmv_cny"] - g["ad_cny"] - (g["cogs_cny"] - g["return_cost"])
    g["gross_margin"] = g["gross_profit_cny"] / g["net_gmv_cny"]
    return g

platform_sum = slice_summary(["platform"])
platform_sum.to_csv(MID / "platform_summary.csv", index=False, encoding="utf-8-sig")
category_sum = slice_summary(["category"])
category_sum.to_csv(MID / "category_summary.csv", index=False, encoding="utf-8-sig")
pc_sum = slice_summary(["platform", "category"])
pc_sum.to_csv(MID / "platform_category_summary.csv", index=False, encoding="utf-8-sig")

# ---------- 5. 库存周转天数（仅在手库存；无快照 SKU 标缺失） ----------
last_inv_date = inventory["snapshot_date"].max()
last_inv = inventory[inventory["snapshot_date"] == last_inv_date].set_index("product_id")
last3 = s[s["date"] > s["date"].max() - pd.Timedelta(days=90)]
cogs90 = last3.groupby("product_id")["cogs_cny"].sum()
turn = pd.DataFrame({"product_id": products["product_id"]})
turn["on_hand"] = turn["product_id"].map(last_inv["on_hand"])
turn["in_transit"] = turn["product_id"].map(last_inv["in_transit"])
turn["cogs_90d"] = turn["product_id"].map(cogs90)
turn["turnover_days"] = np.where(
    turn["on_hand"].notna() & (turn["cogs_90d"] > 0),
    turn["on_hand"] / (turn["cogs_90d"] / 90), np.nan)
turn.to_csv(MID / "inventory_turnover.csv", index=False, encoding="utf-8-sig")

# ---------- 6. 选品评分卡（商品×平台，全期） ----------
ps = mpp.groupby(["platform", "product_id"]).agg(
    units=("units", "sum"), gmv_cny=("gmv_cny", "sum"), ad_cny=("ad_cny", "sum"),
    return_units=("return_units", "sum"), return_cny=("return_cny", "sum"),
    cogs_cny=("cogs_cny", "sum")).reset_index()
ps["net_gmv_cny"] = ps["gmv_cny"] - ps["return_cny"]
ps["return_rate"] = ps["return_units"] / ps["units"]
ps["ad_ratio"] = ps["ad_cny"] / ps["gmv_cny"]
cost_map = products.set_index("product_id")["cost_cny"]
ps["gross_profit_cny"] = ps["net_gmv_cny"] - ps["ad_cny"] - (
    ps["cogs_cny"] - ps["return_units"] * ps["product_id"].map(cost_map))
ps["gross_margin"] = ps["gross_profit_cny"] / ps["net_gmv_cny"]
ps = ps.merge(products[["product_id", "category", "product_name"]], on="product_id", how="left")
ps = ps.merge(turn[["product_id", "turnover_days"]], on="product_id", how="left")

# 加权综合评分：规模20 + 毛利30 + 退款20 + 广告效率15 + 周转15（min-max 归一化）
def pct(x, invert=False):
    r = (x - x.min()) / (x.max() - x.min() + 1e-12)
    return 1 - r if invert else r

ps["score"] = (20 * pct(ps["net_gmv_cny"]) + 30 * pct(ps["gross_margin"])
               + 20 * pct(ps["return_rate"], invert=True) + 15 * pct(ps["ad_ratio"], invert=True)
               + 15 * ps["turnover_days"].apply(lambda v: np.nan if pd.isna(v) else 1 - min(v, 180) / 180)
               ).round(2)
ps["turnover_note"] = np.where(ps["turnover_days"].isna(), "库存数据缺失", "")
ps.sort_values("score", ascending=False).to_csv(
    MID / "product_scorecard.csv", index=False, encoding="utf-8-sig")

# ---------- 7. 八张口径卡 ----------
cards = [
    ("销售额(本地币种)", "平台本币口径成交金额", "Σ revenue_local",
     "按销售日逐笔汇总；0销量断货行金额为0但保留", "—"),
    ("GMV_CNY", "下单日即期汇率折算的人民币成交额", "Σ revenue_local × 下单日 rate_to_cny",
     "禁用最新汇率换算全期；外币金额与汇率按日期+币种匹配",
     "若改用月末汇率，P003/2025-09 GMV 由41359.75变为41477.49，+0.28%"),
    ("净GMV_CNY", "扣除退货对应人民币价值后的成交额", "GMV_CNY − 退货件数×原订单单位人民币价值",
     "退货按原 sale_id 的单位GMV计价，跨月退货不冲减退款月销售额",
     "v2 改下单月归属后月度净额重排，全期总额不变"),
    ("退款率", "退货件数占销售件数比例（件数口径）", "退货 units / 销售 units",
     "v1 按退款发生月归集；v2 按原订单下单月归集",
     "P003/2025-09：v1 为0%，v2 为2.01%（3件）"),
    ("广告占比", "人民币广告花费占人民币GMV比例", "ad_cny / gmv_cny",
     "广告与成交同按下单日汇率折算，断货行广告仍计入",
     "本币口径与人民币口径比率一致（同日同汇率）"),
    ("毛利额_CNY", "扣退款、广告、成本后的人民币毛利", "净GMV − 广告CNY − (销量−退货量)×单位成本",
     "成本 cost_cny 已为人民币，无需再折算", "—"),
    ("毛利率", "毛利额占净GMV比例", "毛利额 / 净GMV_CNY",
     "跨平台可比，用于选品排序核心维度(权重30%)", "—"),
    ("库存周转天数", "在手库存可支撑销售的天数", "期末 on_hand / 近90天日均销售成本",
     "在途 in_transit 不计入可用库存；P041-P060 无快照标“库存数据缺失”，禁止估算",
     "若计入在途，周转天数被系统性低估，影响清仓判断"),
]
pd.DataFrame(cards, columns=["指标", "业务定义", "计算公式", "口径要点", "备选口径及量化影响"]).to_csv(
    ROOT / "02_分析" / "指标口径卡.csv", index=False, encoding="utf-8-sig")

print("指标计算完成")
print(platform_sum[["platform", "gmv_cny", "return_rate", "ad_ratio", "gross_margin"]].round(4).to_string(index=False))
print("\n评分卡 Top10：")
print(ps.sort_values("score", ascending=False).head(10)[
    ["platform", "product_id", "category", "net_gmv_cny", "return_rate", "ad_ratio",
     "gross_margin", "score"]].round(3).to_string(index=False))
print("\n无库存快照 SKU 数:", ps["turnover_days"].isna().sum())
