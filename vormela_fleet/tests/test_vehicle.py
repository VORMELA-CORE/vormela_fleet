import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate

from vormela_fleet.tests.utils import make_company, make_fleet_vehicle, make_supplier, make_vehicle


class IntegrationTestVehicle(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def test_plain_erpnext_vehicle_is_not_restricted(self):
		vehicle = make_vehicle("PLAIN-1", chassis_no="SHARED")
		make_vehicle("PLAIN-2", chassis_no="SHARED")
		self.assertFalse(vehicle.vf_category)

	def test_fleet_vehicle_needs_a_company(self):
		vehicle = make_fleet_vehicle("NOCO-1", self.company)
		vehicle.company = None
		self.assertRaises(frappe.ValidationError, vehicle.save)

	def test_leased_vehicle_needs_an_owner(self):
		self.assertRaises(
			frappe.ValidationError, make_fleet_vehicle, "LEASE-1", self.company, vf_ownership="Leased"
		)

	def test_agreement_cannot_end_before_it_starts(self):
		self.assertRaises(
			frappe.ValidationError,
			make_fleet_vehicle,
			"LEASE-2",
			self.company,
			vf_ownership="Third Party",
			vf_owner=make_supplier(),
			vf_agreement_start="2027-02-01",
			vf_agreement_end="2027-01-01",
		)

	def test_owned_vehicle_drops_lease_details(self):
		vehicle = make_fleet_vehicle("LEASE-3", self.company, vf_ownership="Leased", vf_owner=make_supplier())
		vehicle.vf_ownership = "Company Owned"
		vehicle.save()
		self.assertFalse(vehicle.vf_owner)

	def test_status_must_match_ownership(self):
		owned = make_fleet_vehicle("STAT-1", self.company)
		owned.vf_status = "Returned to Owner"
		self.assertRaises(frappe.ValidationError, owned.save)

		leased = make_fleet_vehicle("STAT-2", self.company, vf_ownership="Leased", vf_owner=make_supplier())
		leased.vf_status = "Sold"
		self.assertRaises(frappe.ValidationError, leased.save)

	def test_model_year_range(self):
		for year in (1899, getdate().year + 2):
			self.assertRaises(
				frappe.ValidationError, make_fleet_vehicle, f"YEAR-{year}", self.company, vf_model_year=year
			)
		make_fleet_vehicle("YEAR-OK", self.company, vf_model_year=getdate().year + 1)

	def test_chassis_number_is_unique_in_the_fleet(self):
		make_fleet_vehicle("VIN-1", self.company, chassis_no="JT123")
		self.assertRaises(
			frappe.DuplicateEntryError, make_fleet_vehicle, "VIN-2", self.company, chassis_no="JT123"
		)

	def test_extra_fuel_types(self):
		options = frappe.get_meta("Vehicle").get_options("fuel_type").split("\n")
		self.assertEqual(options, ["Petrol", "Diesel", "Natural Gas", "Electric", "Hybrid", "LPG"])
