frappe.query_reports["Fleet Register"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{
			fieldname: "category",
			label: __("Category"),
			fieldtype: "Link",
			options: "Vehicle Category",
		},
		{
			fieldname: "ownership",
			label: __("Ownership"),
			fieldtype: "Select",
			options: ["", "Company Owned", "Leased", "Third Party"],
		},
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: ["", "In Service", "Out of Service", "Sold", "Returned to Owner"],
		},
	],
};
