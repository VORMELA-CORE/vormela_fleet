NOT_OWNED = 'eval:doc.vf_ownership && doc.vf_ownership != "Company Owned"'
OWNED = 'eval:doc.vf_ownership == "Company Owned"'
RENTAL_LINK = ("vf_contract", "Link", "Rental Contract", "Rental Contract")


def field(fieldname, fieldtype, label=None, options=None, **extra):
	return {"fieldname": fieldname, "fieldtype": fieldtype, "label": label, "options": options, **extra}


def after(previous, fields):
	for df in fields:
		df.update(insert_after=previous, module="Vormela Fleet")
		previous = df["fieldname"]
	return fields


CUSTOM_FIELDS = {
	"Driver": after(
		"employee",
		[
			field(
				"vf_driver_kind",
				"Select",
				"Driver Kind",
				"Staff\nThird Party\nCustomer",
				default="Staff",
				in_standard_filter=1,
			),
			field(
				"vf_customer",
				"Link",
				"Customer",
				"Customer",
				depends_on='eval:doc.vf_driver_kind == "Customer"',
				mandatory_depends_on='eval:doc.vf_driver_kind == "Customer"',
			),
		],
	),
	"Vehicle": after(
		"employee",
		[
			field("vf_fleet_section", "Section Break", "Fleet"),
			field(
				"vf_category",
				"Link",
				"Category",
				"Vehicle Category",
				in_list_view=1,
				in_standard_filter=1,
				description="Set a category to manage this vehicle in the fleet.",
			),
			field(
				"vf_status",
				"Select",
				"Fleet Status",
				"In Service\nOut of Service\nSold\nReturned to Owner",
				default="In Service",
				in_list_view=1,
				in_standard_filter=1,
				no_copy=1,
			),
			field("vf_home_location", "Link", "Home Location", "Location"),
			field("vf_transmission", "Select", "Transmission", "\nAutomatic\nManual"),
			field("vf_seats", "Int", "Seats", non_negative=1),
			field("vf_model_year", "Int", "Model Year", non_negative=1),
			field("vf_engine_no", "Data", "Engine Number", no_copy=1),
			field("vf_fleet_column", "Column Break"),
			field(
				"vf_ownership",
				"Select",
				"Ownership",
				"Company Owned\nLeased\nThird Party",
				default="Company Owned",
				in_standard_filter=1,
			),
			field(
				"vf_owner",
				"Link",
				"Lessor / Owner",
				"Supplier",
				depends_on=NOT_OWNED,
				mandatory_depends_on=NOT_OWNED,
			),
			field("vf_agreement_start", "Date", "Agreement Start", depends_on=NOT_OWNED),
			field("vf_agreement_end", "Date", "Agreement End", depends_on=NOT_OWNED),
			field("vf_asset", "Link", "Asset", "Asset", depends_on=OWNED, no_copy=1),
			field("vf_image", "Attach Image", "Photo", no_copy=1),
			field("vf_service_section", "Section Break", "Service Plan", depends_on="vf_category"),
			field("vf_service_plan", "Table", "Planned Services", "Vehicle Service Plan"),
		],
	),
	"Purchase Invoice": after(
		"project",
		[
			field("vf_vehicle", "Link", "Vehicle", "Vehicle"),
			field("vf_maintenance", "Link", "Vehicle Maintenance", "Vehicle Maintenance"),
		],
	),
	"Journal Entry Account": after("project", [field("vf_vehicle", "Link", "Vehicle", "Vehicle")]),
	"Journal Entry": after("company", [field(*RENTAL_LINK, set_only_once=1)]),
	"Sales Invoice": after("customer", [field(*RENTAL_LINK, set_only_once=1)]),
	"Sales Invoice Item": after(
		"description", [field("vf_charge", "Data", "Rental Charge", hidden=1, read_only=1)]
	),
	"Company": after(
		"default_receivable_account",
		[field("vf_deposit_account", "Link", "Security Deposit Account", "Account", no_copy=1)],
	),
}
