"""Собирает agromost.db из schema.sql, запускает queries.sql и показывает результаты.
Запуск (из папки проекта):  python db/build_db.py
"""
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
DB = HERE / "agromost.db"

if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)
con.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
print("OK: база создана ->", DB)

for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t:<18} {n} строк")

# --- негативный тест: правило свежести должно сработать ---
print("\nНегативный тест (огурцы -> Алматы, отправка 22.11 09:00, срок до 24.11 05:00):")
con.execute("INSERT INTO orders (id,buyer_id,farm_id,status,planned_dispatch_at,delivery_address,created_at)"
            " VALUES (99,5,2,'NEW','2026-11-22 09:00:00','тест','2026-11-21 18:00:00')")
try:
    con.execute("INSERT INTO order_items (order_id,batch_id,quantity,unit_price) VALUES (99,5,30,500)")
    print("  ОШИБКА: вставка прошла, а не должна была!")
except sqlite3.DatabaseError as e:
    print("  ожидаемо отклонено:", e)
con.rollback()

# --- запросы ---
text = (HERE / "queries.sql").read_text(encoding="utf-8")
for block in re.split(r"\n(?=-- Q\d)", text):
    m = re.match(r"-- (Q\d\..*)", block)
    if not m:
        continue
    print("\n" + "=" * 70 + "\n" + m.group(1))
    cur = con.execute(re.sub(r"^--.*$", "", block, flags=re.M).strip())
    cols = [d[0] for d in cur.description]
    print(" | ".join(cols))
    for row in cur.fetchall():
        print(" | ".join(str(x) for x in row))
con.close()
