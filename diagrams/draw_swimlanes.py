"""UML Activity диаграммы с дорожками (swimlanes). Запуск: python draw_swimlanes.py
Создаёт activity_order.png и activity_moderation.png"""
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
LW, ROWH, TOP = 2.1, 0.66, 0.55   # ширина дорожки, шаг строки, шапка (дюймы)
NW, NH = 1.85, 0.48               # размер блока действия
DW, DH = 1.9, 0.60                # размер ромба

COL = {"act": ("#DCE9F8", "#2B5FA8"), "dec": ("#FFF2CC", "#B58900"),
       "start": ("#222222", "#222222"), "end": ("#FFFFFF", "#222222")}

def build(lanes, nodes, edges, fname, rows):
    W, H = LW * len(lanes), TOP + ROWH * rows + 0.2
    fig, ax = plt.subplots(figsize=(W, H), dpi=170)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    lane_colors = ["#F7F9FC", "#FFFFFF"]
    for i, name in enumerate(lanes):
        ax.add_patch(Rectangle((i * LW, 0), LW, H, fc=lane_colors[i % 2], ec="#888", lw=0.9, zorder=0))
        ax.add_patch(Rectangle((i * LW, H - TOP + 0.1), LW, TOP - 0.1, fc="#2B5FA8", ec="#2B5FA8", zorder=1))
        ax.text(i * LW + LW / 2, H - TOP / 2 + 0.05, name, ha="center", va="center",
                color="white", fontsize=9.5, weight="bold", zorder=2)

    pos = {}
    def center(lane, row):
        return lane * LW + LW / 2, H - TOP - 0.1 - ROWH * (row + 0.5)

    for nid, nd in nodes.items():
        lane, row, text, kind = nd[:4]
        side = nd[4] if len(nd) > 4 else 'r'
        x, y = center(lane, row)
        fc, ec = COL[kind]
        if kind == "act":
            ax.add_patch(FancyBboxPatch((x - NW / 2, y - NH / 2), NW, NH, boxstyle="round,pad=0,rounding_size=0.08",
                                        fc=fc, ec=ec, lw=1.2, zorder=3))
            ax.text(x, y, "\n".join(textwrap.wrap(text, 25)), ha="center", va="center", fontsize=7.4, zorder=4)
            pos[nid] = dict(t=(x, y + NH / 2), b=(x, y - NH / 2), l=(x - NW / 2, y), r=(x + NW / 2, y))
        elif kind == "dec":
            ax.add_patch(Polygon([(x, y + DH / 2), (x + DW / 2, y), (x, y - DH / 2), (x - DW / 2, y)],
                                 closed=True, fc=fc, ec=ec, lw=1.2, zorder=3))
            ax.text(x, y, "\n".join(textwrap.wrap(text, 17)), ha="center", va="center", fontsize=6.8, zorder=4)
            pos[nid] = dict(t=(x, y + DH / 2), b=(x, y - DH / 2), l=(x - DW / 2, y), r=(x + DW / 2, y))
        elif kind == "start":
            ax.add_patch(Circle((x, y), 0.14, fc=fc, ec=ec, zorder=3))
            pos[nid] = dict(t=(x, y + 0.14), b=(x, y - 0.14), l=(x - 0.14, y), r=(x + 0.14, y))
        else:  # end
            ax.add_patch(Circle((x, y), 0.15, fc="white", ec=ec, lw=1.4, zorder=3))
            ax.add_patch(Circle((x, y), 0.09, fc=ec, ec=ec, zorder=4))
            pos[nid] = dict(t=(x, y + 0.15), b=(x, y - 0.15), l=(x - 0.15, y), r=(x + 0.15, y))
            if text:
                w = "\n".join(textwrap.wrap(text, 22))
                if side == "r":
                    ax.text(x + 0.25, y, w, ha="left", va="center", fontsize=6.8, zorder=4)
                elif side == "l":
                    ax.text(x - 0.25, y, w, ha="right", va="center", fontsize=6.8, zorder=4)
                else:
                    ax.text(x, y - 0.27, w, ha="center", va="top", fontsize=6.8, zorder=4)

    for e in edges:
        src, dst, label, sp, dp = e[:5]
        via = e[5] if len(e) > 5 else []
        p1, p2 = pos[src][sp], pos[dst][dp]
        pts = [p1] + via
        if not via:
            (x1, y1), (x2, y2) = p1, p2
            if abs(x1 - x2) < 1e-6 or abs(y1 - y2) < 1e-6:
                pass
            elif sp in "bt" and dp in "bt":
                ym = (y1 + y2) / 2; pts += [(x1, ym), (x2, ym)]
            elif sp in "bt" and dp in "lr":
                pts += [(x1, y2)]
            elif sp in "lr" and dp in "bt":
                pts += [(x2, y1)]
            else:
                xm = (x1 + x2) / 2; pts += [(xm, y1), (xm, y2)]
        pts.append(p2)
        for a, b in zip(pts[:-2], pts[1:-1]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#333", lw=1.0, zorder=2)
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.0, shrinkA=0, shrinkB=0), zorder=2)
        if label:
            (x1, y1) = pts[0]; (xn, yn) = pts[1]
            if sp == "l":   lx, ly, ha = (x1 + xn) / 2 if abs(xn - x1) < 0.5 else x1 - 0.05, y1 + 0.09, "center" if abs(xn - x1) < 0.5 else "right"
            elif sp == "r": lx, ly, ha = (x1 + xn) / 2 if abs(xn - x1) < 0.5 else x1 + 0.05, y1 + 0.09, "center" if abs(xn - x1) < 0.5 else "left"
            elif sp == "b": lx, ly, ha = x1 + 0.06, y1 - 0.09, "left"
            else:           lx, ly, ha = x1 + 0.06, y1 + 0.09, "left"
            ax.text(lx, ly, label, fontsize=7, weight="bold", ha=ha, va="center", color="#B00020", zorder=5)
    fig.savefig(fname, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(fname, "готов")

# ---------- Процесс 1: оформление заказа с проверкой свежести ----------
lanes1 = ["Покупатель", "Система", "Фермер", "Служба доставки"]
n1 = {
 "s":   (0, 0, "", "start"),
 "a1":  (0, 1, "Выбрать партии, указать дату отправки, нажать «Оформить»", "act"),
 "a2":  (1, 2, "Рассчитать время в пути и ETA по каждой позиции", "act"),
 "d1":  (1, 3, "Правило свежести выполнено?", "dec"),
 "fix": (0, 3, "Увидеть причину и альтернативы, изменить корзину", "act"),
 "a3":  (1, 4, "Зарезервировать остаток, создать заказ", "act"),
 "a4":  (1, 5, "Принять оплату через Kaspi Pay", "act"),
 "d2":  (1, 6, "Оплата прошла?", "dec"),
 "e1":  (0, 6, "Заказ не оформлен, остаток возвращён", "end", "b"),
 "a5":  (1, 7, "Уведомить фермера о новом заказе", "act"),
 "d3":  (2, 8, "Фермер подтверждает заказ?", "dec"),
 "a6":  (1, 8, "Отменить заказ, вернуть оплату", "act"),
 "e2":  (1, 9, "Заказ отменён", "end", "l"),
 "a7":  (2, 9, "Подготовить и упаковать продукцию", "act"),
 "a8":  (1, 10, "Создать отправку у логистического партнёра", "act"),
 "a9":  (3, 11, "Доставить заказ и подтвердить доставку", "act"),
 "a10": (0, 12, "Получить заказ, оставить отзыв", "act"),
 "e3":  (0, 13, "", "end"),
}
e1 = [
 ("s","a1","","b","t"), ("a1","a2","","r","t"), ("a2","d1","","b","t"),
 ("d1","fix","Нет","l","r"), ("fix","a1","","t","b"),
 ("d1","a3","Да","b","t"), ("a3","a4","","b","t"), ("a4","d2","","b","t"),
 ("d2","e1","Нет","l","r"), ("d2","a5","Да","b","t"),
 ("a5","d3","","r","t"),
 ("d3","a6","Нет","l","r"), ("a6","e2","","b","t"),
 ("d3","a7","Да","b","t"),
 ("a7","a8","","b","t"),
 ("a8","a9","","r","t"),
 ("a9","a10","","b","r"), ("a10","e3","","b","t"),
]
build(lanes1, n1, e1, "activity_order.png", 14)

# ---------- Процесс 2: публикация товара и модерация ----------
lanes2 = ["Фермер", "Система", "Модератор"]
n2 = {
 "s":   (0, 0, "", "start"),
 "b1":  (0, 1, "Заполнить карточку товара, загрузить фото и документы", "act"),
 "b2":  (1, 2, "Проверить обязательные поля и значения", "act"),
 "d1":  (1, 3, "Данные корректны?", "dec"),
 "fix": (0, 3, "Исправить данные по замечаниям", "act"),
 "b3":  (1, 4, "Сохранить товар со статусом «На модерации»", "act"),
 "b4":  (2, 5, "Открыть очередь, проверить документы, фото и срок годности", "act"),
 "d2":  (2, 6, "Товар одобрен?", "dec"),
 "b5":  (1, 6, "Сохранить причину отказа, уведомить фермера", "act"),
 "b6":  (1, 7, "Опубликовать товар в каталоге, уведомить фермера", "act"),
 "b7":  (0, 8, "Добавить партию: дата сбора, срок годности, количество", "act"),
 "e":   (0, 9, "", "end"),
}
e2 = [
 ("s","b1","","b","t"), ("b1","b2","","r","t"), ("b2","d1","","b","t"),
 ("d1","fix","Нет","l","r"), ("fix","b1","","t","b"),
 ("d1","b3","Да","b","t"), ("b3","b4","","r","t"), ("b4","d2","","b","t"),
 ("d2","b5","Нет","l","r"), ("b5","fix","","l","b"),
 ("d2","b6","Да","b","r"),
 ("b6","b7","","l","t"), ("b7","e","","b","t"),
]
build(lanes2, n2, e2, "activity_moderation.png", 10)
