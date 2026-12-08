# -*- coding: utf-8 -*-
"""
S1 人工基准手算工作簿生成器（公式保留在 xlsx 内，可逐笔复核）
作者：毕鑫宇（学号：202471002）
切片：Amazon-US / 2025年9月 / P003
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

ROOT = Path(__file__).resolve().parents[2]
MID = ROOT / "02_分析" / "中间结果"
OUT = Path(__file__).resolve().parent

enr = pd.read_csv(MID / "sales_enriched.csv", encoding="utf-8-sig", parse_dates=["date"])
fx_all = pd.read_csv(ROOT / "01_数据" / "清洗后数据" / "fx_clean.csv",
                     encoding="utf-8-sig", parse_dates=["date"])
sub = enr[(enr["platform"] == "Amazon-US") & (enr["product_id"] == "P003")
          & (enr["date"].dt.year == 2025) & (enr["date"].dt.month == 9)].sort_values("date")
usd_fx = fx_all[fx_all["currency"] == "USD"]

wb = Workbook()
bold = Font(bold=True)
hdr_fill = PatternFill("solid", fgColor="D9E1F2")

# ---------- Sheet1 9月USD汇率 ----------
wsf = wb.active
wsf.title = "9月USD汇率"
wsf.append(["日期", "USD兑人民币汇率"])
for _, r in usd_fx[(usd_fx["date"] >= "2025-09-01") & (usd_fx["date"] <= "2025-09-30")].iterrows():
    wsf.append([r["date"].strftime("%Y-%m-%d"), r["rate_to_cny"]])
for c in wsf[1]:
    c.font = bold; c.fill = hdr_fill

# ---------- Sheet2 逐笔手算 ----------
ws = wb.create_sheet("P003逐笔手算")
cols = ["销售日期", "sale_id", "销量(件)", "单价(USD)", "销售额(USD)",
        "下单日汇率", "人民币GMV(CNY)", "广告费(USD)", "广告费(CNY)"]
ws.append(cols)
for c in ws[1]:
    c.font = bold; c.fill = hdr_fill
n = len(sub)
for i, (_, r) in enumerate(sub.iterrows(), start=2):
    ws.append([r["date"].strftime("%Y-%m-%d"), r["sale_id"], r["units"], r["unit_price_local"],
               f"=C{i}*D{i}", f"=VLOOKUP(A{i},'9月USD汇率'!$A$2:$B$31,2,FALSE)",
               f"=E{i}*F{i}", r["ad_spend_local"], f"=H{i}*F{i}"])
last = n + 1
ws.append(["合计", "", f"=SUM(C2:C{last})", "", f"=SUM(E2:E{last})", "",
           f"=SUM(G2:G{last})", f"=SUM(H2:H{last})", f"=SUM(I2:I{last})"])
for c in ws[last + 1]:
    c.font = bold
for col, w in zip("ABCDEFGHI", [12, 10, 9, 10, 13, 11, 15, 12, 13]):
    ws.column_dimensions[col].width = w

# ---------- Sheet3 四指标汇总 ----------
wss = wb.create_sheet("四指标汇总")
wss.append(["指标", "数值", "口径说明"])
for c in wss[1]:
    c.font = bold; c.fill = hdr_fill
wss.append(["销售额(USD)", f"='P003逐笔手算'!E{last+1}", "9笔销售逐笔汇总，本币口径"])
wss.append(["人民币GMV(CNY)", f"='P003逐笔手算'!G{last+1}", "下单日即期汇率折算"])
wss.append(["退款率(v1,退款发生月)", 0.0, "2025-09无P003退款发生记录，退款率0%"])
wss.append(["退款率(v2,下单月)", f"=3/'P003逐笔手算'!C{last+1}", "9月订单后来退3件(2件七天无理由+1件质量)"])
wss.append(["广告占比", f"='P003逐笔手算'!H{last+1}/'P003逐笔手算'!E{last+1}",
            "广告USD/销售额USD，同币种比率"])
wss["B5"].number_format = "0.00%"
wss["B6"].number_format = "0.00%"
for col, w in zip("ABC", [24, 16, 48]):
    wss.column_dimensions[col].width = w

# ---------- Sheet4 月末汇率对照 ----------
wsm = wb.create_sheet("汇率时点对照")
wsm.append(["口径", "人民币GMV", "与下单日口径差异"])
for c in wsm[1]:
    c.font = bold; c.fill = hdr_fill
me = usd_fx[usd_fx["date"] == "2025-09-30"]["rate_to_cny"].iloc[0]
wsm.append(["下单日汇率", f"='P003逐笔手算'!G{last+1}", 0])
wsm.append(["月末汇率(7.2370)", f"='P003逐笔手算'!E{last+1}*{me}", f"=B3-B2"])
for col, w in zip("ABC", [18, 16, 18]):
    wsm.column_dimensions[col].width = w

wb.save(OUT / "S1手算工作簿_AmazonUS_2025年9月_P003.xlsx")
print("手算工作簿已生成：", OUT / "S1手算工作簿_AmazonUS_2025年9月_P003.xlsx")
# 打印预期值供对账
print("预期：销售额USD=5731.31, GMV_CNY=41359.75, 广告占比=10.51%, v2退款率=2.01%")
