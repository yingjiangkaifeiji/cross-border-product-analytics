# -*- coding: utf-8 -*-
"""一页纸摘要生成器（A4 单页，面向管理层）"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

OUT = Path(__file__).resolve().parent
doc = Document()
s = doc.sections[0]
s.top_margin = Cm(1.6); s.bottom_margin = Cm(1.4); s.left_margin = Cm(2); s.right_margin = Cm(2)


def run(p, text, east="仿宋", size=10.5, bold=False):
    r = p.add_run(text); r.font.size = Pt(size); r.bold = bold; r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), east)


p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run(p, "跨境电商选品与商品生命周期分析 · 一页纸摘要", "黑体", 15, True)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run(p, "毕鑫宇  学号202471002  ｜  数据区间 2025-06 至 2027-02  ｜  金额为下单日汇率折算人民币", "仿宋", 9.5)


def head(t):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(5); p.paragraph_format.space_after = Pt(2)
    run(p, t, "黑体", 11, True)


def line(t):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.15
    run(p, t, "仿宋", 10)


head("一、问题")
line("销售额看似上涨但利润停滞；同一商品跨平台编码不同；需回答加码谁、清仓谁、广告投向哪里。")
head("二、方法")
line("五表关联校验 → 多币种按下单日汇率折算 → 断货/异码/退货异常清洗 → 8 张口径卡 → 加权选品评分（规模20/毛利30/退款20/广告15/周转15）→ 规则法生命周期四阶段 → 变更单重跑与稳定性检验。")
head("三、关键发现")
line("1. 基线前后两半 GMV 几乎零增长（669.4 万 vs 669.3 万），退款率 3.18%→4.37% 才是利润拖累，广告占比反而下降。")
line("2. TikTok 广告占比 8.51% 最高、毛利率 51.60% 最低；Shopee 广告占比 4.69%、毛利率 54.59% 最优。")
line("3. P002 三平台零退款、毛利率约 65.7%、净 GMV 45.84 万，为最确定加码标的；23 个衰退期商品合计净 GMV 503.8 万应分批清仓。")
line("4. 2027-01 GBP 单月升值 11%，汇率只改变单月 GMV、不改变全期评分排序。")
head("四、建议")
line("广告预算由 TikTok 转向 Shopee 高毛利组合；三平台加码 P002；衰退期与停售重叠 SKU 优先清仓；退货治理聚焦物流损坏与质量类。")
head("五、限制")
line("新站点铺货期生命周期分类已冻结，待全平台数据复核；P041-P060 无库存快照；仅用于课程分析，不构成投资建议。")

doc.save(OUT / "一页纸摘要.docx")
print("一页纸摘要已生成")
