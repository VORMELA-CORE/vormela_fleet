frappe.query_reports["Fleet Document Expiry"] = {
	filters: [
		{
			fieldname: "within_days",
			label: __("Expiring Within (Days)"),
			fieldtype: "Int",
			default: 30,
		},
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{
			fieldname: "reference_type",
			label: __("For"),
			fieldtype: "Select",
			options: ["", "Vehicle", "Driver", "Customer"],
		},
	],
};
