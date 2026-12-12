import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, get_datetime, now_datetime, nowdate

from vormela_fleet.tests.utils import (
	make_company,
	make_customer,
	make_document,
	make_driver,
	make_fleet_vehicle,
	make_priced_category,
	make_reservation,
	make_user,
)


class IntegrationTestContract(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = make_company("North Fleet", "NF")

	def setUp(self):
		self.category = make_priced_category(
			"Compact",
			{"Day": 50, "Week": 300},
			terms_currency="USD",
			deposit_amount=200,
			included_km_per_day=100,
			excess_km_rate=2,
		)
		frappe.db.set_value("Vehicle Category", self.category, "turnaround_minutes", 0)
		self.vehicle = self.add_vehicle("A")
		self.renter = make_driver(
			"Ayesha Khan",
			vf_driver_kind="Customer",
			vf_customer=make_customer(),
			license_number="LIC-1",
			expiry_date=add_days(nowdate(), 365),
		)

	def tearDown(self):
		frappe.db.rollback()

	def test_price_and_terms_are_fixed_on_the_contract(self):
		contract = self.contract()
		self.assertEqual(
			(
				contract.rental_amount,
				contract.deposit_amount,
				contract.included_km_per_day,
				contract.currency,
			),
			(100, 200, 100, "USD"),
		)
		contract.submit()
		self.assertEqual((contract.status, contract.vehicle), ("Confirmed", self.vehicle))
		self.assertEqual(self.allocation(contract).is_out, 0)

	def test_reservation_hands_its_allocation_to_the_contract(self):
		reservation = make_reservation(self.company, self.category, start=0, days=2)
		contract = self.contract(
			reservation=reservation.name,
			start_datetime=reservation.pickup_datetime,
			end_datetime=reservation.return_datetime,
			submit=True,
		)
		self.assertEqual(frappe.db.count("Fleet Allocation", {"resource": self.vehicle}), 1)
		self.assertEqual(self.allocation(contract).source_name, contract.name)
		reservation.reload()
		self.assertEqual(reservation.status, "Converted")
		reservation.status = "Cancelled"
		self.assertRaises(frappe.ValidationError, reservation.save)
		self.assertRaises(frappe.ValidationError, self.contract, reservation=reservation.name)

	def test_a_user_cannot_mark_a_reservation_converted(self):
		reservation = make_reservation(self.company, self.category)
		reservation.status = "Converted"
		self.assertRaises(frappe.ValidationError, reservation.save)

	def test_cancelling_frees_the_vehicle_and_allows_a_new_contract(self):
		reservation = make_reservation(self.company, self.category)
		contract = self.contract(reservation=reservation.name, submit=True)
		contract.cancel()
		self.assertEqual(contract.status, "Cancelled")
		self.assertIsNone(self.allocation(contract))
		self.contract(reservation=reservation.name, submit=True)

	def test_handover_and_return(self):
		contract = self.contract(submit=True)
		handover = self.inspect(contract, "Handover", 1000)
		self.assertEqual((contract.status, contract.odometer_out), ("Active", 1000))
		self.assertEqual(self.allocation(contract).is_out, 1)
		self.assertRaises(frappe.ValidationError, contract.cancel)

		contract.reload()
		returned = self.inspect(contract, "Return", 1150)
		self.assertEqual((contract.status, contract.odometer_in), ("Returned", 1150))
		self.assertEqual(self.allocation(contract).is_out, 0)
		self.assertEqual(len(returned.items), len(handover.items))
		self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1150)
		self.assertEqual(contract.charges, [])
		# Early return frees the rest of the period.
		self.contract(submit=True, start_datetime=add_to_date(now_datetime(), hours=1))

	def test_late_return_and_extra_km_are_charged(self):
		contract = self.contract(submit=True)
		self.inspect(contract, "Handover", 1000)
		self.move_into_the_past(contract, days=4)
		self.inspect(contract, "Return", 1500)
		self.assertEqual(
			[(row.charge_type, row.amount, row.is_automatic) for row in contract.charges],
			[("Extra Time", 100, 1), ("Excess Km", 200, 1)],
		)
		self.assertEqual((contract.total_charges, contract.total_amount), (300, 400))

	def test_cancelling_the_inspections_restores_everything(self):
		contract = self.contract(submit=True)
		handover = self.inspect(contract, "Handover", 1020)
		self.move_into_the_past(contract, days=4)
		returned = self.inspect(contract, "Return", 9000)
		frappe.db.savepoint("refused_cancel")
		self.assertRaises(frappe.ValidationError, handover.cancel)
		frappe.db.rollback(save_point="refused_cancel")  # as the failed request would

		handover.reload()
		returned.cancel()
		contract.reload()
		self.assertEqual((contract.status, contract.odometer_in, contract.charges), ("Active", 0, []))
		self.assertEqual(self.allocation(contract).is_out, 1)
		self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1020)

		handover.cancel()
		contract.reload()
		self.assertEqual((contract.status, contract.handed_over_at), ("Confirmed", None))
		self.assertEqual(self.allocation(contract).is_out, 0)
		self.assertEqual(frappe.db.get_value("Vehicle", self.vehicle, "last_odometer"), 1000)

	def test_overdue_vehicle_cannot_be_booked(self):
		contract = self.contract(submit=True)
		self.inspect(contract, "Handover", 1000)
		self.move_into_the_past(contract, days=4)
		self.assertRaises(
			frappe.ValidationError,
			self.contract,
			submit=True,
			start_datetime=add_days(now_datetime(), 10),
			end_datetime=add_days(now_datetime(), 12),
		)

	def test_extension_keeps_the_vehicle_out_and_adds_the_price(self):
		contract = self.contract(submit=True)
		self.inspect(contract, "Handover", 1000)
		self.contract(
			submit=True,
			start_datetime=add_days(contract.start_datetime, 10),
			end_datetime=add_days(contract.start_datetime, 12),
		)
		contract.extend_rental(str(add_days(contract.start_datetime, 5)))
		contract.reload()
		self.assertEqual((contract.rental_amount, contract.total_amount), (250, 250))
		self.assertEqual(self.allocation(contract).is_out, 1)
		self.assertEqual(self.allocation(contract).to_datetime, get_datetime(contract.end_datetime))
		self.assertRaises(
			frappe.ValidationError, contract.extend_rental, str(add_days(contract.start_datetime, 11))
		)
		self.assertRaises(
			frappe.ValidationError, contract.extend_rental, str(add_days(contract.start_datetime, 1))
		)

	def test_handover_needs_a_valid_licence(self):
		contract = self.contract(submit=True, drivers=[])
		self.assertRaises(frappe.ValidationError, self.inspect, contract, "Handover", 1000)
		frappe.db.set_value("Driver", self.renter, "expiry_date", add_days(nowdate(), 1))
		contract = self.contract(
			submit=True,
			vehicle=self.add_vehicle("B"),
			end_datetime=add_days(now_datetime(), 3),
		)
		self.assertRaisesRegex(frappe.ValidationError, "licence", self.inspect, contract, "Handover", 1000)

	def test_driver_of_another_customer_is_refused(self):
		other = make_driver("Other Renter", vf_driver_kind="Customer", vf_customer=make_customer("Other"))
		self.assertRaises(frappe.ValidationError, self.contract, drivers=[{"driver": other}])

	def test_expired_insurance_stops_the_handover(self):
		make_document(self.vehicle, expires_on=add_days(nowdate(), -1))
		contract = self.contract(submit=True)
		self.assertRaisesRegex(frappe.ValidationError, "expired", self.inspect, contract, "Handover", 1000)

	def test_odometer_cannot_go_back(self):
		contract = self.contract(submit=True)
		self.assertRaises(frappe.ValidationError, self.inspect, contract, "Handover", 900)

	def test_damage_is_charged_once(self):
		contract = self.contract(submit=True)
		self.inspect(contract, "Handover", 1000)
		inspection = self.inspect(contract, "Return", 1010)
		damage = frappe.get_doc(
			{
				"doctype": "Vehicle Damage",
				"vehicle": self.vehicle,
				"inspection": inspection.name,
				"description": "Scratched door",
				"status": "Written Off",
			}
		).insert()
		self.assertEqual((damage.status, damage.rental_contract), ("Open", contract.name))

		charge = {"charge_type": "Damage", "amount": 80, "reason": "Door repair", "damage": damage.name}
		contract.append("charges", charge)
		contract.save()
		self.assertEqual(contract.total_amount, 180)
		self.assertEqual(frappe.db.get_value("Vehicle Damage", damage.name, "status"), "Charged")
		contract.append("charges", charge)
		self.assertRaises(frappe.ValidationError, contract.save)

		contract.reload()
		contract.set("charges", [])
		contract.save()
		self.assertEqual(frappe.db.get_value("Vehicle Damage", damage.name, "status"), "Open")
		contract.append("charges", {"charge_type": "Cleaning", "amount": -5, "reason": "x"})
		self.assertRaises(frappe.ValidationError, contract.save)

	def test_agent_runs_the_rental_but_cannot_change_money(self):
		agent = make_user("con.agent@example.com", "Fleet Rental Agent", "Sales User")
		with self.set_user(agent):
			contract = self.contract(
				rental_amount=1,
				deposit_amount=1,
				charges=[{"charge_type": "Adjustment", "amount": -90, "reason": "x"}],
			)
			self.assertEqual(
				(contract.rental_amount, contract.deposit_amount, contract.charges), (100, 200, [])
			)
			contract.submit()
			self.inspect(contract, "Handover", 1000)
			self.move_into_the_past(contract, days=4)
			self.inspect(contract, "Return", 1000)
			self.assertEqual(contract.total_amount, 200)
			contract.set("charges", [])
			contract.save()
			contract.reload()
			self.assertEqual(len(contract.charges), 1)
			self.assertFalse(contract.has_permission("cancel"))

		manager = make_user("con.manager@example.com", "Fleet Rental Manager", "Sales User")
		with self.set_user(manager):
			contract.set("charges", [])
			contract.save()
			self.assertEqual(contract.total_amount, 100)

	def test_agent_cannot_backdate_a_return(self):
		agent = make_user("con.agent@example.com", "Fleet Rental Agent", "Sales User")
		contract = self.contract(submit=True)
		self.inspect(contract, "Handover", 1000)
		self.move_into_the_past(contract, days=4)
		with self.set_user(agent):
			returned = self.inspect(contract, "Return", 1000, inspected_at=add_days(now_datetime(), -3))
		self.assertGreater(returned.inspected_at, add_to_date(now_datetime(), minutes=-1))
		self.assertEqual(contract.total_charges, 100)

	def test_chauffeur_sees_the_booking_but_not_the_contract(self):
		# Change history would show a driver the money, so contracts stay closed to them.
		user = make_user("con.driver@example.com", "Fleet Driver")
		chauffeur = make_driver("Assigned Chauffeur", user=user)
		contract = self.contract(submit=True, driver=chauffeur)
		for doctype in ("Rental Contract", "Vehicle Inspection", "Vehicle Damage"):
			self.assertFalse(frappe.has_permission(doctype, "read", user=user), doctype)
		with self.set_user(user):
			self.assertEqual(frappe.get_list("Fleet Allocation", pluck="source_name"), [contract.name])

	def test_rental_files_must_be_private(self):
		contract = self.contract()
		file = {
			"doctype": "File",
			"file_name": "photo.txt",
			"content": "x",
			"attached_to_doctype": contract.doctype,
			"attached_to_name": contract.name,
		}
		self.assertRaises(frappe.ValidationError, frappe.get_doc(file).insert)
		frappe.get_doc({**file, "is_private": 1}).insert()

	def contract(self, submit=False, **values):
		start = values.get("start_datetime") or now_datetime().replace(microsecond=0)
		contract = frappe.get_doc(
			{
				"doctype": "Rental Contract",
				"customer": make_customer(),
				"company": self.company,
				"vehicle_category": self.category,
				"price_list": "Rental Rates",
				"start_datetime": start,
				"end_datetime": add_days(start, 2),
				"drivers": [{"driver": self.renter}],
				**values,
			}
		).insert()
		return contract.submit() if submit else contract

	def inspect(self, contract, inspection_type, odometer, **values):
		inspection = frappe.get_doc(
			{
				"doctype": "Vehicle Inspection",
				"rental_contract": contract.name,
				"inspection_type": inspection_type,
				"inspected_at": now_datetime(),
				"odometer": odometer,
				"fuel_level": "Full",
				**values,
			}
		).insert()
		inspection.submit()
		contract.reload()
		return inspection

	def move_into_the_past(self, contract, days):
		"""As if the two day rental had started this many days ago."""
		start = add_days(now_datetime().replace(microsecond=0), -days)
		values = {"start_datetime": start, "end_datetime": add_days(start, 2), "handed_over_at": start}
		frappe.db.set_value("Rental Contract", contract.name, values)
		frappe.db.set_value(
			"Fleet Allocation",
			{"source_name": contract.name},
			{"from_datetime": start, "to_datetime": add_days(start, 2)},
		)
		contract.reload()

	def allocation(self, contract):
		return frappe.db.get_value(
			"Fleet Allocation",
			{"source_name": contract.name, "resource_type": "Vehicle"},
			["source_name", "is_out", "to_datetime"],
			as_dict=True,
		)

	def add_vehicle(self, suffix):
		plate = f"{self._testMethodName[5:25]}-{suffix}".upper()
		return make_fleet_vehicle(plate, self.company, vf_category=self.category).name
