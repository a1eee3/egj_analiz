"""Low-fi вайрфреймы 10 экранов АгроМост (основа для Figma). Запуск: python draw_wireframes.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
G, B, R, Y, L, INK = "#2E7D32", "#2B5FA8", "#C62828", "#F9A825", "#EEF2EE", "#222"
PW, PH = 360, 640

def phone(ax, ox, oy, title, els):
    ax.add_patch(FancyBboxPatch((ox, oy), PW, PH, boxstyle="round,pad=0,rounding_size=18", fc="white", ec="#333", lw=2))
    ax.add_patch(Rectangle((ox, oy + PH - 52), PW, 52, fc=G, ec=G))
    ax.text(ox + 16, oy + PH - 26, title, color="white", fontsize=11, weight="bold", va="center")
    y = oy + PH - 66
    for e in els:
        k = e[0]
        if k == "text":
            ax.text(ox + 16, y - 10, e[1], fontsize=8.5, va="center", color=e[2] if len(e) > 2 else INK); y -= 22
        elif k == "h":
            ax.text(ox + 16, y - 12, e[1], fontsize=10.5, weight="bold", va="center"); y -= 28
        elif k == "input":
            ax.add_patch(FancyBboxPatch((ox + 16, y - 36), PW - 32, 32, boxstyle="round,pad=0,rounding_size=6", fc="white", ec="#888"))
            ax.text(ox + 26, y - 20, e[1], fontsize=8.5, va="center", color="#777"); y -= 44
        elif k == "area":
            ax.add_patch(FancyBboxPatch((ox + 16, y - 90), PW - 32, 86, boxstyle="round,pad=0,rounding_size=6", fc="white", ec="#888"))
            ax.text(ox + 26, y - 20, e[1], fontsize=8.5, va="top", color="#777"); y -= 98
        elif k == "btn":
            col = e[2] if len(e) > 2 else G
            ax.add_patch(FancyBboxPatch((ox + 16, y - 38), PW - 32, 36, boxstyle="round,pad=0,rounding_size=8", fc=col, ec=col))
            ax.text(ox + PW / 2, y - 20, e[1], fontsize=9.5, weight="bold", color="white", ha="center", va="center"); y -= 46
        elif k == "btn2":
            w = (PW - 40) / 2
            for i, (t, c) in enumerate(e[1]):
                x0 = ox + 16 + i * (w + 8)
                ax.add_patch(FancyBboxPatch((x0, y - 34), w, 32, boxstyle="round,pad=0,rounding_size=8", fc=c, ec=c))
                ax.text(x0 + w / 2, y - 18, t, fontsize=8.5, weight="bold", color="white", ha="center", va="center")
            y -= 42
        elif k == "chips":
            x = ox + 16
            for t in e[1]:
                w = 18 + 7.0 * len(t)
                ax.add_patch(FancyBboxPatch((x, y - 26), w, 22, boxstyle="round,pad=0,rounding_size=10", fc=L, ec=G))
                ax.text(x + w / 2, y - 15, t, fontsize=7.5, ha="center", va="center"); x += w + 6
            y -= 34
        elif k == "card":
            h = 20 + 17 * len(e[2])
            ax.add_patch(FancyBboxPatch((ox + 16, y - h), PW - 32, h - 4, boxstyle="round,pad=0,rounding_size=8", fc=L, ec="#AAB8AA"))
            ax.text(ox + 26, y - 14, e[1], fontsize=9, weight="bold", va="center")
            for i, t in enumerate(e[2]):
                col = INK
                if t.startswith("!"): col, t = R, t[1:]
                if t.startswith("+"): col, t = G, t[1:]
                ax.text(ox + 26, y - 31 - 17 * i, t, fontsize=8, va="center", color=col)
            y -= h + 4
        elif k == "banner":
            col = e[2]
            h = 18 + 15 * len(e[1])
            ax.add_patch(FancyBboxPatch((ox + 16, y - h), PW - 32, h - 4, boxstyle="round,pad=0,rounding_size=6", fc=col + "22", ec=col))
            for i, t in enumerate(e[1]):
                ax.text(ox + 24, y - 14 - 15 * i, t, fontsize=7.8, va="center", color=col)
            y -= h + 4
        elif k == "img":
            ax.add_patch(Rectangle((ox + 16, y - 110), PW - 32, 106, fc="#DDE5DD", ec="#AAB8AA"))
            ax.plot([ox + 16, ox + PW - 16], [y - 110, y - 4], color="#AAB8AA"); ax.plot([ox + 16, ox + PW - 16], [y - 4, y - 110], color="#AAB8AA")
            y -= 118
        elif k == "steps":
            xs = [ox + 40 + i * 85 for i in range(4)]
            for i, t in enumerate(e[1]):
                done = i < e[2]
                ax.plot([xs[0], xs[3]], [y - 10, y - 10], color="#BBB", lw=2, zorder=1)
                ax.add_patch(plt.Circle((xs[i], y - 10), 8, fc=G if done else "white", ec=G, zorder=2))
                ax.text(xs[i], y - 30, t, fontsize=6.8, ha="center", va="center")
            y -= 46
        elif k == "stars":
            ax.text(ox + PW / 2, y - 22, "★ ★ ★ ★ ☆", fontsize=22, color=Y, ha="center", va="center"); y -= 50
        elif k == "gap":
            y -= e[1]
    ax.add_patch(Rectangle((ox, oy), PW, 44, fc="#F4F4F4", ec="#CCC"))
    for i, t in enumerate(["Каталог", "Корзина", "Заказы", "Профиль"]):
        ax.text(ox + 45 + i * 90, oy + 22, t, fontsize=7.5, ha="center", va="center", color="#555")

S = [
 ("S1 Вход / регистрация", [("chips", ["Вход", "Регистрация"]), ("text", "Я — ..."), ("chips", ["Покупатель", "Фермер"]),
   ("input", "Email"), ("input", "Пароль"), ("input", "Регион ▾"), ("btn", "Войти"), ("text", "Забыли пароль?", B)]),
 ("S2 Каталог", [("input", "Поиск: помидоры, молоко…"), ("chips", ["Овощи", "Молочное", "Мясо", "Фрукты"]),
   ("chips", ["Регион ▾", "Цена ▾", "Срок годности ▾"]),
   ("card", "Помидоры тепличные — 650 ₸/кг", ["Теплицы Талгар · Алматинская обл.", "Мин. партия 20 кг · годен до 28.11", "+✓ Доставим свежими (≈3 ч)"]),
   ("card", "Огурцы тепличные — 500 ₸/кг", ["Теплицы Талгар · Алматинская обл.", "Мин. партия 20 кг · годен до 24.11", "!⚠ Не успеет при отправке 22.11"]),
   ("card", "Молоко 3,2% — 280 ₸/л", ["Акмола Милк · Астана", "Мин. партия 50 л · годен до 26.11", "+✓ Доставим свежими (≈16 ч)"])]),
 ("S3 Карточка партии", [("img",), ("h", "Помидоры тепличные"), ("text", "Теплицы Талгар · ★ 4,8 (12 отзывов)"),
   ("card", "Партия №4", ["Цена: 650 ₸/кг · Мин. партия: 20 кг", "Дата сбора: 21.11 05:00", "Годен до: 28.11 05:00", "Доставка в Алматы: ≈3 ч"]),
   ("input", "Количество, кг (≥ 20)"), ("btn", "В корзину")]),
 ("S4 Корзина", [("card", "Помидоры тепличные · 50 кг", ["32 500 ₸", "+✓ Свежесть подтверждена"]),
   ("card", "Огурцы тепличные · 30 кг", ["15 000 ₸", "!✗ Не пройдёт проверку свежести"]),
   ("banner", ["Не успеет дойти свежим: годен до 24.11 05:00,", "после доставки нужен запас ≥ 48 ч."], R),
   ("btn", "Показать альтернативы", B), ("input", "Дата отправки: 22.11 09:00"), ("text", "Итого: 32 500 ₸"), ("btn", "Оформить заказ", "#9E9E9E")]),
 ("S5 Оформление", [("input", "г. Алматы, ул. Жандосова 58"), ("input", "Отправка: 22.11.2026 09:00"), ("h", "Способ оплаты"),
   ("card", "◉ Kaspi Pay", []), ("card", "○ Банковская карта", []), ("card", "○ Счёт для юрлица", []),
   ("text", "Итого к оплате: 32 500 ₸"), ("btn", "Оплатить 32 500 ₸")]),
 ("S6 Мои заказы", [("chips", ["Активные", "История"]),
   ("card", "Заказ №5 · 56 000 ₸", ["Акмола Милк · отправка 22.11 06:00", "ETA: 22.11 09:30"]),
   ("steps", ["Принят", "Подтверждён", "В пути", "Доставлен"], 1), ("btn", "Отменить заказ", R),
   ("card", "Заказ №1 · 32 500 ₸", ["Теплицы Талгар · доставлен 21.11 09:10"]), ("btn", "Оставить отзыв", B)]),
 ("S7 Кабинет фермера", [("chips", ["Товары", "Партии", "Хозяйство"]),
   ("banner", ["Огурцы: срок истекает через 59 ч", "Снизить цену или предложить скидку?"], Y),
   ("card", "Помидоры тепличные", ["+Одобрен · остаток 270 кг"]), ("card", "Огурцы тепличные", ["+Одобрен · остаток 300 кг"]),
   ("card", "Мёд цветочный", ["На модерации"]), ("btn", "+ Добавить товар"), ("btn", "+ Добавить партию", B)]),
 ("S8 Заказы фермера", [("chips", ["Новые", "В работе", "Завершены"]),
   ("card", "Заказ №5 · Руслан Ким", ["Молоко 3,2% · 200 л · 56 000 ₸", "Отправка: 22.11 06:00", "Оплата: ожидается"]),
   ("btn2", [("Подтвердить", G), ("Отклонить", R)]),
   ("card", "Заказ №4 · Мадина Жуманова", ["Помидоры · 80 кг · 52 000 ₸", "+Доставлен"])]),
 ("S9 Очередь модератора", [("chips", ["Товары (1)", "Отзывы (1)", "Жалобы"]),
   ("card", "Мёд цветочный · Пасека «Түркістан»", ["!Хозяйство НЕ верифицировано", "Документы: 2 файла · Фото: 3"]),
   ("area", "Причина решения…"), ("btn2", [("Одобрить", G), ("Отклонить", R)]), ("btn", "Вернуть на доработку", B)]),
 ("S10 Отзыв о заказе", [("text", "Заказ №1 · Теплицы Талгар"), ("stars",), ("area", "Что понравилось, что улучшить?"),
   ("text", "Отзыв проходит модерацию перед публикацией", "#777"), ("btn", "Отправить отзыв")]),
]

def sheet(items, fname, cols=3):
    rows = (len(items) + cols - 1) // cols
    gx, gy = 40, 70
    fig, ax = plt.subplots(figsize=((PW * cols + gx * (cols + 1)) / 100, (PH * rows + gy * rows + 30) / 100), dpi=110)
    ax.set_xlim(0, PW * cols + gx * (cols + 1)); ax.set_ylim(0, PH * rows + gy * rows + 30); ax.axis("off")
    for i, (t, els) in enumerate(items):
        r, c = divmod(i, cols)
        ox = gx + c * (PW + gx); oy = (rows - 1 - r) * (PH + gy) + 30
        phone(ax, ox, oy, t.split(" ", 1)[1], els)
        ax.text(ox + PW / 2, oy + PH + 22, t, fontsize=10, weight="bold", ha="center")
    fig.savefig(fname, bbox_inches="tight", facecolor="white"); plt.close(fig); print(fname)

sheet(S[:6], "wireframes_1.png")
sheet(S[6:], "wireframes_2.png")
