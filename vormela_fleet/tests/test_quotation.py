import frappe
from frappe.tests import IntegrationTestCase

from vormela_fleet.tests.utils import (
	ensure,
	make_category,
	make_company,
	make_customer,
	make_fiscal_year,
	make_fleet_vehicle,
	make_price,
	make_priced_category,
	make_reservation,
)


class IntegrationTestQuotation(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")
		make_fiscal_year()
		# ERPNext's setup ships Day and Week only.
		frappe.db.delete("UOM", {"name": "Month"})
		cls.category = make_priced_category("Sedan", {"Day": 50, "Week": 300})
		make_price("Sedan Rental", "Day", 40, customer=make_customer("Frequent Renter"))
		make_fleet_vehicle("QUOTE-1", cls.company, vf_category=cls.category)

	def test_rental_item_gets_week_and_month_units(self):
		units = {row.uom: row.conversion_factor for row in frappe.get_doc("Item", "Sedan Rental").uoms}
		self.assertEqual(units, {"Day": 1, "Week": 7, "Month": 30})

	def test_rental_item_must_be_a_day_service(self):
		ensure(
			{
				"doctype": "Item",
				"item_code": "Boxed Thing",
				"item_group": "Rentals",
				"stock_uom": "Week",
				"is_stock_item": 0,
			},
			"Boxed Thing",
		)
		category = frappe.get_doc("Vehicle Category", make_category("Wrong Item"))
		category.rental_item = "Boxed Thing"
		self.assertRaises(frappe.ValidationError, category.save)

	def test_estimate_uses_the_cheapest_rates(self):
		self.assertEqual(self.enquiry(days=3).estimated_amount, 150)
		self.assertEqual(self.enquiry(days=8).estimated_amount, 350)

	def test_customer_price_wins(self):
		reservation = self.enquiry(days=3, customer=make_customer("Frequent Renter"))
		self.assertEqual(reservation.estimated_amount, 120)

	def test_later_price_change_keeps_the_estimate(self):
		reservation = self.enquiry(days=3)
		price = {"item_code": "Sedan Rental", "uom": "Day", "customer": ("is", "not set")}
		self.addCleanup(frappe.db.set_value, "Item Price", price, "price_list_rate", 50)
		frappe.db.set_value("Item Price", price, "price_list_rate", 99)
		reservation.notes = "Called to confirm"
		reservation.save()
		self.assertEqual(reservation.estimated_amount, 150)

	def test_one_quotation_per_reservation(self):
		reservation = self.enquiry(days=8)
		name = reservation.make_quotation()
		self.assertEqual(reservation.make_quotation(), name)
		quotation = frappe.get_doc("Quotation", name)
		self.assertEqual(
			sorted((row.uom, row.qty, row.rate) for row in quotation.items),
			[("Day", 1, 50), ("Week", 1, 300)],
		)
		self.assertEqual(quotation.net_total, 350)

	def enquiry(self, days, **values):
		return make_reservation(
			self.company,
			self.category,
			days=days,
			status="Enquiry",
			price_list="Rental Rates",
			**values,
		)
