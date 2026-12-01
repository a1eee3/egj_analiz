"""UML Use Case диаграмма «АгроМост» (фиксированная раскладка). Запуск: python draw_usecase.py"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Circle, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
W, H = 22, 19.5
fig, ax = plt.subplots(figsize=(W, H), dpi=100)
ax.set_xlim(0, W); ax.set_ylim(-0.8, H + 0.4); ax.axis("off")

EW, EH = 5.0, 1.05   # размер эллипса прецедента
uc = {  # id: (x, y, подпись)
 "01": (6.8, 18.0, "UC-01\nВойти / зарегистрироваться"),
 "06": (6.8, 16.4, "UC-06\nПросмотреть каталог"),
 "07": (6.8, 15.0, "UC-07\nСформировать корзину"),
 "08": (6.8, 13.6, "UC-08\nОформить заказ"),
 "12": (6.8, 12.2, "UC-12\nОтменить заказ"),
 "13": (6.8, 10.8, "UC-13\nОставить отзыв"),
 "11": (6.8,  9.4, "UC-11\nОтследить доставку"),
 "10": (6.8,  3.6, "UC-10\nПодтвердить заказ и\nпередать в доставку"),
 "02": (6.8,  7.8, "UC-02\nУправлять хозяйством"),
 "03": (6.8,  6.4, "UC-03\nОпубликовать товар"),
 "04": (6.8,  5.0, "UC-04\nДобавить партию"),
 "05": (6.8,  2.0, "UC-05\nМодерировать товар"),
 "14": (6.8,  0.6, "UC-14\nЗаблокировать пользователя"),
 "17": (13.2, 16.8, "UC-17\nПрименить фильтры"),
 "19": (13.2, 15.4, "UC-19\nПредложить альтернативу"),
 "09": (13.2, 14.0, "UC-09\nПроверить правило свежести"),
 "18": (13.2, 12.6, "UC-18\nОплатить заказ"),
 "20": (13.2, 11.2, "UC-20\nВернуть оплату"),
 "21": (13.2, 10.0, "UC-21\nМодерировать отзыв"),
 "16": (13.2,  6.6, "UC-16\nВерифицировать хозяйство"),
 "15": (13.2,  2.8, "UC-15\nОтправить уведомление"),
}
actors = {"Покупатель": (1.4, 13.6), "Фермер": (1.4, 5.6), "Модератор": (1.4, 1.2)}
sec = {"Kaspi Pay": (19.6, 11.9), "Логистический\nпартнёр": (19.6, 6.5), "Сервис SMS /\nemail / push": (19.6, 2.8)}

# граница системы
ax.add_patch(Rectangle((3.6, -0.4), 12.8, 19.2, fill=False, ec="#2B5FA8", lw=2))
ax.text(3.6, 19.45, "Система «АгроМост»", color="#2B5FA8", fontsize=22, weight="bold", va="center")

def boundary(cx, cy, tx, ty, a=EW / 2, b=EH / 2):
    dx, dy = tx - cx, ty - cy
    t = 1 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2)
    return cx + dx * t, cy + dy * t

for k, (x, y, t) in uc.items():
    ax.add_patch(Ellipse((x, y), EW, EH, fc="#DCE9F8", ec="#2B5FA8", lw=1.3, zorder=3))
    ax.text(x, y, t, ha="center", va="center", fontsize=16, zorder=4)

def stick(x, y, name, color="#B58900"):
    ax.add_patch(Circle((x, y + 0.75), 0.25, fc="white", ec=color, lw=1.6, zorder=3))
    ax.plot([x, x], [y + 0.5, y - 0.2], color=color, lw=1.6, zorder=3)
    ax.plot([x - 0.4, x + 0.4], [y + 0.3, y + 0.3], color=color, lw=1.6, zorder=3)
    ax.plot([x, x - 0.35], [y - 0.2, y - 0.8], color=color, lw=1.6, zorder=3)
    ax.plot([x, x + 0.35], [y - 0.2, y - 0.8], color=color, lw=1.6, zorder=3)
    ax.text(x, y - 1.15, name, ha="center", va="top", fontsize=16, weight="bold")

for n, (x, y) in actors.items(): stick(x, y, n)
for n, (x, y) in sec.items(): stick(x, y, n, "#666666")

def assoc(ax_xy, k, side):
    ux, uy, _ = uc[k]
    sx, sy = ax_xy
    px, py = boundary(ux, uy, sx, sy)
    ax.plot([sx + (0.45 if side == "L" else -0.45), px], [sy + 0.2, py], color="#444", lw=0.9, zorder=2)

A = actors; S = sec
for k in ["01", "06", "07", "08", "12", "13", "11"]: assoc(A["Покупатель"], k, "L")
for k in ["01", "10", "02", "03", "04"]: assoc(A["Фермер"], k, "L")
for k in ["01", "05", "14", "21", "16"]: assoc(A["Модератор"], k, "L")
for k in ["18", "20"]: assoc(S["Kaspi Pay"], k, "R")
for k in ["10", "11"]: assoc(S["Логистический\nпартнёр"], k, "R")
assoc(S["Сервис SMS /\nemail / push"], "15", "R")

def dep(src, dst, label):
    sx, sy, _ = uc[src]; dx, dy, _ = uc[dst]
    p1 = boundary(sx, sy, dx, dy); p2 = boundary(dx, dy, sx, sy)
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14, ls="--",
                                 color="#222", lw=1.1, zorder=2, shrinkA=0, shrinkB=0))
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx, my + 0.12, label, fontsize=13, ha="center", va="bottom", style="italic",
            bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)

for s, d in [("08", "09"), ("08", "18"), ("12", "20"), ("05", "15"), ("10", "15")]: dep(s, d, "«include»")
for s, d in [("16", "02"), ("17", "06"), ("19", "09"), ("21", "13")]: dep(s, d, "«extend»")

fig.savefig("usecase.png", bbox_inches="tight", facecolor="white")
print("usecase.png готов")
