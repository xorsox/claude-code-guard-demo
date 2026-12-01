import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pricing import order_total  # noqa: E402


class OrderTotalTest(unittest.TestCase):
    def test_exact_money(self):
        # 0.1 + 0.2 is 0.30000000000000004 in floating point; money has to come out exact.
        self.assertEqual(order_total([0.1, 0.2], 0), Decimal("0.30"))

    def test_tax_rounds_half_up(self):
        # 10.00 * 1.0825 = 10.825, which rounds half up to 10.83.
        self.assertEqual(order_total(["10.00"], "0.0825"), Decimal("10.83"))

    def test_empty_order(self):
        self.assertEqual(order_total([], "0.07"), Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()
