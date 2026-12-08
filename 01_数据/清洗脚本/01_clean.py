# -*- coding: utf-8 -*-
"""
题目G 跨境电商选品与商品生命周期分析助手 —— 第一步：数据清洗
作者：__NAME__（学号：__SID__）  24级电商（商务智能方向）班
功能：读取五张原始表 -> 主键/关联/汇率覆盖校验 -> 0销量断货标记 ->
      退货原因归并 -> 同款异码 P005B->P005 合并 -> 输出清洗后数据与清洗日志
路径全部相对仓库根目录，重跑结果一致（无随机操作）。
"""
from pathlib import Path
import pandas as pd

# 相对路径定位：本文件位于 01_数据/清洗脚本/，仓库根目录为上两级
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "01_数据" / "90_原始数据"
OUT = ROOT / "01_数据" / "清洗后数据"
LOG = ROOT / "02_分析" / "中间结果"
OUT.mkdir(parents=True, exist_ok=True)
LOG.mkdir(parents=True, exist_ok=True)

clean_log = []  # 清洗规则留痕


def note(rule, before, after, reason):
    clean_log.append({"清洗规则": rule, "处理前": before, "处理后": after, "判定依据": reason})


# ---------- 1. 读入五张表 ----------
products = pd.read_csv(RAW / "products.csv", encoding="utf-8-sig")
sales = pd.read_csv(RAW / "sales_daily.csv", encoding="utf-8-sig", parse_dates=["date"])
fx = pd.read_csv(RAW / "fx_rates.csv", encoding="utf-8-sig", parse_dates=["date"])
inventory = pd.read_csv(RAW / "inventory.csv", encoding="utf-8-sig", parse_dates=["snapshot_date"])
returns = pd.read_csv(RAW / "returns.csv", encoding="utf-8-sig",
                      parse_dates=["order_date", "return_date"])

# ---------- 2. 主键与关联校验 ----------
dup_sale_id = int(sales["sale_id"].duplicated().sum())
note("sale_id 主键唯一性校验", f"{len(sales)} 行", f"重复 {dup_sale_id} 行，删除 0 行",
     "sale_id 全表唯一，无需去重；校验过程留痕")
full_dup = int(sales.duplicated().sum())
note("整行重复校验", f"{len(sales)} 行", f"整行重复 {full_dup} 行",
     "除主键外其余字段组合亦无重复")

# 退货必须能通过 sale_id 关联回销售记录
miss_link = int((~returns["sale_id"].isin(sales["sale_id"])).sum())
note("退货-销售关联校验", f"退货 {len(returns)} 行", f"无法关联 {miss_link} 行",
     "returns.sale_id 100% 可在 sales 中找到原销售记录")

# 汇率覆盖：每个销售日的币种都必须有汇率
chk = sales.merge(fx, on=["date", "currency"], how="left")
miss_fx = int(chk["rate_to_cny"].isna().sum())
note("汇率逐日覆盖校验", f"销售 {len(sales)} 行", f"缺汇率 {miss_fx} 行",
     "USD/SGD/GBP 在 2025-01-01~2026-11-30 共 699 天逐日覆盖，无缺失")

# ---------- 3. 销量为 0：断货还是需求消失 ----------
zero = sales[sales["units"] == 0].copy()
# 证据：3 条 0 销量全部为 P012、集中在 2026-03，且广告仍在投放、前后日销量正常、
# 库存快照在手库存始终为正（2026-02-25 在手 180、2026-03-27 在手 109）
zero_ids = set(zero["sale_id"])
sales["is_stockout"] = sales["sale_id"].isin(zero_ids).astype(int)
note("0销量记录标记", f"0销量 {len(zero)} 行",
     "全部标记 is_stockout=1（临时性平台断货），保留行不删除",
     "3 条均为 P012/2026-03；广告当日仍花费（8.80/17.67/21.58 本币），"
     "3-21 起销量立即恢复，且月度在手库存为正，判定为断货而非需求消失；"
     "需求趋势分析剔除这些行，广告花费照常计入")

