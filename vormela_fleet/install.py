import frappe
from frappe import _
from frappe.core.doctype.navbar_settings.navbar_settings import sync_standard_items
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.permissions import add_permission, update_permission_property

from vormela_fleet import demo
from vormela_fleet.custom_fields import CUSTOM_FIELDS
from vormela_fleet.pricing import TIER_DAYS

RENTAL_STAFF = ("Fleet Rental Manager", "Fleet Rental Agent")
ROLES = (*RENTAL_STAFF, "Fleet Driver")
VEHICLE_READERS = ("Maintenance Manager", "Accounts Manager", "Accounts User")
EXTRA_FUEL_TYPES = ("Hybrid", "LPG")
# Customers, items and quotations come from ERPNext's own selling role.
ROLE_PROFILES = {role: (role, "Sales User") for role in RENTAL_STAFF}

# A rule here makes the site keep its own copy of that DocType's permissions.
STANDARD_PERMISSIONS = {
	"Vehicle": {role: ("read", "report") for role in (*RENTAL_STAFF, *VEHICLE_READERS)},
	"Driver": {role: ("read", "write", "create") for role in RENTAL_STAFF},
	"Location": {role: ("read",) for role in (*RENTAL_STAFF, "Fleet Manager")},
}


def after_install():
	create_roles()
	create_role_profiles()
	create_rental_units()
	set_up_standard_fields()
	grant_standard_permissions()
	save_default_settings()
	sync_standard_items()


def before_uninstall():
	# Uninstalling drops the list of demo records, after which they could not be told from real ones.
	if demo.has_transactions():
		frappe.throw(_("Remove the demo data from Fleet Settings first."))
	frappe.db.delete("Navbar Item", {"action": "vormela_fleet.support.open()"})
	delete_onboarding_steps()
	frappe.db.delete("Custom DocPerm", {"role": ("in", ROLES)})
	# These roles are ERPNext's: take back only a read rule, not one a site gave more rights.
	filters = {"parent": "Vehicle", "role": ("in", VEHICLE_READERS), "write": 0, "create": 0}
	frappe.db.delete("Custom DocPerm", filters)


def delete_onboarding_steps():
	# Steps carry no module, so uninstalling would leave them behind.
	onboardings = frappe.get_all("Module Onboarding", filters={"module": "Vormela Fleet"}, pluck="name")
	steps = frappe.get_all("Onboarding Step Map", filters={"parent": ("in", onboardings)}, pluck="step")
	frappe.db.delete("Onboarding Step", {"name": ("in", steps)})


def create_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role}).insert(ignore_permissions=True)


def create_role_profiles():
	for profile, roles in ROLE_PROFILES.items():
		if not frappe.db.exists("Role Profile", profile):
			frappe.get_doc(
				{"doctype": "Role Profile", "role_profile": profile, "roles": [{"role": r} for r in roles]}
			).insert(ignore_permissions=True)


def create_rental_units():
	# Rates are priced per Day, Week and Month; ERPNext's setup does not create all three.
	for unit in TIER_DAYS:
		if not frappe.db.exists("UOM", unit):
			frappe.get_doc({"doctype": "UOM", "uom_name": unit}).insert(ignore_permissions=True)


def set_up_standard_fields():
	create_custom_fields(CUSTOM_FIELDS)
	add_fuel_types()


def add_fuel_types():
	standard = frappe.db.get_value("DocField", {"parent": "Vehicle", "fieldname": "fuel_type"}, "options")
	options = dict.fromkeys([*standard.split("\n"), *EXTRA_FUEL_TYPES])
	setter = make_property_setter(
		"Vehicle", "fuel_type", "options", "\n".join(options), "Text", for_doctype=False
	)
	setter.db_set("module", "Vormela Fleet")


def grant_standard_permissions():
	for doctype, roles in STANDARD_PERMISSIONS.items():
		for role, rights in roles.items():
			if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
				add_permission(doctype, role)
			for right in rights:
				update_permission_property(doctype, role, 0, right, 1)


def save_default_settings():
	settings = frappe.get_single("Fleet Settings")
	for df in settings.meta.fields:
		if df.default and not settings.get(df.fieldname):
			settings.set(df.fieldname, df.default)
	settings.save(ignore_permissions=True)
