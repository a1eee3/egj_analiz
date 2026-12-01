"""АгроМост — «сложное место»: правило свежести скоропортящихся товаров.
Паттерн Strategy: у каждой категории своя политика проверки.
Дополнительно показан принцип DIP: OrderService зависит от интерфейса PaymentGateway,
а не от конкретного Kaspi Pay (Adapter).

Запуск демо:   python code/freshness_strategy.py
Запуск тестов: python -m unittest discover -s code -v
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta


# ---------- Модели (упрощённо, соответствуют таблицам БД) ----------
@dataclass(frozen=True)
class Category:
    name: str
    is_perishable: bool
    max_delivery_hours: float | None = None
    min_shelf_after_delivery_hours: float = 0.0


@dataclass(frozen=True)
class ProductBatch:
    product_name: str
    category: Category
    farm_region_id: int
    expires_at: datetime
    qty_available: float


@dataclass(frozen=True)
class FreshnessResult:
    allowed: bool
    reason: str = "OK"
    eta: datetime | None = None


# ---------- Strategy ----------
class FreshnessPolicy(ABC):
    """Интерфейс стратегии проверки свежести."""

    @abstractmethod
    def check(self, batch: ProductBatch, transit_hours: float, dispatch_at: datetime) -> FreshnessResult:
        ...


class PerishablePolicy(FreshnessPolicy):
    """Скоропортящиеся: время в пути <= лимита И остаток срока после доставки >= минимума."""

    def check(self, batch, transit_hours, dispatch_at):
        cat = batch.category
        eta = dispatch_at + timedelta(hours=transit_hours)
        if transit_hours > cat.max_delivery_hours:
            return FreshnessResult(False, "TRANSIT_TOO_LONG", eta)
        need_until = eta + timedelta(hours=cat.min_shelf_after_delivery_hours)
        if need_until > batch.expires_at:
            return FreshnessResult(False, "SHELF_LIFE_TOO_SHORT", eta)
        return FreshnessResult(True, "OK", eta)


class NonPerishablePolicy(FreshnessPolicy):
    """Мёд, крупы: ограничений по свежести нет (только непросроченность)."""

    def check(self, batch, transit_hours, dispatch_at):
        eta = dispatch_at + timedelta(hours=transit_hours)
        if eta > batch.expires_at:
            return FreshnessResult(False, "EXPIRED", eta)
        return FreshnessResult(True, "OK", eta)


def policy_for(category: Category) -> FreshnessPolicy:
    """Фабрика: выбирает стратегию по категории.
    Новая политика (например, замороженные продукты) = новый класс + одна строка здесь."""
    return PerishablePolicy() if category.is_perishable else NonPerishablePolicy()


# ---------- Оценка времени в пути ----------
class DeliveryEstimator:
    DEFAULT_SAME_REGION = 2.0
    DEFAULT_NO_ROUTE = 48.0

    def __init__(self, transit: dict[frozenset, float]):
        self._transit = transit

    def transit_hours(self, region_a: int, region_b: int) -> float:
        if region_a == region_b:
            return self.DEFAULT_SAME_REGION
        return self._transit.get(frozenset((region_a, region_b)), self.DEFAULT_NO_ROUTE)


# ---------- DIP + Adapter: оплата ----------
class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, order_id: int, amount: float) -> bool: ...

    @abstractmethod
    def refund(self, order_id: int, amount: float) -> bool: ...


class KaspiPayAdapter(PaymentGateway):
    """Адаптер к внешнему API Kaspi Pay (заглушка: реальный HTTP-вызов подставляется здесь)."""

    def charge(self, order_id: int, amount: float) -> bool:
        print(f"[KaspiPay] списание {amount:.0f} ₸ по заказу {order_id}")
        return True

    def refund(self, order_id: int, amount: float) -> bool:
        print(f"[KaspiPay] возврат {amount:.0f} ₸ по заказу {order_id}")
        return True


# ---------- Сервис заказов ----------
class OrderService:
    """SRP: только оркестрация оформления. Свежесть, время в пути, оплата — зависимости."""

    def __init__(self, estimator: DeliveryEstimator, gateway: PaymentGateway):
        self._estimator = estimator
        self._gateway = gateway

    def check_cart(self, batches: list[ProductBatch], buyer_region_id: int, dispatch_at: datetime):
        results = []
        for b in batches:
            hours = self._estimator.transit_hours(b.farm_region_id, buyer_region_id)
            results.append((b, policy_for(b.category).check(b, hours, dispatch_at)))
        return results

    def checkout(self, order_id, batches, buyer_region_id, dispatch_at, amount) -> str:
        violations = [(b, r) for b, r in self.check_cart(batches, buyer_region_id, dispatch_at) if not r.allowed]
        if violations:
            return "REJECTED: " + ", ".join(f"{b.product_name} ({r.reason})" for b, r in violations)
        if not self._gateway.charge(order_id, amount):
            return "PAYMENT_FAILED"
        return "CREATED"


# ---------- Демо (те же данные, что в db/schema.sql) ----------
if __name__ == "__main__":
    dairy = Category("Молочная продукция", True, 24, 48)
    veg = Category("Свежие овощи", True, 36, 48)
    berry = Category("Ягоды и зелень", True, 12, 12)
    honey = Category("Мёд и крупы", False)

    cucumbers = ProductBatch("Огурцы", veg, 2, datetime(2026, 11, 24, 5), 300)
    strawberry = ProductBatch("Клубника", berry, 4, datetime(2026, 11, 23, 4), 50)
    milk = ProductBatch("Молоко", dairy, 3, datetime(2026, 11, 26, 6), 500)
    honey_b = ProductBatch("Мёд", honey, 6, datetime(2028, 9, 1), 100)

    est = DeliveryEstimator({frozenset((2, 1)): 3, frozenset((4, 1)): 9, frozenset((3, 1)): 16})
    svc = OrderService(est, KaspiPayAdapter())
    dispatch = datetime(2026, 11, 22, 9, 0)

    print("Покупатель в Алматы (регион 1), отправка 22.11.2026 09:00")
    for b, r in svc.check_cart([cucumbers, strawberry, milk, honey_b], 1, dispatch):
        print(f"  {b.product_name:<10} -> {'ДА ' if r.allowed else 'НЕТ'} {r.reason:<22} ETA {r.eta:%d.%m %H:%M}")
    print("Оформление корзины {молоко}:", svc.checkout(1, [milk], 1, dispatch, 28000))
    print("Оформление корзины {огурцы}:", svc.checkout(2, [cucumbers], 1, dispatch, 15000))
