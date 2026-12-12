app_name = "vormela_fleet"
app_title = "Vormela Fleet"
app_publisher = "Vormela Core"
app_description = "Vehicle Rental & Fleet Management for ERPNext"
app_email = "support@vormelacore.com"
app_license = "mit"

required_apps = ["erpnext"]

app_home = "/desk/vormela-fleet"
app_logo_url = "/assets/vormela_fleet/images/vormela-fleet-icon.svg"
add_to_apps_screen = [
	{
		"name": app_name,
		"logo": app_logo_url,
		"title": app_title,
		"route": app_home,
		"has_permission": "vormela_fleet.permissions.has_app_permission",
	}
]

after_install = "vormela_fleet.install.after_install"
before_uninstall = "vormela_fleet.install.before_uninstall"

doctype_js = {"Company": "public/js/company.js"}
before_tests = "vormela_fleet.tests.utils.before_tests"
app_include_js = "/assets/vormela_fleet/js/support.js"
standard_help_items = [
	{
		"item_label": "Vormela Fleet Support",
		"item_type": "Action",
		"action": "vormela_fleet.support.open()",
		"is_standard": 1,
	}
]

jinja = {"methods": ["vormela_fleet.printing.company_identity", "vormela_fleet.printing.vehicle_label"]}

doc_events = {
	**{
		doctype: {"before_print": "vormela_fleet.printing.use_company_letter_head"}
		for doctype in ("Rental Reservation", "Rental Contract", "Vehicle Inspection", "Vehicle Maintenance")
	},
	"File": {"validate": "vormela_fleet.rules.require_private_attachment"},
	"Driver": {"validate": "vormela_fleet.overrides.driver.validate"},
	"Company": {"validate": "vormela_fleet.overrides.company.validate"},
	"Journal Entry": {
		"validate": [
			"vormela_fleet.overrides.accounting.validate_journal_entry",
			"vormela_fleet.deposits.validate_journal_entry",
		],
		"before_cancel": "vormela_fleet.deposits.before_cancel_journal_entry",
	},
	"Sales Invoice": {"validate": "vormela_fleet.billing.validate_sales_invoice"},
	"Purchase Invoice": {"validate": "vormela_fleet.overrides.accounting.validate_purchase_invoice"},
	"Vehicle": {
		"validate": "vormela_fleet.overrides.vehicle.validate",
		"on_update": "vormela_fleet.overrides.vehicle.on_update",
	},
}
# A Fleet Driver sees only their own and assigned records.
DRIVER_RECORDS = ("Fleet Allocation", "Fleet Assignment", "Fleet Document", "Fleet Fuel Entry")
permission_query_conditions = {
	"Driver": "vormela_fleet.permissions.driver_query",
	**dict.fromkeys(DRIVER_RECORDS, "vormela_fleet.permissions.own_records_query"),
}
has_permission = {
	"Driver": "vormela_fleet.permissions.has_driver_permission",
	**dict.fromkeys(DRIVER_RECORDS, "vormela_fleet.permissions.has_own_record_permission"),
}
scheduler_events = {
	"hourly": ["vormela_fleet.vormela_fleet.doctype.rental_reservation.rental_reservation.expire_holds"],
	"daily": ["vormela_fleet.reminders.send_reminders"],
}
calendars = ["Rental Reservation"]
override_doctype_dashboards = {"Vehicle": "vormela_fleet.overrides.vehicle.get_dashboard_data"}

export_python_type_annotations = True
require_type_annotated_api_methods = True
