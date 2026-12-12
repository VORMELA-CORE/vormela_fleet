import frappe
from frappe import _
from frappe.utils import cint, getdate, now_datetime

OWNED = "Company Owned"


def validate(doc, method=None):
	# Vehicles without a category belong to plain ERPNext use.
	if not doc.vf_category:
		return
	if not doc.company:
		frappe.throw(_("Company is required for a fleet vehicle."))
	validate_ownership(doc)
	validate_status(doc)
	validate_model_year(doc)
	validate_unique_chassis(doc)
	validate_service_plan(doc)


def on_update(doc, method=None):
	warn_upcoming_bookings(doc)
	if doc.has_value_changed("company"):
		frappe.db.set_value(
			"Fleet Document",
			{"reference_type": "Vehicle", "reference_name": doc.name},
			"company",
			doc.company,
		)


def get_dashboard_data(data):
	data.setdefault("non_standard_fieldnames", {})["Fleet Document"] = "reference_name"
	data.setdefault("dynamic_links", {})["reference_name"] = ["Vehicle", "reference_type"]
	rental = ["Rental Contract", "Vehicle Inspection", "Vehicle Damage"]
	fleet = ["Fleet Assignment", "Vehicle Maintenance", "Fleet Fuel Entry"]
	by_vehicle = dict.fromkeys([*rental, *fleet], "vehicle")
	data["non_standard_fieldnames"].update(by_vehicle)
	data.setdefault("transactions", []).extend(
		[
			{"label": _("Fleet"), "items": ["Fleet Document", *fleet]},
			{"label": _("Rental"), "items": rental},
		]
	)
	return data


def warn_upcoming_bookings(doc):
	if doc.vf_status == "In Service" or not doc.has_value_changed("vf_status"):
		return
	bookings = frappe.get_all(
		"Fleet Allocation",
		filters={
			"resource_type": "Vehicle",
			"resource": doc.name,
			"source_type": ("!=", "Vehicle Maintenance"),
		},
		or_filters=[["to_datetime", ">", now_datetime()], ["to_datetime", "is", "not set"]],
	)
	if count := len(bookings):
		frappe.msgprint(
			_("{0} upcoming bookings use this vehicle. Move them to another one.").format(count),
			indicator="orange",
		)


def validate_ownership(doc):
	doc.vf_ownership = doc.vf_ownership or OWNED
	if doc.vf_ownership == OWNED:
		doc.vf_owner = doc.vf_agreement_start = doc.vf_agreement_end = None
		validate_asset(doc)
		return

	doc.vf_asset = None
	if not doc.vf_owner:
		frappe.throw(_("Lessor / Owner is required for a {0} vehicle.").format(_(doc.vf_ownership)))
	start, end = doc.vf_agreement_start, doc.vf_agreement_end
	if start and end and getdate(end) < getdate(start):
		frappe.throw(_("Agreement End cannot be before Agreement Start."))


def validate_asset(doc):
	if doc.vf_asset and frappe.db.get_value("Asset", doc.vf_asset, "company") != doc.company:
		frappe.throw(_("Asset {0} belongs to another company.").format(doc.vf_asset))


def validate_status(doc):
	if doc.vf_status == "Sold" and doc.vf_ownership != OWNED:
		frappe.throw(_("Only a company owned vehicle can be marked Sold."))
	if doc.vf_status == "Returned to Owner" and doc.vf_ownership == OWNED:
		frappe.throw(_("A company owned vehicle cannot be returned to an owner."))


def validate_model_year(doc):
	latest = getdate().year + 1
	if doc.vf_model_year and not 1900 <= cint(doc.vf_model_year) <= latest:
		frappe.throw(_("Model Year must be between 1900 and {0}.").format(latest))


def validate_unique_chassis(doc):
	if not doc.chassis_no:
		return
	filters = {"chassis_no": doc.chassis_no, "name": ("!=", doc.name), "vf_category": ("is", "set")}
	if other := frappe.db.exists("Vehicle", filters):
		frappe.throw(
			_("Chassis number {0} is already used by vehicle {1}.").format(doc.chassis_no, other),
			frappe.DuplicateEntryError,
		)


def validate_service_plan(doc):
	names = set()
	for row in doc.get("vf_service_plan") or []:
		if not (row.every_months or row.every_km):
			frappe.throw(_("Give {0} an interval in months or km.").format(row.service))
		if row.service.casefold() in names:
			frappe.throw(_("{0} is in the service plan twice.").format(row.service))
		names.add(row.service.casefold())
		# The interval is counted from here until the service is first completed.
		row.last_done_on = row.last_done_on or getdate()
		row.last_done_km = row.last_done_km or doc.last_odometer