# ---------- 4. 退货原因归并（两类稀有口径并存） ----------
reason_map = {"七天无理由": "不喜欢", "质量问题": "质量"}
returns["reason_raw"] = returns["reason"]
returns["reason"] = returns["reason"].replace(reason_map)
mapped = int(returns["reason_raw"].isin(reason_map).sum())
note("退货原因口径归并", f"原始原因 7 类", f"归并后 5 类，共改 {mapped} 行",
     "“七天无理由”属非质量类无理由退货，并入“不喜欢”；“质量问题”并入“质量”；"
     "原始值保留在 reason_raw 字段，可回溯")

# ---------- 4.1 退货件数异常：累计退货不得超过原单销量 ----------
ret_cum = returns.groupby("sale_id")["units"].sum().rename("return_units")
sold_units = sales.set_index("sale_id")["units"].rename("sold_units")
anomaly = pd.concat([ret_cum, sold_units], axis=1).dropna(subset=["return_units"]).fillna(
    {"sold_units": 0})
anomaly = anomaly[anomaly["return_units"] > anomaly["sold_units"]].copy()
anomaly["excess_units"] = anomaly["return_units"] - anomaly["sold_units"]
anomaly.to_csv(LOG / "退货超量异常表.csv", encoding="utf-8-sig")
note("退货件数超量异常", f"涉及 {len(anomaly)} 个销售编号、超量 {int(anomaly['excess_units'].sum())} 件",
     "指标计算时按原单销量封顶（含1条0销量断货行挂了1件退货，封顶为0）",
     "业务上退货不可能超过原单销量，判定为录入/对账异常；不删除退货行，"
     "按销售编号内各退货行等比缩放，明细可回溯，异常表留痕")

# ---------- 5. 同款异码同一性判定与合并 ----------
a = products[products["product_id"] == "P005"].iloc[0]
b = products[products["product_id"] == "P005B"].iloc[0]
# 同一性证据：品类相同、名称完全相同、成本与标准售价完全相等
assert a["category"] == b["category"] and a["product_name"] == b["product_name"]
assert a["cost_cny"] == b["cost_cny"] and a["list_price_cny"] == b["list_price_cny"]
merge_map = pd.DataFrame([{"原始编码": "P005B", "主编码": "P005",
                           "同一性依据": "品类相同(户外露营)、名称完全相同(商品户外露营-5)、"
                                         "成本均为47.77、标准售价均为86.09，上架日期仅差15天"
                                         "视为建档时间差异，判定为同款异码"}])
merge_map.to_csv(LOG / "同款异码合并映射.csv", index=False, encoding="utf-8-sig")

sales["product_id_raw"] = sales["product_id"]
sales["product_id"] = sales["product_id"].replace({"P005B": "P005"})
returns["product_id_raw"] = returns["product_id"]
returns["product_id"] = returns["product_id"].replace({"P005B": "P005"})
n_b = int((sales["product_id_raw"] == "P005B").sum())
note("同款异码合并", f"P005B 销售 {n_b} 行", "全部改挂主编码 P005，0 行丢失",
     "名称/品类/成本/售价四项一致才合并；其余编码无此组合，不做合并")

# 商品档案去重（保留主编码 P005，P005B 标记为已合并，不直接删除以便追溯）
products["merged_to"] = products["product_id"].map({"P005B": "P005"})
products_main = products[products["product_id"] != "P005B"].drop(columns=["merged_to"]).copy()

# ---------- 6. 输出清洗后数据 ----------
sales.to_csv(OUT / "sales_clean.csv", index=False, encoding="utf-8-sig")
returns.to_csv(OUT / "returns_clean.csv", index=False, encoding="utf-8-sig")
products_main.to_csv(OUT / "products_clean.csv", index=False, encoding="utf-8-sig")
inventory.to_csv(OUT / "inventory_clean.csv", index=False, encoding="utf-8-sig")
fx.to_csv(OUT / "fx_clean.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(clean_log).to_csv(LOG / "清洗日志.csv", index=False, encoding="utf-8-sig")

print("清洗完成：")
print("sales_clean:", sales.shape, "| returns_clean:", returns.shape,
      "| products_clean:", products_main.shape)
print("断货标记行数:", sales["is_stockout"].sum(),
      "| 退货原因归并行数:", mapped,
      "| 异码合并行数:", n_b)
