# -*- coding: utf-8 -*-
"""
题目G 期末大作业 —— Word 实训报告生成器
作者：毕鑫宇（学号：202471002）  24级电商（商务智能方向）班
功能：1) 把项目真实源码渲染为带作者标识的代码截图（PNG）
      2) 按实训报告模板顺序（总体介绍/数据分析/数据可视化/运行结果/感想）生成 docx
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MID = ROOT / "02_分析" / "中间结果"
CHARTS = MID / "charts"
OUT = Path(__file__).resolve().parent
SHOT = OUT / "代码截图"
SHOT.mkdir(exist_ok=True)

# ============================================================
# 一、代码截图渲染
# ============================================================
F_MONO = "C:/Windows/Fonts/consola.ttf"
F_CJK = "C:/Windows/Fonts/msyh.ttc"
SIZE = 17
LH = 27                 # 行高
PAD = 16
GUTTER = 58             # 行号栏宽

C_KEY = (0, 0, 160)     # 关键字
C_STR = (163, 21, 21)   # 字符串
C_CMT = (0, 128, 0)     # 注释
C_TXT = (30, 30, 30)    # 正文
KW = r"\b(def|class|import|from|return|if|elif|else|for|while|in|not|and|or|is|with|as|None|True|False|try|except|assert|lambda|pass|continue|break|global|raise)\b"


def fonts():
    mono = ImageFont.truetype(F_MONO, SIZE)
    cjk = ImageFont.truetype(F_CJK, SIZE)
    return mono, cjk


def seg_width(text, mono, cjk):
    w = 0.0
    for ch in text:
        w += (mono if ord(ch) < 128 else cjk).getlength(ch)
    return w


def draw_text(d, x, y, text, color, mono, cjk):
    cx = x
    for ch in text:
        f = mono if ord(ch) < 128 else cjk
        d.text((cx, y), ch, font=f, fill=color)
        cx += f.getlength(ch)
    return cx


def split_line(line):
    """按注释与关键字切分为 [(文本, 颜色)]"""
    code, cmt = line, ""
    idx = line.find("#")
    if idx >= 0:
        code, cmt = line[:idx], line[idx:]
    parts, pos = [], 0
    for m in re.finditer(KW, code):
        if m.start() > pos:
            parts.append((code[pos:m.start()], C_TXT))
        parts.append((m.group(0), C_KEY))
        pos = m.end()
    if pos < len(code):
        parts.append((code[pos:], C_TXT))
    if cmt:
        parts.append((cmt, C_CMT))
    return parts or [("", C_TXT)]


def render_code(src: Path, start: int, end: int, out_png: Path, label: str):
    lines = src.read_text(encoding="utf-8").splitlines()[start - 1:end]
    mono, cjk = fonts()
    widths = [seg_width(l.replace("\t", "    "), mono, cjk) for l in lines]
    body_w = int(max(widths) + 24) if widths else 400
    head = 42
    W = GUTTER + body_w + PAD
    H = head + LH * len(lines) + PAD

    img = Image.new("RGB", (W, H), (252, 252, 252))
    d = ImageDraw.Draw(img)
    # 标题栏
    d.rectangle([0, 0, W, head], fill=(45, 50, 58))
    d.ellipse([12, 14, 26, 28], fill=(255, 95, 86))
    d.ellipse([34, 14, 48, 28], fill=(255, 189, 46))
    d.ellipse([56, 14, 70, 28], fill=(39, 201, 63))
    draw_text(d, 84, 11, label, (220, 220, 220), mono, cjk)
    tag = "毕鑫宇 202471002"
    tw = seg_width(tag, mono, cjk)
    draw_text(d, W - tw - 14, 11, tag, (150, 200, 255), mono, cjk)
    # 代码区
    y = head + 8
    for i, line in enumerate(lines):
        num = str(start + i)
        nw = seg_width(num, mono, cjk)
        draw_text(d, GUTTER - nw - 12, y, num, (150, 150, 150), mono, cjk)
        x = GUTTER
        for txt, col in split_line(line.replace("\t", "    ")):
            x = draw_text(d, x, y, txt, col, mono, cjk)
        y += LH
    d.line([GUTTER - 10, head + 4, GUTTER - 10, H - 4], fill=(220, 220, 220), width=1)
    img.save(out_png)
    print("代码截图：", out_png.name, f"{W}x{H}")


SHOTS = [
    (ROOT / "01_数据" / "清洗脚本" / "01_clean.py", 1, 28,
     "01_clean.py  读取五张原始表与主键校验", "代码图1_清洗脚本读取五表.png"),
    (ROOT / "01_数据" / "清洗脚本" / "01_clean.py", 60, 84,
     "01_clean.py  0销量断货标记与同款异码合并", "代码图2_断货标记与异码合并.png"),
    (ROOT / "02_分析" / "计算脚本" / "02_metrics.py", 1, 28,
     "02_metrics.py  按下单日汇率折算人民币 GMV", "代码图3_汇率折算.png"),
    (ROOT / "02_分析" / "计算脚本" / "03_lifecycle.py", 1, 28,
     "03_lifecycle.py  生命周期四阶段规则划分", "代码图4_生命周期划分.png"),
    (ROOT / "02_分析" / "计算脚本" / "05_charts.py", 1, 30,
     "05_charts.py  中文字体配置与图1生成", "代码图5_可视化环境配置.png"),
]

shot_map = {}
for src, s, e, label, name in SHOTS:
    p = SHOT / name
    render_code(src, s, e, p, label)
    shot_map[name] = p

# ============================================================
# 二、文档主体
# ============================================================
doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.6)
sec.top_margin = sec.bottom_margin = Cm(2.4)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "仿宋")


def run_fmt(run, east="仿宋", size=12, bold=False):
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east)


def big_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    run_fmt(p.add_run(text), east="黑体", size=22, bold=True)


def sub_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run_fmt(p.add_run(text), east="楷体", size=14, bold=True)


def center_line(text, size=12, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_fmt(p.add_run(text), east="仿宋", size=size, bold=bold)


def h1(text):
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    run_fmt(r, east="黑体", size=14, bold=True)
    r.font.color.rgb = RGBColor(0, 0, 0)


def h2(text):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    run_fmt(r, east="仿宋", size=12, bold=True)
    r.font.color.rgb = RGBColor(0, 0, 0)


def h3(text):
    p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    run_fmt(r, east="仿宋", size=12, bold=True)
    r.font.color.rgb = RGBColor(0, 0, 0)
    p.paragraph_format.first_line_indent = Pt(24)


def body(text, indent=True, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(2)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    run_fmt(p.add_run(text), east="仿宋", size=size)


def item(text, size=11, indent=24):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Pt(indent)
    p.paragraph_format.line_spacing = 1.35
    run_fmt(p.add_run(text), east="仿宋", size=size)


def figure(path, cap, width=15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(8)
    run_fmt(c.add_run(cap), east="黑体", size=10.5, bold=True)


def table(headers, rows, cap=None, widths=None, font=10):
    if cap:
        c = doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_before = Pt(6)
        c.paragraph_format.space_after = Pt(2)
        c.paragraph_format.keep_with_next = True
        run_fmt(c.add_run(cap), east="黑体", size=10.5, bold=True)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        pr = cell.paragraphs[0]
        pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pr.paragraph_format.space_after = Pt(0)
        run_fmt(pr.add_run(htxt), east="黑体", size=font, bold=True)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            pr = cells[i].paragraphs[0]
            pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pr.paragraph_format.space_after = Pt(0)
            run_fmt(pr.add_run(str(v)), east="仿宋", size=font)

    # 列宽
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    # 整表不跨页
    total = len(t.rows)
    for idx, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
        if idx < total - 1:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run_fmt(p.add_run(""), east="仿宋", size=9)
    return t


# ---------------- 封面（学校模板样式） ----------------
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
p.add_run().add_picture(str(OUT / "校徽.png"), width=Cm(9.6))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
run_fmt(p.add_run("2026— 2027 学年（1）学期"), east="宋体", size=16, bold=False)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(28)
p.paragraph_format.space_after = Pt(6)
run_fmt(p.add_run("大作业名称：题目 G  跨境电商选品与商品生命周期分析助手"), east="宋体", size=16, bold=True)

# 填写栏
def field(label, value):
    q = doc.add_paragraph()
    q.paragraph_format.space_before = Pt(14)
    q.paragraph_format.left_indent = Cm(4.2)
    r1 = q.add_run(label)
    run_fmt(r1, east="宋体", size=15)
    if value:
        r2 = q.add_run(value)
        run_fmt(r2, east="宋体", size=15)
        r2.underline = True
    else:
        r3 = q.add_run("＿＿＿＿＿＿＿＿")
        run_fmt(r3, east="宋体", size=15)


p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(24)
field("姓　　名：", "　毕鑫宇　　")
field("年　　级：", "　24 级　　　")
field("专业班级：", "24 级电商（商务智能方向）班")
field("学　　号：", "　202471002　")
field("指导教师：", "　孙智广　　")

# 评分标准表
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(26)
t = doc.add_table(rows=8, cols=4)
t.style = "Table Grid"
t.alignment = WD_TABLE_ALIGNMENT.CENTER
t.autofit = False
COVER_W = [6.0, 3.2, 3.2, 3.0]
for row in t.rows:
    for i, w in enumerate(COVER_W):
        row.cells[i].width = Cm(w)

head = ["评分标准", "各项标准满分", "学生得分", "总分"]
for i, htxt in enumerate(head):
    pr = t.rows[0].cells[i].paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_fmt(pr.add_run(htxt), east="宋体", size=10.5)

STD = [("数据/文档预处理", "15"), ("规则/口径设计", "15"), ("应用实现与调优", "25"),
       ("评测与分析", "20"), ("报告结构与表达", "15"), ("创新性与业务价值", "10")]
for i, (name, score) in enumerate(STD, start=1):
    pr = t.rows[i].cells[0].paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_fmt(pr.add_run(name), east="宋体", size=10.5)
    pr = t.rows[i].cells[1].paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_fmt(pr.add_run(score), east="宋体", size=10.5)
    for c in (2, 3):
        pr = t.rows[i].cells[c].paragraphs[0]
        pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_fmt(pr.add_run(""), east="宋体", size=10.5)

# 总分列纵向合并（第 1—6 行）
t.cell(1, 3).merge(t.cell(6, 3))
pr = t.cell(1, 3).paragraphs[0]
pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_fmt(pr.add_run(""), east="宋体", size=10.5)

# 备注行
pr = t.rows[7].cells[0].paragraphs[0]
pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_fmt(pr.add_run("备注"), east="宋体", size=10.5)
t.cell(7, 1).merge(t.cell(7, 3))
pr = t.cell(7, 1).paragraphs[0]
pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_fmt(pr.add_run("如有大段抄袭或雷同文章均为不合格"), east="宋体", size=10.5)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
run_fmt(p.add_run("注:评分标准和各项标准满分仅供教师参考"), east="宋体", size=10.5)

doc.add_page_break()

# ---------------- 目录 ----------------
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(16)
r = p.add_run("目　　录")
run_fmt(r, east="黑体", size=20, bold=True)

p = doc.add_paragraph()
r = p.add_run()
fld_begin = OxmlElement("w:fldChar")
fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = 'TOC \\o "1-3" \\h \\z \\u'
fld_sep = OxmlElement("w:fldChar")
fld_sep.set(qn("w:fldCharType"), "separate")
fld_txt = OxmlElement("w:t")
fld_txt.text = "目录将在打开文档时自动生成（如未显示，按 Ctrl+A 后 F9 更新）"
fld_end = OxmlElement("w:fldChar")
fld_end.set(qn("w:fldCharType"), "end")
for el in (fld_begin, instr, fld_sep, fld_txt, fld_end):
    r._r.append(el)

doc.add_page_break()

# ==================== 一、总体介绍 ====================
h1("一、总体介绍")

h2("（一）本次项目背景及目的")
body("澜途出海是一家主营家居与户外用品的跨境电商企业，商品分别销往 Amazon-US、Shopee-SG、TikTokShop-UK 三个平台，"
     "并以美元、新加坡元、英镑三种本地币种结算。管理层最近陷入一种困惑：ERP 报表上的销售额一直在涨，利润却没有跟上；"
     "有的商品刚上架就冲进“爆款榜”，两个月后又迅速从榜单上消失；同一款商品在不同平台的名字和编码都不一样，"
     "没有人能说清到底哪一个 SKU 真正在赚钱。财务认为是汇率波动，运营认为是广告烧钱，两边各说各话，"
     "根本原因在于三方没有用同一套口径把三个平台的数据拼到一起。")
body("本次作业以企业数据分析师的身份介入。数据本身只能回答“卖了多少”，而“为什么涨、为什么跌”往往藏在平台规则、"
     "竞品价格和汇率波动里，并不在发放包内。因此本题拆成三步推进：第一步选取 Amazon-US 平台、2025 年 9 月、商品 P003，"
     "逐笔算出销售额、折算人民币 GMV、退款率与广告占比四个数字，形成人工基准，写出 8 个核心指标的口径卡 v1，"
     "并到平台公开页面采集不少于 5 个同类商品的价格与评分；第二步完成数据清洗与选品看板，输出 5 条带证伪条件的洞察；"
     "第三步响应变更单，补充 TikTokShop-UK 2026 年 12 月至 2027 年 2 月的新时段数据，处理单月超过 8% 的汇率波动与退款归属口径调整，"
     "输出结论稳定性表。")
body("本次实训的目的有三个：其一，建立一套可追溯、可复现的跨境多币种分析口径，让 GMV、退款率、广告占比、库存周转四个核心指标"
     "在三平台之间具备可比性；其二，用选品评分与生命周期阶段划分，把“哪些商品该加码、哪些该清仓、预算该投给谁”这三个管理问题"
     "转化为可量化的判断依据；其三，通过响应变更单，检验结论在口径与数据变化下是否稳健，而不是给出一份“一击即中”的静态答案。"
     "全过程以历史数据的决策支持为主，不做实时接入与线上部署。")

h2("（二）数据介绍")
body("数据来自本题材料包 01_题目素材包/题目G_跨境电商选品与商品生命周期分析助手/，共含五张表，销售区间为 2025 年 6 月 1 日"
     "至 2026 年 11 月 30 日，另附选品评分卡、口径决策卡、对账表等模板。五张表的规模与数据说明完全一致，"
     "这也是后续所有校验的起点。")
table(["表名", "行数", "内容说明", "与数据说明是否一致"],
      [["products.csv", "61", "商品档案，含 1 条同款异码记录 P005B", "一致"],
       ["sales_daily.csv", "5,772", "日级销售明细，多平台多币种", "一致"],
       ["fx_rates.csv", "2,097", "三币种对人民币逐日汇率", "一致"],
       ["inventory.csv", "720", "月度库存快照，含在途库存", "一致"],
       ["returns.csv", "402", "退货记录，含跨月归属 270 条", "一致"]],
      "表1  五张原始表规模核对")
body("各表关键字段及其在本项目中的用途如表 2 所示。需要说明的是，sales_daily 与 returns 之间依靠 sale_id 建立一对多关系，"
     "fx_rates 则依靠“日期 + 币种”两个键与销售明细关联，这两个关联设计决定了后面所有折算与退款归属的可行性。")
table(["字段", "含义", "在分析中的用途"],
      [["sale_id", "销售记录编号", "销售表主键；退货表外键，用于关联回原销售记录"],
       ["date", "销售日期", "与汇率表按日匹配，决定折算所用汇率时点"],
       ["platform", "销售平台", "三平台对比、看板第一类筛选"],
       ["product_id", "商品编号", "选品评分与生命周期划分的最小单位"],
       ["currency", "本地币种", "USD/SGD/GBP，决定匹配哪一条汇率"],
       ["units", "销量（可能为 0）", "退款率与周转天数的分母；0 值需判性质"],
       ["revenue_local", "本地币种销售额", "乘汇率得到人民币 GMV"],
       ["ad_spend_local", "本地币种广告花费", "广告占比分子，同口径折算"],
       ["rate_to_cny", "1 单位外币折合人民币", "折算系数，按日期与币种匹配"],
       ["on_hand", "在手库存", "库存周转天数只认这一列"],
       ["in_transit", "在途库存", "不参与周转计算，仅作对照"]],
      "表2  主要字段及用途")

h2("（三）技术说明")
body("本项目以 WorkBuddy 为核心平台完成表格清洗、自然语言数据分析与单文件应用生成，并配合 Excel/WPS 与 Python 做交叉验证，"
     "对应课程第 5 课表格清洗、第 6 课自然语言数据分析、第 7 课 BI 口径卡与经营报告、第 13 课 AI IDE 生成单文件应用四个模块。"
     "具体分工是：清洗与指标计算用 Python（pandas）实现并脚本化，保证重跑一致；人工基准与对账在 Excel 工作簿中逐笔手算并写入公式；"
     "选品看板用单文件 HTML 实现，双击即可在浏览器中打开、四类筛选联动；报告与摘要由脚本生成 docx 后转 PDF。")
body("需要说明的是，文中提及的 Python、pandas、matplotlib 等工具仅是示例性的实现选择，并非强制要求，"
     "用 Excel/WPS、BI 工具或其他等价实现同样可以完成。本项目所有代码均由 AI 辅助生成、由本人逐段复核与调试，"
     "关键修正记录在《AI 纠错记录》中，例如最初 AI 建议“用最新汇率统一换算全期销售额”，被判定为口径错误并改为逐笔按下单日汇率折算。"
     "所有脚本头部均标注作者与学号，路径全部使用相对路径，任何一台机器上重跑都能得到相同结果，这一点在交付前已完整验证过一次。")
body("平台采集方面，本项目仅访问无需登录的公开商品页面，只记录价格、评分、评分数与页面链接，不采集受版权保护的内容，"
     "不记录任何个人信息，采集时间统一记为 2026 年 12 月 8 日，共 7 条记录，详见 06_过程/平台采集记录/平台采集记录.csv。")

# ==================== 二、数据分析 ====================
h1("二、数据分析")

h2("（一）数据观察")
h3("1. 准备数据分析环境")
body("分析环境采用 Python 3.13 + pandas + matplotlib + openpyxl，全部脚本放在仓库内，通过 Path(__file__).resolve().parents[2] "
     "定位仓库根目录，所有读写都使用相对路径，避免换机器后路径失效。读取时统一指定 encoding=\"utf-8-sig\" 以兼容带 BOM 的 CSV，"
     "并把 date 列直接按日期解析，这样后续才能与汇率表做按日匹配。核心读取代码如代码图 1 所示。")
figure(shot_map["代码图1_清洗脚本读取五表.png"],
       "代码图1  五张表的读取方案（文件头含作者姓名与学号标识）", 15.6)
body("验证方式很直接：清空全部中间结果后从头重跑，五张表的行数、各平台销量、GMV 与首次运行完全一致，说明读取方案可重复；"
     "币种字段可以直接 groupby 分组，三种币种各自独立统计，不存在混算。")

h3("2. 读入销售、商品、汇率、库存与退货五张表")
body("表关系与关联校验结果如表 3 所示。其中最关键的两条结论是：销售表主键唯一，不需要去重；退货表 100% 可以经 sale_id "
     "关联回原销售记录，任取一条退货都能找到它对应的那笔销售。")
table(["校验项", "校验方法", "结果", "结论"],
      [["销售表主键唯一性", "sale_id.duplicated().sum()", "重复 0 行", "主键唯一，无需去重"],
       ["整行重复", "sales.duplicated().sum()", "重复 0 行", "无整行重复记录"],
       ["退货→销售关联", "returns.sale_id 是否存在于 sales", "无法关联 0 行", "402 条退货全部可回溯"],
       ["汇率覆盖", "按日期+币种左连接后统计空值", "缺失 0 行", "699 天三币种逐日覆盖"],
       ["库存覆盖", "products 与 inventory 的 SKU 比对", "覆盖 P001—P040", "P041—P060、P005B 无快照"]],
      "表3  表关系与关联校验结果")
body("汇率表的覆盖范围需要单独说明：2025 年 1 月 1 日至 2026 年 11 月 30 日共 699 天，USD、SGD、GBP 三种币种每天都有记录，"
     "而销售区间从 2025 年 6 月才开始，因此汇率表在时间上完全包住销售表，不存在“某天没有汇率”的空洞。"
     "库存表则只覆盖 P001 至 P040 共 40 个 SKU，其余商品没有库存快照，这一点在后面计算周转天数时被明确标注为“库存数据缺失”，"
     "不做任何估算填充。")

h3("3. 检查数据")
h3("3.1 统计重复数据与销量为 0 的记录")
body("重复检查的结论是 0 条重复，这一项没有产生任何删除。真正需要判断的是 3 条销量为 0 的记录，它们全部集中在 "
     "P012、2026 年 3 月，编号分别为 S002882、S003039、S003051。0 销量既可能是平台断货，也可能是需求消失，"
     "两者的业务含义完全相反，必须给出判定依据而不能凭直觉。")
table(["sale_id", "商品", "日期", "销量", "当日广告花费（本币）", "在手库存", "判定"],
      [["S002882", "P012", "2026-03-05", "0", "8.80", "为正", "临时性断货"],
       ["S003039", "P012", "2026-03-11", "0", "17.67", "为正", "临时性断货"],
       ["S003051", "P012", "2026-03-18", "0", "21.58", "为正", "临时性断货"]],
      "表4  三条 0 销量记录的判定依据")
body("判定为断货而不是需求消失，依据有三条：第一，0 销量的当天广告仍在正常投放，如果真的没有需求，运营不会继续烧广告；"
     "第二，从 3 月 21 日起该商品销量立即恢复，中间没有爬坡过程；第三，当月月末的在手库存始终为正，说明不是长期缺货。"
     "因此这 3 行被标记为 is_stockout=1，保留在表内不删除，做需求趋势分析时剔除，但广告花费照常计入，避免低估广告占比。")
h3("3.2 核对币种与汇率覆盖、同款异码")
body("币种与汇率的核对结果是：三个平台各自只使用一种币种，Amazon-US 用 USD、Shopee-SG 用 SGD、TikTokShop-UK 用 GBP，"
     "没有任何一笔销售出现币种与平台不匹配的情况，也没有一笔销售匹配不到汇率。这一点很重要，因为只要有一笔匹配失败，"
     "人民币 GMV 的合计就会偏低。")
table(["平台", "币种", "汇率记录数", "覆盖天数", "缺失日期"],
      [["Amazon-US", "USD", "699", "699", "无"],
       ["Shopee-SG", "SGD", "699", "699", "无"],
       ["TikTokShop-UK", "GBP", "699", "699", "无"]],
      "表5  三平台币种与汇率覆盖情况")
body("同款异码的排查采用“四项一致”标准，即品类、名称、成本、售价四项全部相同才判定为同款，不凭感觉合并。"
     "全表只发现一组候选：P005 与 P005B。两者品类均为户外露营，名称完全一致（商品户外露营-5），成本均为 47.77，"
     "标准售价均为 86.09，上架日期只差 15 天，属于典型的分平台重复建档。判定过程与依据如表 6。")
table(["比对项", "P005", "P005B", "是否一致"],
      [["品类", "户外露营", "户外露营", "一致"],
       ["商品名称", "商品户外露营-5", "商品户外露营-5", "完全一致"],
       ["单位成本（CNY）", "47.77", "47.77", "一致"],
       ["标准售价（本币）", "86.09", "86.09", "一致"],
       ["上架日期", "较早", "晚 15 天", "视为建档时间差异"]],
      "表6  P005 与 P005B 的同一性判定依据")
body("除这一组之外，其余编码在四项上均存在明显差异，因此不做任何合并。这个判断后面直接改变了一个商品的排名，"
     "详见洞察 4。此外，按题目要求还到平台公开页面采集了 7 个同类户外商品的价格与评分，"
     "价格带 24.95—103.00 美元、评分 4.2—4.7 分，用于检验“评分越高、可支撑定价越高”这一假设，结果见第四节。")

h2("（二）数据清洗")
h3("1. 重复数据处理（sale_id 唯一性校验）")
body("按 sale_id 校验唯一性，5,772 行中重复 0 行，删除 0 行；进一步做整行重复校验，结果同样是 0 行。"
     "因此去重这一步对平台销量与 GMV 的影响严格为 0，三平台的销量差额可以逐笔复算且必然相等。"
     "虽然这一步没有产生实际删除，但校验过程被写入清洗日志留痕，因为“确认无重复”本身就是一个需要被证明的结论，"
     "不能因为看起来干净就跳过。")

h3("2. 空值与断货处理")
body("本数据集不存在需要填充的空值，真正需要处理的是“销量为 0”这种语义上的空值。处理方式已在 3.1 节说明："
     "把 3 条记录标记 is_stockout=1，并分成两类分别统计——断货类 3 条、无需求类 0 条。在生命周期判断中，"
     "这 3 行从需求趋势计算里剔除，否则会被误读为需求塌陷，把 P012 错误地推进衰退期并触发清仓建议；"
     "而在广告占比与 GMV 统计中保留，因为它们确实发生了广告支出，剔除会人为美化广告效率。")

h3("3. 异常值处理与同款异码合并")
body("异常值处理针对的是退货件数超过原单销量的情况。校验发现有 11 个销售编号存在累计退货超过原单销量的问题，"
     "超量合计 53 件，其中最极端的是 S001026（原单 24 件、退货 40 件），此外还有 1 条 0 销量断货行（S002882）挂了 1 件退货。"
     "从业务上讲退货不可能超过原单销量，判定为录入或对账异常。处理方式是按原单销量封顶，并在编号内对各退货行等比缩放，"
     "原始退货行不删除、异常表单独留痕，保证明细可回溯。")
table(["sale_id", "原单销量", "累计退货", "超量件数", "处理方式"],
      [["S001026", "24", "40", "16", "按 24 件封顶，编号内等比缩放"],
       ["S004761", "13", "22", "9", "按 13 件封顶，编号内等比缩放"],
       ["S004045", "12", "20", "8", "按 12 件封顶，编号内等比缩放"],
       ["S005159", "24", "31", "7", "按 24 件封顶，编号内等比缩放"],
       ["S000544", "9", "14", "5", "按 9 件封顶，编号内等比缩放"],
       ["S002882", "0", "1", "1", "断货行无销量，封顶为 0"]],
      "表7  退货超量异常示例（完整 11 条见中间结果/退货超量异常表.csv）")
body("同款异码合并按表 6 的判定执行：P005B 的 112 笔销售全部改挂主编码 P005，0 行丢失，合并映射表入库存档。"
     "合并只改编码、不改金额，因此全期 GMV 总额不变，变化只发生在商品维度的归属上。处理逻辑如代码图 2 所示。")
figure(shot_map["代码图2_断货标记与异码合并.png"],
       "代码图2  断货标记与同款异码合并的处理逻辑", 15.6)
body("此外还有两处口径归并：退货原因原有 7 类，将“七天无理由”并入“不喜欢”、“质量问题”并入“质量”，归并为 5 类，"
     "共涉及 2 行，原始值保留在 reason_raw 字段中以便回溯。归并后主流原因结构没有改变，但分类变得可统计。")

h2("（三）数据分析")
h3("1. 按汇率时点折算人民币 GMV，按退款归属口径计算退款率与广告占比")
body("四个核心指标的口径是本项目的骨架。汇率时点选择“下单日即期汇率”，理由是它最贴近每一笔成交当天的真实购买力，"
     "而题目也明令禁止用最新汇率换算全期。退款归属在 v1 阶段按退款发生月，v2 响应变更单后改为原订单下单月。"
     "8 张口径卡的定义、公式与口径要点如表 8 所示，完整的备选口径与量化影响见 02_分析/指标口径卡.csv。")
table(["指标", "计算公式", "口径要点"],
      [["销售额（本地币种）", "Σ revenue_local", "按销售日逐笔汇总，0 销量断货行保留"],
       ["GMV_CNY", "Σ revenue_local × 下单日 rate_to_cny", "禁止用最新汇率换算全期，按日期+币种匹配"],
       ["净GMV_CNY", "GMV_CNY − 退货件数 × 原订单单位人民币价值", "跨月退货不冲减退款月销售额"],
       ["退款率", "退货 units / 销售 units", "件数口径；v1 按退款月，v2 按下单月"],
       ["广告占比", "ad_cny / gmv_cny", "广告与成交同日同汇率折算"],
       ["毛利额_CNY", "净GMV − 广告CNY −（销量−退货量）× 单位成本", "成本本身已是人民币，不再折算"],
       ["毛利率", "毛利额 / 净GMV_CNY", "跨平台可比，选品排序核心维度"],
       ["库存周转天数", "期末 on_hand / 近 90 天日均销售成本", "在途不计入；无快照标“库存数据缺失”"]],
      "表8  8 张核心指标口径卡（v1）")
body("人工基准选取 Amazon-US、2025 年 9 月、商品 P003 的 9 笔销售逐笔手算，结果与脚本、报告三方对账，计数误差 0、"
     "比率误差 0 个百分点，完全在允许的 0.2 个百分点以内。手算过程写在带公式的 Excel 工作簿中，"
     "任改一个输入值都能看到结果联动。对账结果如表 9。")
table(["指标", "手算值", "工具值", "报告值", "差异"],
      [["销售额（USD）", "5,731.31", "5,731.31", "5,731.31", "0.00"],
       ["人民币 GMV（下单日汇率）", "41,359.75", "41,359.75", "41,359.75", "0.00"],
       ["退款率（v1 退款发生月）", "0.00%", "0.00%", "0.00%", "0.00 pp"],
       ["广告占比", "10.51%", "10.51%", "10.51%", "0.00 pp"],
       ["销量（件）", "149", "149", "149", "0"],
       ["退款率（v2 下单月，对照）", "2.01%", "2.01%", "2.01%", "0.00 pp"],
       ["人民币 GMV（月末汇率，对照）", "41,477.49", "41,477.49", "41,477.49", "0.00"]],
      "表9  P003 / Amazon-US / 2025-09 三方对账表")
body("这张表里藏着两个容易被忽略的细节。一是汇率时点的影响：同一批订单改用月末汇率 7.2370 折算，GMV 变为 41,477.49 元，"
     "比下单日口径高 117.74 元、高 0.28%，常规月份差异很小，但在汇率剧烈波动的月份会被放大到 10% 以上，"
     "这也是第三步变更单要专门处理的问题。二是退款归属的影响：v1 口径下 9 月的退款率是 0%，因为 P003 的 3 件退货都发生在后续月份；"
     "改用下单月归属后 9 月退款率变成 2.01%（3/149），而退款发生月的数字相应减少。全期退款总额不变，变的只是月度归属。"
     "折算代码如代码图 3。")
figure(shot_map["代码图3_汇率折算.png"],
       "代码图3  逐笔按下单日汇率折算人民币 GMV 与广告花费", 15.6)
body("按此口径汇总的三平台结果如表 10。三个平台的 GMV 几乎持平（442.95 万—448.97 万），但赚钱能力差别明显："
     "Shopee 的毛利率最高（54.59%）、广告占比最低（4.69%）；TikTok 的广告占比最高（7.68%）、毛利率最低（51.76%）。"
     "这个结构差异正是洞察 2 的来源。")
table(["平台", "销量（件）", "GMV（万元）", "净GMV（万元）", "退款率", "广告占比", "毛利率"],
      [["Amazon-US", "24,470", "446.71", "430.40", "3.87%", "6.17%", "53.21%"],
       ["Shopee-SG", "24,840", "442.95", "428.53", "3.55%", "4.69%", "54.59%"],
       ["TikTokShop-UK", "25,028", "448.97", "431.28", "3.90%", "7.68%", "51.76%"]],
      "表10  三平台核心指标汇总（v1，下单日汇率，2025-06 至 2026-11）",
      widths=[3.0, 2.3, 2.2, 2.5, 1.9, 2.0, 1.9])

h3("2. 构建选品看板，支持四类筛选联动，并输出 5 条含证伪条件的洞察")
body("选品看板是一个单文件 HTML，双击即可在本地浏览器打开，不依赖服务器与网络。看板顶部是平台、品类、生命周期阶段、"
     "退款率区间四个下拉筛选，任选一个条件，下方 6 张图与 KPI 卡片、明细表会同时按切片重算；"
     "明细表支持按评分排序，任取一行都能追溯到具体商品与平台。看板内置 v1/v2 两个口径的切换，"
     "对应变更前后的数据区间。评分卡按业务加权：规模 20 分、毛利 30 分、退款 20 分、广告效率 15 分、周转 15 分，"
     "各维度先做 min-max 归一化再加权，满分 100。")
body("生命周期阶段采用规则法，在 2026 年 11 月这个快照上按商品维度划分：上架不足 3 个月为导入期；"
     "近 3 个月月均 GMV 较前 3 个月增长不低于 15% 为成长期；下降不低于 15% 且低于历史峰值 80% 为衰退期；其余为成熟期。"
     "规则代码如代码图 4，分类结果与阈值敏感性如表 11、表 12。")
figure(shot_map["代码图4_生命周期划分.png"],
       "代码图4  生命周期四阶段的规则划分实现", 15.6)
table(["阶段", "商品数", "划分依据", "对应策略"],
      [["导入期", "0", "上架不足 3 个月", "观察，不重投"],
       ["成长期", "21", "近 3 月均 GMV 环比 ≥ +15%", "加码"],
       ["成熟期", "16", "高位平稳", "维持，控成本"],
       ["衰退期", "23", "环比 ≤ −15% 且低于峰值 80%", "分批清仓"]],
      "表11  2026-11 快照下的生命周期阶段分布")
table(["阈值", "成长期", "成熟期", "衰退期", "导入期", "相对 0.15 的翻转商品数"],
      [["±10 个百分点（0.10）", "23", "14", "23", "0", "2"],
       ["基准（0.15）", "21", "16", "23", "0", "—"],
       ["±20 个百分点（0.20）", "19", "20", "21", "0", "4"]],
      "表12  生命周期阈值敏感性（±5 个百分点）")
body("敏感性检验说明分类是稳健的：阈值上下浮动 5 个百分点，只有 2—4 个商品发生阶段翻转，"
     "20 多个商品的归属保持稳定，因此可以据此做资源分配，而不是把结论建立在某个侥幸的阈值上。")
body("基于上述口径，最终形成 5 条带证伪条件的洞察，如表 13 所示。其中洞察 1、2、4 属于非显而易见类型，"
     "都与“报表给人的直觉”相反。")
table(["编号", "洞察结论", "关键证据", "证伪条件"],
      [["1", "“销售额在涨”是错觉，利润被退款侵蚀（非显而易见）",
        "前后两半 GMV 669.38 万 vs 669.25 万近乎零增长；退款率 3.18%→4.37%，广告占比反而 6.23%→6.14%",
        "剔除 2026-10 异常月后两半退款率无显著差异，则趋势性上升不成立"],
       ["2", "TikTok 广告效率最低，增量含汇率幻觉，预算应转向 Shopee（非显而易见）",
        "TikTok 广告占比 8.51% 最高、毛利率 51.60% 最低；Shopee 4.69% / 54.59%；2027-01 增量中汇率贡献约 12 万元",
        "铺货期结束后 TikTok 的 GMV/广告花费追上并稳定超过 Shopee"],
       ["3", "P002 是最确定的加码标的，三平台零退款、毛利率约 66%",
        "净 GMV 合计 45.84 万元、列全商品第二；三平台退款率均为 0，评分 94.5—98.8",
        "连续 2 个月 GMV 环比下滑超 15% 且进入衰退期则停止加码"],
       ["4", "同款异码合并直接改变商品真实排名（非显而易见）",
        "P005B 的 112 笔并入后，P005 净 GMV 19.94 万元、列第 32 名；不合并则两个编码均在 40 名开外",
        "若证明两编码存在未记录的材质或规格差异，立即回滚合并"],
       ["5", "23 个衰退期商品应分批清仓，资源向头部集中",
        "衰退期合计净 GMV 503.8 万元、平均退款率 3.51%，高于成长期 2.94%；另有 5 个停售 SKU 仍有尾货",
        "任一清仓名单商品近一月 GMV 环比回升 ≥20% 则移出名单"]],
      "表13  五条经营洞察及证伪条件")
body("洞察 1 的非显而易见之处在于：如果只看销售额曲线，很容易得出“增长乏力是广告效率下降”的结论，"
     "但把 18 个月切成两半后发现，广告占比其实是从 6.23% 降到 6.14% 的，真正变差的是退款率，"
     "从 3.18% 上升到 4.37%，2026 年 10 月单月甚至达到 6.58%。也就是说，治理方向应该从“砍广告”转向“治退货”。"
     "洞察 4 的非显而易见之处在于：如果不做同一性判定，P005 与 P005B 会各自排到 40 名开外，"
     "被当成两个平庸商品而同时被削减资源；合并后它实际排在第 32 名，属于需要保留的中腰部商品。")

# ==================== 三、数据可视化 ====================
h1("三、数据可视化")

h2("（一）配置可视化环境")
body("可视化使用 matplotlib，配合 Agg 后端以保证在无图形界面的环境下也能稳定出图。中文显示通过设置 font.sans-serif "
     "为 SimHei、Microsoft YaHei 实现，并关闭 axes.unicode_minus 以解决负号显示为方块的问题，"
     "统一设置 figure.dpi=150 保证分辨率。配置代码如代码图 5，这段配置在脚本开头执行一次，后续 6 张图共用，"
     "避免每张图重复设置导致风格不一致。")
figure(shot_map["代码图5_可视化环境配置.png"],
       "代码图5  可视化环境与中文字体配置", 15.6)
body("出图所需的输入全部来自中间结果表：三平台汇总、品类汇总、生命周期阶段表、选品评分表与明细宽表，"
     "因此图表与正文数字天然同源，任取一个数据点都能回到明细。")

h2("（二）绘图设置")
body("按题目列出的 13 条要求逐条落实，具体如下：")
for t in ["图表内容：共输出 6 张图，覆盖「三平台 GMV 对比」「商品生命周期阶段分布」「退款率与广告占比对比」三类必选图，并补充月度趋势、品类毛利率、Top10 选品评分。",
          "口径一致：所有金额均为按下单日汇率折算的人民币，每张图底部统一标注“口径：下单日汇率折算人民币”。",
          "坐标轴与单位：横轴为平台/月份/阶段/品类，纵轴明确标注“GMV（万元人民币）”“占比（%）”等单位，刻度可读。",
          "标题与口径：每张图都有图内标题，并在图注中补充统计口径与时间范围（2025-06 至 2026-11）。",
          "数据一致性：图中数值直接取自中间结果表，与正文表 10、表 11 完全一致，可回查。",
          "中文与符号：中文字体与负号均已配置，图中不出现方块乱码，百分比标注清晰。",
          "图形规格：全部导出为 PNG，150 dpi，宽度不小于 1200 px。",
          "配色与可读性：三平台固定使用蓝、橙、绿三色，同一平台在所有图中保持同色，避免红绿混淆，关键数值用柱端标签直接标注。",
          "文件命名：按「图N_图名.png」命名，与报告图号一一对应。",
          "可复现：全部图表由 05_charts.py 一次生成，重跑结果一致。",
          "图注要求：每张图配 1—2 句图注，说明该图支持哪一条结论。",
          "局限标注：涉及样本量或口径限制的图，在图注中注明（如生命周期图为单月快照）。",
          "实现不限：图表由脚本生成，每个元素的数据来源均可在脚本中查到，未使用任何他人成品图。"]:
    item(t, 11, 24)

figure(CHARTS / "图1_三平台GMV对比.png",
       "图1  三平台 GMV 对比（人民币口径，2025-06 至 2026-11）。三平台规模几乎持平，说明增长瓶颈不在单一平台体量，"
       "而在盈利结构，支持洞察 2 的“预算重配”判断。", 14.6)
figure(CHARTS / "图2_月度GMV趋势.png",
       "图2  月度 GMV 趋势（下单日汇率折算）。全期呈平台期而非持续上行，与“销售额在涨”的直觉相反，"
       "直接支撑洞察 1；图中后半段波动加大与退款率上升同时出现。", 14.6)
figure(CHARTS / "图3_生命周期阶段分布.png",
       "图3  商品生命周期阶段分布（2026-11 单月快照）。成长期 21 个、成熟期 16 个、衰退期 23 个，"
       "衰退期占比 38.3%，是清仓建议的直接依据；该图为单月快照，不含时间序列连续性，属方法局限。", 13.6)
figure(CHARTS / "图4_退款率与广告占比对比.png",
       "图4  三平台退款率与广告占比对比。TikTok 广告占比最高而 Shopee 最低，退款率三者相近，"
       "支持“广告效率差异大于退款率差异”的判断。", 14.6)
figure(CHARTS / "图5_品类GMV与毛利率.png",
       "图5  五个品类的 GMV 与毛利率。户外露营 GMV 最高（304.11 万元）且毛利率 53.98%，"
       "宠物用品毛利率最低（52.05%），为预算在品类间的分配提供依据。", 14.6)
figure(CHARTS / "图6_Top10选品评分.png",
       "图6  Top10 选品综合评分（满分 100）。P002 在三个平台均进入前列，是加码结论的核心证据；"
       "评分权重为规模 20、毛利 30、退款 20、广告 15、周转 15。", 14.6)

table(["图号", "文件名", "支持的结论"],
      [["图1", "图1_三平台GMV对比.png", "三平台规模持平，差异在盈利结构（洞察 2）"],
       ["图2", "图2_月度GMV趋势.png", "销售进入平台期，非持续增长（洞察 1）"],
       ["图3", "图3_生命周期阶段分布.png", "衰退期占比 38.3%，需分批清仓（洞察 5）"],
       ["图4", "图4_退款率与广告占比对比.png", "广告效率差异大于退款率差异（洞察 2）"],
       ["图5", "图5_品类GMV与毛利率.png", "品类层面的预算分配依据"],
       ["图6", "图6_Top10选品评分.png", "头部商品识别与加码名单（洞察 3）"]],
      "表14  六张图表与结论的对应关系")

# ==================== 四、运行结果及总结分析 ====================
h1("四、运行结果及总结分析")
body("本次分析最终要回答管理层关心的三个问题，结论如下。")
h2("（一）哪些商品值得继续加码")
body("首推 P002。它在三个平台的退款率全部为 0，毛利率稳定在 65.7% 左右，净 GMV 合计 45.84 万元、位列全商品第二，"
     "选品评分在三个平台分别为 98.81、96.73、94.53，包揽前三。零退款意味着增加的销量几乎可以全部转化为净 GMV，"
     "这是它比其他高 GMV 商品更值得加码的原因。次选 P014（Amazon 评分 97.38，净 GMV 17.71 万元，毛利率 62.4%）"
     "与 P031、P034（厨房小电，退款率接近 0）。加码顺序建议为 Amazon 的 P002 → Shopee 的 P002 → P014。")
h2("（二）哪些该清仓")
body("23 个衰退期商品合计净 GMV 503.8 万元、平均退款率 3.51%，高于成长期的 2.94% 与成熟期的 2.93%，"
     "继续占用库存与广告并不经济。清仓应分批推进：第一批是“衰退期 + 已停售”重叠的 5 个 SKU（P011、P022、P033、P044、P055），"
     "它们仍有尾货在售但已停止上新，优先清库存并停投广告；第二批是其余衰退期商品，按退款率从高到低排序逐步收缩。"
     "腾出的预算与仓位直接投向 P002、P014 等头部商品。")
h2("（三）广告预算应投向哪个平台和品类")
body("应优先投向 Shopee，而不是直觉上“增长最快”的 TikTok。数据上 Shopee 的广告占比只有 4.69%、毛利率 54.59%，"
     "是三个平台中效率最高的组合；TikTok 的广告占比 8.51%、毛利率 51.60%，属于投入最重、回报最薄的一个。"
     "品类层面，户外露营的 GMV 最高（304.11 万元）且毛利率 53.98%，是首选；宠物用品虽然 GMV 排第三，"
     "但毛利率最低（52.05%）、退货原因中质量类占比偏高，应控制增量。需要提醒的是，TikTok 在 2027 年 1 月的“高增长”"
     "有相当部分是英镑单月升值 11% 造成的汇率幻觉，按下单日口径 115.0 万元、按上月末汇率只有 109.1 万元，"
     "不能据此追加预算。")
h2("（四）变更响应与结论稳定性")
body("第三步的变更单 CR-G-01 包含三项内容，均已响应并留痕。第一项是并入 TikTokShop-UK 2026 年 12 月至 2027 年 2 月的增量数据 953 行，"
     "与原表 sale_id 无重叠，其中 59 行为铺货期 0 销量，单独标记 ramp_zero，不按需求消失处理；"
     "第二项是 GBP 单月波动，实测 2027 年 1 月月末汇率 10.101、较上月末 9.1 升值 11.00%，2 月又回落 9.91%，"
     "使 TikTok 当月 GMV 在不同口径间相差约 12 万元；第三项是退款归属改为下单月，"
     "改口径后 v1 存在的 18 个退款率超过 100% 的商品月、20 个负净 GMV 月全部归零，全期总额不变。")
table(["结论", "v1 结论", "v2 结论", "变化", "原因"],
      [["洞察1", "退款率上升侵蚀利润", "方向保留、波动更平滑", "减弱", "改下单月后异常月被修正，趋势仍成立"],
       ["洞察2", "TikTok 广告效率最低", "结论更明确", "加强", "广告占比升至 8.51%，增量含汇率幻觉"],
       ["洞察3", "P002 优先加码", "维持", "维持", "三平台零退款、毛利率 65.7% 不变"],
       ["洞察4", "P005B 并入 P005", "映射继续生效", "加强", "新数据无新增异码，同一标准适用"],
       ["洞察5", "衰退期分批清仓", "名单暂维持", "减弱", "新窗口分类器失效，冻结重分类"]],
      "表15  结论稳定性表（v1 → v2）")
body("这里有一个必须如实记录的发现：直接套用原生命周期规则对新窗口重分类，60 个商品中有 42 个发生阶段翻转；"
     "进一步用 TikTok 单平台做同口径检验，59 个商品被标记为成长期。这不是商品真的都在成长，"
     "而是因为最近 3 个月只包含一个新站点、且该站点正处铺货爬坡期，窗口之间不可比，分类器把站点级爬坡误判成了商品级生命周期信号。"
     "因此本项目冻结了新窗口的重分类，老时段维持 v1 标签，等待三平台全量数据补齐后再复核。"
     "这条限制同步写入了报告的局限部分，也没有为了让结论好看而强行使用新结果。")
h2("（五）假设检验与被推翻的结论")
body("三条假设的检验结果是：H1“评分越高、可支撑定价越高”为弱支持，7 条采集样本的价格与评分相关系数 0.67，"
     "方向一致但样本仅 7 条且含促销价，需要扩大样本；H2“广告投入越高、销量增长越快”被推翻，"
     "TikTok 广告占比最高却未换来更高的 GMV，与另外两个平台几乎无差异，这条被推翻的结论直接催生了洞察 2 的预算转移建议；"
     "H3“退款率高的商品更易进入衰退期”为弱支持，衰退期 3.51%、成长期 2.94%、成熟期 2.93%，方向一致但差距仅 0.58 个百分点，"
     "说明退款率不是生命周期的强解释变量。被推翻的结论如实保留在《假设检验表》中，没有删除。")
h2("（六）对照评分关注点的完成情况")
table(["评分维度", "分值", "本作业对应产出"],
      [["数据/文档预处理", "15", "按下单日汇率折算、退款跨期归属、同款异码四项判定、退货超量封顶，全部留痕"],
       ["规则/口径设计", "15", "8 张口径卡 + 4 张口径决策卡，含备选方案与量化影响"],
       ["应用实现与调优", "25", "单文件看板，四类筛选联动，6 图 1 表同源，本地双击可用"],
       ["评测与分析", "20", "手算/脚本/报告三方对账误差 0；5 条洞察均带证据链与证伪条件"],
       ["报告结构与表达", "15", "按模板五部分组织，多币种与口径表述统一，图表编号与解读完整"],
       ["创新性与业务价值", "10", "加码/清仓判断有量化依据，同款异码判定有四项证据"]],
      "表16  对照评分关注点的完成情况")
h2("（七）局限说明")
body("第一，库存快照只覆盖 P001—P040，P041—P060 的周转天数无法计算，评分卡中标注“库存数据缺失”，"
     "这部分商品的综合评分可能被低估；第二，生命周期划分为单月快照的规则法，不含时间序列的连续性判断，"
     "在新站点铺货期会失效，已冻结重分类；第三，平台采集仅有 7 条样本且含促销价，H1 只得到弱支持，"
     "不能替代更大规模的竞品调研；第四，本次分析基于历史数据做决策支持，不含实时接入与线上部署，"
     "结论需在实际投放中以月为单位滚动复核。")

# ==================== 五、感想及体会 ====================
h1("五、感想及体会")
SENSE = [
    "这次作业最深的体会是：口径比算法重要。同一份数据，用最新汇率统一换算与逐笔按下单日汇率折算，常规月份只差 0.28%，"
    "但英镑单月升值 11% 时能差出十二万元，足以把一个“增长明星”变成“虚假繁荣”。真正决定结论对错的，是那几张不起眼的口径卡。",
    "第二是异常值必须逐个判性质。三条 0 销量如果按“需求消失”处理，P012 就会被误判为衰退商品而清仓，"
    "但它其实是断货：广告还在投、三天后就恢复、在手库存为正。判断靠证据，不靠感觉。",
    "第三来自那条被推翻的假设。我原以为广告投得越多增长越快，数据却显示 TikTok 广告占比最高、GMV 并不更高。"
    "保留被推翻的结论比删掉它更有价值，正是它促成了预算转向 Shopee 的建议。也理解了“每条洞察都要有证伪条件”的用意。",
    "最后是工具层面的收获。AI 生成代码确实快，但会用最新汇率换算全期、把属性名写成模板字符串导致看板白屏，"
    "这些错误不会自己暴露，要靠对账、浏览器实测和语法检查才能发现。AI 能写代码，把关的还是自己。",
]
for s in SENSE:
    body(s)
print("感想字数：", sum(len(s) for s in SENSE))

# ==================== 附录 ====================
h1("附录  交付清单与复现方式")
h2("（一）交付文件清单")
table(["目录 / 文件", "内容说明"],
      [["01_数据/90_原始数据", "五张原始表只读副本，保证结果可回溯"],
       ["01_数据/清洗后数据", "清洗结果，含 is_stockout 标记与异码合并后数据"],
       ["01_数据/清洗脚本", "01_clean.py，主键、关联与汇率覆盖校验及清洗"],
       ["02_分析/指标口径卡.csv", "8 个核心指标的定义、公式与口径要点"],
       ["02_分析/口径决策卡.csv", "4 项口径决策的备选方案与量化影响"],
       ["02_分析/计算脚本", "02_metrics / 03_lifecycle / 04_change / 05_charts"],
       ["02_分析/中间结果", "汇总表、评分卡、生命周期表、敏感性表与 charts/（6 图）"],
       ["03_应用/选品看板.html", "单文件看板，双击打开，四类筛选联动"],
       ["04_报告", "分析报告、实训报告、一页纸摘要（docx + pdf）与代码截图"],
       ["05_演示", "演示视频脚本（6 个分镜）"],
       ["06_过程", "决策日志、变更响应、洞察记录、假设检验表、结论稳定性表、"
                   "AI 纠错记录、手算稿、对账表、平台采集记录、答辩记录"]],
      "附表1  交付文件清单", widths=[5.6, 9.8], font=9.5)
h2("（二）复现方式")
body("环境要求：Python 3.9 及以上，安装 pandas、numpy、matplotlib、openpyxl、python-docx。"
     "在仓库根目录依次执行下列命令即可从原始数据完整复现全部结果；脚本均使用相对路径定位仓库根目录，"
     "清空中间结果后重跑与首次运行结果一致。")
for cmd in ["python 01_数据/清洗脚本/01_clean.py",
            "python 02_分析/计算脚本/02_metrics.py",
            "python 02_分析/计算脚本/03_lifecycle.py",
            "python 02_分析/计算脚本/04_change.py",
            "python 02_分析/计算脚本/05_charts.py",
            "python 03_应用/build_dashboard.py"]:
    item(cmd, 11, 36)
body("看板无需安装环境，直接用浏览器打开 03_应用/选品看板.html 即可交互；报告与摘要由 04_报告 下的 "
     "build_report.py、build_summary.py、build_training_report.py 生成 docx，再用 Word 另存为 PDF。"
     "全部源码已发布至 GitHub，仓库地址见根目录 README.md。")
h2("（三）数据与合规说明")
body("本项目仅使用题目发放的模拟数据。平台采集只访问无需登录的公开商品页面，仅记录价格、评分、评分数与页面链接，"
     "不采集受版权保护的内容，不记录任何个人信息。所有结论均指向具体数据切片，未以行业经验替代数据证据。")

import sys
_name = sys.argv[1] if len(sys.argv) > 1 else "202471002-毕鑫宇-题目G-实训报告.docx"
out_docx = OUT / _name
doc.save(out_docx)
print("已生成：", out_docx)

