"""ДО рефакторинга: первая «наивная» версия, нарушающая SOLID (для раздела отчёта).
Не используется в системе — оставлена как иллюстрация найденных нарушений."""
from datetime import timedelta
import requests  # прямая зависимость от внешнего сервиса


class Order:
    # Нарушение SRP: заказ считает сумму, проверяет свежесть, берёт деньги и шлёт SMS
    def __init__(self, items, buyer, dispatch_at):
        self.items, self.buyer, self.dispatch_at = items, buyer, dispatch_at

    def total(self):
        return sum(i.qty * i.price for i in self.items)

    def check_freshness(self, transit_hours):
        for i in self.items:
            # Нарушение OCP: для каждой новой категории придётся править этот if/elif
            if i.category == "dairy":
                ok = transit_hours <= 24 and self.dispatch_at + timedelta(hours=transit_hours + 48) <= i.expires_at
            elif i.category == "vegetables":
                ok = transit_hours <= 36 and self.dispatch_at + timedelta(hours=transit_hours + 48) <= i.expires_at
            elif i.category == "honey":
                ok = True
            else:
                ok = False
            if not ok:
                return False
        return True

    def pay(self):
        # Нарушение DIP: высокоуровневая логика зависит от конкретного HTTP-клиента Kaspi
        return requests.post("https://kaspi.example/pay", json={"amount": self.total()}).ok

    def notify_farmer(self):
        requests.post("https://sms.example/send", json={"text": "Новый заказ"})
