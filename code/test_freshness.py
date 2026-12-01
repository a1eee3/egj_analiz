"""Юнит-тесты правила свежести (зеркалят негативные тесты БД и тест-кейсы TC-10, TC-11)."""
import unittest
from datetime import datetime

from freshness_strategy import (Category, ProductBatch, DeliveryEstimator, OrderService,
                                KaspiPayAdapter, PerishablePolicy, NonPerishablePolicy)

DAIRY = Category("Молочная продукция", True, 24, 48)
VEG = Category("Свежие овощи", True, 36, 48)
BERRY = Category("Ягоды и зелень", True, 12, 12)
HONEY = Category("Мёд", False)
DISPATCH = datetime(2026, 11, 22, 9, 0)


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.p = PerishablePolicy()

    def test_milk_allowed(self):
        b = ProductBatch("Молоко", DAIRY, 3, datetime(2026, 11, 26, 6), 100)
        self.assertTrue(self.p.check(b, 16, DISPATCH).allowed)

    def test_cucumbers_shelf_life_too_short(self):          # TC-11 (негатив)
        b = ProductBatch("Огурцы", VEG, 2, datetime(2026, 11, 24, 5), 100)
        r = self.p.check(b, 3, DISPATCH)
        self.assertFalse(r.allowed)
        self.assertEqual(r.reason, "SHELF_LIFE_TOO_SHORT")

    def test_tomatoes_transit_too_long(self):               # TC-10 (негатив)
        b = ProductBatch("Помидоры", VEG, 2, datetime(2026, 11, 28, 5), 100)
        r = self.p.check(b, 48, DISPATCH)                   # нет прямого маршрута = 48 ч
        self.assertFalse(r.allowed)
        self.assertEqual(r.reason, "TRANSIT_TOO_LONG")

    def test_boundary_transit_equals_limit_is_allowed(self):
        b = ProductBatch("Клубника", BERRY, 4, datetime(2026, 11, 30, 0), 10)
        self.assertTrue(self.p.check(b, 12, DISPATCH).allowed)

    def test_non_perishable_always_allowed_if_not_expired(self):
        b = ProductBatch("Мёд", HONEY, 6, datetime(2028, 9, 1), 10)
        self.assertTrue(NonPerishablePolicy().check(b, 48, DISPATCH).allowed)


class OrderServiceTests(unittest.TestCase):
    def setUp(self):
        est = DeliveryEstimator({frozenset((2, 1)): 3})
        self.svc = OrderService(est, KaspiPayAdapter())

    def test_checkout_rejected_for_expiring_batch(self):
        b = ProductBatch("Огурцы", VEG, 2, datetime(2026, 11, 24, 5), 100)
        self.assertTrue(self.svc.checkout(1, [b], 1, DISPATCH, 1000).startswith("REJECTED"))

    def test_checkout_created_for_fresh_batch(self):
        b = ProductBatch("Помидоры", VEG, 2, datetime(2026, 11, 28, 5), 100)
        self.assertEqual(self.svc.checkout(2, [b], 1, DISPATCH, 1000), "CREATED")


if __name__ == "__main__":
    unittest.main()
