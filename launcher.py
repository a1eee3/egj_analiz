"""АгроМост — запуск проекта из меню (.py или .exe).
Рядом с программой должны лежать папки db/ и code/ и файл report.docx."""
import os
import runpy
import sqlite3
import sys
import unittest

BASE = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
sys.path.insert(0, os.path.join(BASE, "code"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def build_db():
    runpy.run_path(os.path.join(BASE, "db", "build_db.py"), run_name="__main__")


def demo():
    runpy.run_path(os.path.join(BASE, "code", "freshness_strategy.py"), run_name="__main__")


def tests():
    suite = unittest.defaultTestLoader.discover(os.path.join(BASE, "code"))
    unittest.TextTestRunner(verbosity=2).run(suite)


def sql_shell():
    db = os.path.join(BASE, "db", "agromost.db")
    if not os.path.exists(db):
        build_db()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    print("SQL-консоль. Введите запрос (одной строкой). Пустая строка — выход.")
    print("Пример: SELECT * FROM categories;")
    while True:
        q = input("sql> ").strip()
        if not q:
            break
        try:
            cur = con.execute(q)
            if cur.description:
                print(" | ".join(d[0] for d in cur.description))
                for r in cur.fetchall():
                    print(" | ".join(str(x) for x in r))
            else:
                con.commit()
                print("OK")
        except sqlite3.Error as e:
            print("Ошибка:", e)


def open_report():
    p = os.path.join(BASE, "report.docx")
    if hasattr(os, "startfile"):
        os.startfile(p)
    else:
        print("Откройте файл вручную:", p)


MENU = [("Создать БД, выполнить запросы Q1–Q7 и тест триггера", build_db),
        ("Демо паттерна Strategy (проверка свежести)", demo),
        ("Запустить модульные тесты", tests),
        ("SQL-консоль к базе данных", sql_shell),
        ("Открыть отчёт report.docx", open_report)]

while True:
    print("\n=== АгроМост — запуск проекта ===")
    for i, (t, _) in enumerate(MENU, 1):
        print(f" {i}. {t}")
    print(" 0. Выход")
    c = input("Выбор: ").strip()
    if c == "0":
        break
    if c.isdigit() and 1 <= int(c) <= len(MENU):
        try:
            MENU[int(c) - 1][1]()
        except Exception as e:  # noqa
            print("Ошибка:", e)
        input("\nНажмите Enter, чтобы вернуться в меню...")
