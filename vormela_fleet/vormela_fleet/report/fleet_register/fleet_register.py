import frappe
from frappe import _

from vormela_fleet.utils import column
from vormela_fleet.vormela_fleet.doctype.fleet_document.fleet_document import get_current_documents

FILTERS = {
	"company": "company",
	"category": "vf_category",
	"ownership": "vf_ownership",
	"status": "vf_status",
}


def execute(filters: dict | None = None):
	vehicles = get_vehicles(filters or {})
	add_next_expiry(vehicles)
	return get_columns(), vehicles


def get_vehicles(filters):
	conditions = {"vf_category": ("is", "set")}
	conditions.update({column: filters[key] for key, column in FILTERS.items() if filters.get(key)})
	return frappe.get_list(
		"Vehicle",
		filters=conditions,
		fields=[
			"name",
			"make",
			"model",
			"vf_model_year",
			"vf_category",
			"vf_ownership",
			"vf_owner",
			"vf_status",
			"vf_home_location",
			"last_odometer",
			"company",
		],
		order_by="name asc",
	)


def add_next_expiry(vehicles):
	documents = get_current_documents(
		{"reference_type": "Vehicle", "reference_name": ("in", [row.name for row in vehicles])}
	)
	next_expiry = {}
	for document in sorted((d for d in documents if d.expires_on), key=lambda d: d.expires_on):
		next_expiry.setdefault(document.reference_name, document)
	for vehicle in vehicles:
		if document := next_expiry.get(vehicle.name):
			vehicle.next_expiry = document.expires_on
			vehicle.expiring_document = _(document.document_type)


def get_columns():
	return [
		column("name", _("Vehicle"), "Link", options="Vehicle"),
		column("make", _("Make")),
		column("model", _("Model")),
		column("vf_model_year", _("Year"), width=70),
		column("vf_category", _("Category"), "Link", options="Vehicle Category"),
		column("vf_ownership", _("Ownership")),
		column("vf_owner", _("Lessor / Owner"), "Link", options="Supplier"),
		column("vf_status", _("Status")),
		column("vf_home_location", _("Location"), "Link", options="Location"),
		column("last_odometer", _("Odometer"), "Int", 100),
		column("next_expiry", _("Next Expiry"), "Date"),
		column("expiring_document", _("Document")),
		column("company", _("Company"), "Link", options="Company"),
	]
