import math
from collections import Counter
from datetime import datetime

from erpnext.stock.get_item_details import get_item_price
from frappe.utils import flt

TIER_DAYS = {"Day": 1, "Week": 7, "Month": 30}


def rental_days(start: datetime, end: datetime, grace_minutes: int = 0) -> int:
	seconds = (end - start).total_seconds() - grace_minutes * 60
	return max(math.ceil(seconds / 86400), 1)


def cheapest_lines(days: int, rates: dict[str, float]) -> list[tuple[str, int, float]]:
	"""(unit, quantity, rate) covering the days at the lowest total, so 6 days never cost more than a week."""
	if not rates:
		return []
	best = [(0.0, ())]

	def extend(day, unit):
		cost, units = best[max(day - TIER_DAYS[unit], 0)]
		return cost + rates[unit], (*units, unit)

	for day in range(1, days + 1):
		best.append(min(extend(day, unit) for unit in rates))
	return [(unit, count, rates[unit]) for unit, count in Counter(best[days][1]).items()]


def total(days: int, rates: dict[str, float]) -> float:
	return sum(quantity * rate for _unit, quantity, rate in cheapest_lines(days, rates))


def get_rates(item: str, price_list: str, customer: str, date) -> dict[str, float]:
	rates = {}
	for unit in TIER_DAYS:
		context = {"price_list": price_list, "customer": customer, "uom": unit, "transaction_date": date}
		prices = get_item_price(context, item)
		if prices and prices[0].uom == unit:
			rates[unit] = flt(prices[0].price_list_rate)
	return rates
