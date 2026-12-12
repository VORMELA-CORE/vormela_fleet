frappe.query_reports["Rental Activity"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
		},
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			options: ["Out Now", "Due Back Soon", "Overdue", "Reservations"],
			default: "Out Now",
			reqd: 1,
		},
	],
};
