frappe.query_reports["Vehicle Service Due"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "within_days", label: __("Within Days"), fieldtype: "Int", default: 30 },
		{ fieldname: "within_km", label: __("Within Km"), fieldtype: "Int", default: 500 },
	],
};
