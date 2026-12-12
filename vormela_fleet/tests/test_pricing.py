from datetime import datetime

from frappe.tests import UnitTestCase

from vormela_fleet.pricing import cheapest_lines, rental_days

RATES = {"Day": 100, "Week": 500, "Month": 1500}


class UnitTestPricing(UnitTestCase):
	def test_every_started_day_counts_after_the_grace_period(self):
		start = datetime(2027, 1, 1, 10)
		for end, days in (
			(datetime(2027, 1, 1, 12), 1),
			(datetime(2027, 1, 2, 11), 1),
			(datetime(2027, 1, 2, 11, 1), 2),
		):
			self.assertEqual(rental_days(start, end, grace_minutes=60), days, end)

	def test_cheapest_combination(self):
		for days, total in ((1, 100), (4, 400), (6, 500), (8, 600), (30, 1500), (38, 2100)):
			lines = cheapest_lines(days, RATES)
			self.assertEqual(sum(quantity * rate for _unit, quantity, rate in lines), total, days)

	def test_missing_tiers(self):
		self.assertEqual(cheapest_lines(3, {"Week": 500}), [("Week", 1, 500)])
		self.assertEqual(cheapest_lines(9, {"Day": 100}), [("Day", 9, 100)])
		self.assertEqual(cheapest_lines(3, {}), [])
