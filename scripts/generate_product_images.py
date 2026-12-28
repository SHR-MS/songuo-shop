from pathlib import Path
from xml.sax.saxutils import escape

OUT_DIR = Path(__file__).resolve().parent.parent / "app" / "static" / "img"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PRODUCTS = [
    ("p1", "🎧", "数码", "无线蓝牙耳机", "#dbe9f0", "#f7f1e4"),
    ("p2", "⌚", "数码", "智能手表", "#e4e2f1", "#f7f1e4"),
    ("p3", "🔊", "数码", "便携蓝牙音箱", "#f4e1cf", "#f7f1e4"),
    ("p4", "🎒", "服饰", "城市轻旅双肩包", "#dfe9dc", "#f7f1e4"),
    ("p5", "👕", "服饰", "纯棉基础T恤", "#f1e4dc", "#f7f1e4"),
    ("p6", "👟", "服饰", "复古慢跑休闲鞋", "#e8e0d4", "#f7f1e4"),
    ("p7", "💡", "家居", "暖光木质台灯", "#f6e8c9", "#f7f1e4"),
    ("p8", "☕", "家居", "手作陶瓷马克杯", "#e9ddd0", "#f7f1e4"),
    ("p9", "🗂️", "家居", "原木桌面收纳盒", "#e4dfcf", "#f7f1e4"),
    ("p10", "🫘", "食品", "山谷手冲咖啡豆", "#eadbc9", "#f7f1e4"),
    ("p11", "🥜", "食品", "每日坚果分享礼盒", "#f1e3c6", "#f7f1e4"),
    ("p12", "📒", "文具", "极简牛皮纸笔记本", "#ede0cd", "#f7f1e4"),
]

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="800" height="600" fill="url(#bg)"/>
  <circle cx="650" cy="120" r="120" fill="#ffffff" opacity=".34"/>
  <circle cx="120" cy="520" r="170" fill="#ffffff" opacity=".20"/>
  <rect x="38" y="38" width="724" height="524" rx="42" fill="none" stroke="#ffffff" stroke-opacity=".68" stroke-width="2"/>
  <text x="72" y="102" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700" letter-spacing="4" fill="#476157">SONGUO SELECT</text>
  <text x="72" y="140" font-family="Noto Sans SC, Microsoft YaHei, sans-serif" font-size="22" fill="#476157">松果小铺 · 课程实验</text>
  <text x="400" y="375" font-family="Segoe UI Emoji, Apple Color Emoji, Noto Color Emoji, sans-serif" font-size="215" text-anchor="middle">{icon}</text>
  <rect x="62" y="478" width="676" height="52" rx="26" fill="#ffffff" fill-opacity=".66"/>
  <text x="92" y="512" font-family="Noto Sans SC, Microsoft YaHei, sans-serif" font-size="22" font-weight="600" fill="#253d33">{label}</text>
  <text x="708" y="512" text-anchor="end" font-family="Noto Sans SC, Microsoft YaHei, sans-serif" font-size="18" fill="#5f7468">{category}</text>
</svg>
"""

PLACEHOLDER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" role="img" aria-label="商品图片占位">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#e8e1d4"/>
      <stop offset="100%" stop-color="#f8f3ea"/>
    </linearGradient>
  </defs>
  <rect width="800" height="600" fill="url(#bg)"/>
  <circle cx="650" cy="120" r="120" fill="#ffffff" opacity=".45"/>
  <circle cx="120" cy="520" r="170" fill="#ffffff" opacity=".35"/>
  <text x="400" y="350" font-family="Segoe UI Emoji, Apple Color Emoji, Noto Color Emoji, sans-serif" font-size="190" text-anchor="middle">🛍️</text>
  <text x="400" y="445" text-anchor="middle" font-family="Noto Sans SC, Microsoft YaHei, sans-serif" font-size="28" fill="#4e6558">松果小铺 · 商品图片</text>
</svg>
"""

for slug, icon, category, name, c1, c2 in PRODUCTS:
    (OUT_DIR / f"{slug}.svg").write_text(
        TEMPLATE.format(
            label=escape(name),
            icon=icon,
            category=escape(category),
            c1=c1,
            c2=c2,
        ),
        encoding="utf-8",
    )

(OUT_DIR / "placeholder.svg").write_text(PLACEHOLDER, encoding="utf-8")
print(f"generated {len(PRODUCTS) + 1} svg files in {OUT_DIR}")
