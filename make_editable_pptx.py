"""Build a fully editable (native text/shapes) bilingual PPTX for the final presentation.
Charts are images; every word on the slides is a real PowerPoint text box.
Run: python3 make_editable_pptx.py
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

MEDIA = Path.home() / "workspace/goals/gapminder-eda-streamlit-dashboard/files/gapminder-eda-final-presentation/.src/media"
OUT = Path.home() / "workspace/goals/gapminder-eda-streamlit-dashboard/files/gapminder-eda-final-presentation-editable.pptx"

NAVY = RGBColor(0x14, 0x2B, 0x45)
TEAL = RGBColor(0x0E, 0x7C, 0x86)
GOLD = RGBColor(0xE8, 0xA3, 0x17)
GREY = RGBColor(0x4A, 0x55, 0x68)
LIGHT = RGBColor(0xEE, 0xF4, 0xF6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft JhengHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5


def slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = WHITE
    bg.line.fill.background(); bg.shadow.inherit = False
    return s


def box(s, x, y, w, h, text, size=20, bold=False, color=NAVY, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, spacing=1.15):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing
        p.space_after = Pt(6)
        r = p.add_run(); r.text = line
        r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color
        r.font._rPr.set('lang', 'zh-TW')
        ea = r.font._rPr.makeelement(qn('a:ea'), {'typeface': FONT})
        r.font._rPr.append(ea)
    return tb


def bar(s, color=TEAL):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.14))
    b.fill.solid(); b.fill.fore_color.rgb = color
    b.line.fill.background(); b.shadow.inherit = False


def header(s, title_en, title_zh, num):
    bar(s)
    box(s, 0.6, 0.35, 11.5, 0.75, title_en, 30, True, NAVY)
    box(s, 0.6, 1.05, 11.5, 0.55, title_zh, 20, True, TEAL)
    box(s, 12.35, 6.95, 0.4, 0.35, str(num), 13, False, GREY, PP_ALIGN.RIGHT)
    box(s, 0.6, 6.95, 6.0, 0.35, "林新興 · 111210556 · 資料科學 期末報告", 11, False, GREY)


def bullets(s, x, y, w, items, size=19):
    """items: list of (head_en, head_zh, body) — all editable text."""
    cy = y
    for head_en, head_zh, body in items:
        dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(cy + 0.09), Inches(0.16), Inches(0.16))
        dot.fill.solid(); dot.fill.fore_color.rgb = GOLD
        dot.line.fill.background(); dot.shadow.inherit = False
        box(s, x + 0.35, cy, w - 0.35, 0.8, f"{head_en}\n{head_zh}", size - 1, True, NAVY, spacing=1.1)
        box(s, x + 0.35, cy + 0.82, w - 0.35, 0.7, body, size - 4, False, GREY, spacing=1.1)
        cy += 1.62
    return cy


def pic(s, name, x, y, w):
    return s.shapes.add_picture(str(MEDIA / name), Inches(x), Inches(y), width=Inches(w))


def card(s, x, y, w, h, big, label):
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    c.fill.solid(); c.fill.fore_color.rgb = LIGHT
    c.line.color.rgb = TEAL; c.line.width = Pt(1.25); c.shadow.inherit = False
    c.adjustments[0] = 0.08
    box(s, x + 0.2, y + 0.22, w - 0.4, 0.8, big, 36, True, TEAL, PP_ALIGN.CENTER)
    box(s, x + 0.2, y + 1.12, w - 0.4, 0.9, label, 15, False, GREY, PP_ALIGN.CENTER)


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


# ---------- 1 Cover ----------
s = slide(); bar(s, GOLD)
box(s, 0.7, 0.9, 7.2, 1.6, "Wealth, health & population", 42, True, NAVY, spacing=1.05)
box(s, 0.7, 2.35, 7.2, 0.9, "財富、健康與人口：探索性資料分析", 26, True, TEAL)
box(s, 0.7, 3.7, 7.2, 1.0,
    "Do richer countries live longer?\n較富裕的國家，壽命比較長嗎？", 20, False, GREY)
box(s, 0.7, 5.35, 7.2, 1.4,
    "資料科學 期末報告 · Data Science final presentation\n林新興 · 學號 Student ID: 111210556",
    20, True, NAVY, spacing=1.3)
pic(s, "chart-bubble-2025.png", 8.15, 1.15, 4.6)
notes(s, "[0:00-0:20] Hello, I am 林新興, student ID 111210556. Today I will explore one question: do richer countries live longer? 大家好，我是林新興，學號 111210556。今天我探討一個問題：較富裕的國家，壽命比較長嗎？")

# ---------- 2 What is EDA ----------
s = slide(); header(s, "First, look at the data. Then ask questions.", "先看資料，再提出問題", 2)
box(s, 0.6, 1.85, 12.1, 0.9,
    "EDA = Exploratory Data Analysis. In plain words: look first, conclude later.\n"
    "EDA 是「探索性資料分析」，簡單說：先觀察，再下結論。", 20, False, GREY)
steps = [("1  Look at the shape", "看分布", "Are most values small, with a few very large ones?\n大多數值偏小，只有少數特別大嗎？"),
         ("2  Find relationships", "找關係", "Do richer countries live longer?\n較富裕的國家壽命比較長嗎？"),
         ("3  Explain the strange points", "解釋異常值", "An outlier usually has a real story.\n異常值背後通常有真實故事。")]
for i, (en, zh, body) in enumerate(steps):
    x = 0.6 + i * 4.18
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(3.15), Inches(3.85), Inches(2.9))
    c.fill.solid(); c.fill.fore_color.rgb = LIGHT
    c.line.color.rgb = TEAL; c.line.width = Pt(1.25); c.shadow.inherit = False
    c.adjustments[0] = 0.06
    box(s, x + 0.3, 3.45, 3.25, 1.0, en, 21, True, NAVY)
    box(s, x + 0.3, 4.25, 3.25, 0.55, zh, 19, True, TEAL)
    box(s, x + 0.3, 4.95, 3.25, 1.0, body, 15, False, GREY)
notes(s, "[0:20-0:50] EDA means Exploratory Data Analysis: look first, conclude later. I look at the shape, find relationships, and explain strange points. EDA 是探索性資料分析：先觀察，再下結論。我先看分布，再找關係，最後解釋異常值。")

# ---------- 3 The data ----------
s = slide(); header(s, "One dataset, 73 years of the world", "一份資料，看 73 年的世界", 3)
card(s, 0.6, 2.0, 3.85, 2.15, "142", "countries\n個國家")
card(s, 4.75, 2.0, 3.85, 2.15, "2,272", "rows of data\n筆資料")
card(s, 8.9, 2.0, 3.85, 2.15, "1952–2025", "16 snapshots, mostly every 5 years\n16 個時間點，大多每 5 年一次")
box(s, 0.6, 4.55, 12.1, 0.8,
    "Each row = one country in one year: life expectancy, GDP per capita, and population.\n"
    "每一筆 = 一個國家在某一年：平均壽命、人均 GDP、人口。", 19, False, NAVY)
box(s, 0.6, 5.6, 12.1, 1.2,
    "Sources 資料來源：Gapminder (1952–2007), extended with UN World Population Prospects 2024 "
    "and World Bank / IMF data. 2025 life expectancy and population are UN projections, not measurements.\n"
    "2025 年平均壽命與人口為聯合國推估值，不是實測值。", 14, False, GREY)
notes(s, "[0:50-1:20] My data has 142 countries and 2,272 rows, from 1952 to 2025. Each row is one country in one year. 2025 life expectancy is a UN projection, not a measurement. 我的資料有 142 個國家、2,272 筆，從 1952 到 2025 年。每一筆是一個國家在某一年。2025 年平均壽命是聯合國推估值。")

# ---------- 4 Log scale ----------
s = slide(); header(s, "Rich countries stretch the chart, so we use a log scale",
                    "富裕國家把圖拉長，所以我們用對數尺度", 4)
bullets(s, 0.6, 1.9, 5.6, [
    ("Most countries are not rich", "大多數國家並不富裕",
     "A few rich countries squeeze the rest to the left.\n少數富國讓其他國家擠在左邊。"),
    ("Log scale = equal steps for ×10", "對數尺度：每一步是 10 倍",
     "$1,000 → $10,000 → $100,000 get equal space.\n三者間距相同，圖就看得清楚。"),
    ("Same data, honest picture", "同一份資料，更誠實的圖",
     "Nothing is hidden; the shape is just easier to see.\n不隱藏任何資料，只是更容易看清分布。"),
])
pic(s, "chart-logscale.png", 6.6, 1.95, 6.1)
notes(s, "[1:20-1:50] Most countries are not rich, so a few rich countries squeeze the chart. A log scale gives equal space to each times-ten step. 大多數國家並不富裕，少數富國會擠壓圖表。對數尺度讓每一個十倍步驟有相同間距。")

# ---------- 5 Main finding ----------
s = slide(); header(s, "Richer usually means longer life — but with a limit",
                    "較富裕通常較長壽——但有上限", 5)
bullets(s, 0.6, 1.9, 5.6, [
    ("Each bubble is a country", "每個泡泡是一個國家",
     "Size = population. Taiwan is the gold star.\n泡泡大小 = 人口，台灣是金色星星。"),
    ("Strong link: r = 0.82", "關係很強：r = 0.82",
     "Near 1 = they move together (2025: r = 0.87).\n接近 1，代表一起變化。"),
    ("Money helps most when you are poor", "錢在貧窮時幫助最大",
     "$500 → $5,000 buys far more life than $30,000 → $40,000.\n前者增加的壽命遠多於後者。"),
])
pic(s, "chart-bubble-2025.png", 6.6, 1.95, 6.1)
notes(s, "[1:50-2:40] This is the main finding. Each bubble is a country, size is population, and Taiwan is the gold star. Richer usually means longer life, r equals 0.82, but money helps most when income is low. 這是主要發現。每個泡泡是一個國家，大小是人口，台灣是金色星星。較富裕通常較長壽，r 等於 0.82，但收入低時錢的幫助最大。")

# ---------- 6 World trend ----------
s = slide(); header(s, "The world lives about 30 years longer than in 1952",
                    "全世界比 1952 年多活約 30 年", 6)
bullets(s, 0.6, 1.9, 5.6, [
    ("45.1 → 74.6 years", "45.1 → 74.6 歲",
     "Median country, 1952 → 2025.\n國家中位數，1952 → 2025。"),
    ("Income also grew", "收入也成長了",
     "Median GDP per capita: $1,969 → $8,012.\n人均 GDP 中位數。"),
    ("COVID left a flat spot", "疫情留下一段平坦期",
     "73.9 (2017) → 73.9 (2022) → 74.6 (2025).\n先持平，再恢復。"),
])
pic(s, "chart-trend.png", 6.6, 1.95, 6.1)
notes(s, "[2:40-3:15] Over time, the median country gained about 30 years: 45.1 to 74.6. COVID left a flat spot from 2017 to 2022, then life recovered. 隨時間變化，國家中位數多了約 30 年：45.1 到 74.6 歲。疫情讓 2017 到 2022 年幾乎持平，之後恢復。")

# ---------- 7 Continent gap ----------
s = slide(); header(s, "Progress is real, but the gap is still large",
                    "有進步，但差距仍然很大", 7)
bullets(s, 0.6, 1.9, 5.6, [
    ("Europe 81.5 vs Africa 61.4", "歐洲 81.5 歲 vs 非洲 61.4 歲",
     "A 20-year gap in 2025.\n2025 年相差 20 年。"),
    ("Asia sits in the middle: 74.5", "亞洲在中間：74.5 歲",
     "Close to the world median of 74.6.\n接近全球中位數 74.6 歲。"),
    ("Small note", "小提醒",
     "Oceania has only 2 countries here, so read it carefully.\n大洋洲只有 2 個國家，要小心解讀。"),
])
pic(s, "chart-continents.png", 6.6, 1.95, 6.1)
notes(s, "[3:15-3:45] But progress is not equal. Europe is 81.5 years and Africa is 61.4, a 20-year gap. Asia is in the middle at 74.5. 但進步並不平等。歐洲 81.5 歲，非洲 61.4 歲，相差 20 年。亞洲在中間，74.5 歲。")

# ---------- 8 Taiwan ----------
s = slide(); header(s, "Taiwan: richer, and 23 more years of life",
                    "台灣：更富裕，也多活 23 年", 8)
bullets(s, 0.6, 1.9, 5.6, [
    ("58.5 → 81.3 years", "58.5 → 81.3 歲",
     "1952 → 2025, close to Taiwan's official 81.27.\n與官方數字 81.27 很接近。"),
    ("GDP per capita ×44", "人均 GDP 成長 44 倍",
     "$1,207 → $53,062.\n從 1,207 美元到 53,062 美元。"),
    ("One of the strongest stories", "最亮眼的故事之一",
     "Wealth and health rose together for 73 years.\n73 年來財富與健康一起成長。"),
])
pic(s, "chart-taiwan.png", 6.6, 1.95, 6.1)
notes(s, "[3:45-4:20] Taiwan is a strong example: life expectancy rose from 58.5 to 81.3 years, and GDP per capita grew 44 times, from 1,207 to 53,062 dollars. 台灣是很好的例子：平均壽命從 58.5 升到 81.3 歲，人均 GDP 成長 44 倍，從 1,207 到 53,062 美元。")

# ---------- 9 Outliers ----------
s = slide(); header(s, "Strange points are stories, not trash",
                    "異常點是故事，不是垃圾", 9)
bullets(s, 0.6, 1.9, 5.6, [
    ("Rwanda fell to 23.6 years", "盧安達降到 23.6 歲",
     "War and genocide in the early 1990s.\n1990 年代初的戰爭與屠殺。"),
    ("HIV/AIDS hit southern Africa", "愛滋病衝擊南部非洲",
     "Zimbabwe and Lesotho dropped about 11–14 years.\n辛巴威與賴索托下降約 11–14 年。"),
    ("Some outliers are data errors", "有些異常是資料錯誤",
     "One 2022 value in the UN source is implausible — we flag it, not hide it.\n聯合國來源有一個不合理的值，我們標記它，不隱藏。"),
])
pic(s, "chart-outliers.png", 6.6, 1.95, 6.1)
notes(s, "[4:20-4:45] Strange points are stories. Rwanda fell to 23.6 years because of war. HIV/AIDS hurt southern Africa. Some outliers are data errors, so we flag them, not hide them. 異常點是故事。盧安達因戰爭降到 23.6 歲，愛滋病衝擊南部非洲。有些異常是資料錯誤，我們標記它，不隱藏。")

# ---------- 10 Closing ----------
s = slide(); header(s, "Three things to remember", "記住三件事", 10)
items = [("1. Look first", "先觀察",
          "EDA means look at the shape before you conclude.\n先看分布，再下結論。"),
         ("2. Richer, longer — with a limit", "較富裕、較長壽——但有上限",
          "Money helps most at low income.\n收入低時，錢的幫助最大。"),
         ("3. Outliers have stories", "異常值有故事",
          "Explain them; do not delete them.\n解釋它們，不要刪除。")]
for i, (en, zh, body) in enumerate(items):
    x = 0.6 + i * 4.18
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.95), Inches(3.85), Inches(2.75))
    c.fill.solid(); c.fill.fore_color.rgb = LIGHT
    c.line.color.rgb = TEAL; c.line.width = Pt(1.25); c.shadow.inherit = False
    c.adjustments[0] = 0.06
    box(s, x + 0.3, 2.2, 3.25, 0.95, en, 19, True, NAVY)
    box(s, x + 0.3, 3.1, 3.25, 0.5, zh, 17, True, TEAL)
    box(s, x + 0.3, 3.6, 3.25, 0.95, body, 14, False, GREY, spacing=1.1)
box(s, 0.6, 4.9, 12.1, 0.55,
    "Live demo 線上展示：https://6enmzt-ip-104-29-192-134.tunnelmole.net", 18, True, TEAL)
box(s, 0.6, 5.45, 12.1, 0.45,
    "Link may change; the dashboard is also in my project files. 連結可能變更；儀表板也在我的專案檔案中。",
    13, False, GREY)
box(s, 0.6, 6.05, 12.1, 0.6,
    "Thank you! Questions welcome.　謝謝大家，歡迎提問。", 24, True, NAVY)
notes(s, "[4:45-5:00] Three things to remember: look first; richer means longer life, with a limit; outliers have stories. Here is my live dashboard. Thank you, questions welcome. 記住三件事：先觀察；較富裕較長壽，但有上限；異常值有故事。這是我的線上儀表板。謝謝大家，歡迎提問。")

prs.core_properties.title = "Wealth, health & population — EDA （財富、健康與人口：探索性資料分析）"
prs.core_properties.author = "林新興 111210556"
prs.save(OUT)
print("saved", OUT)
