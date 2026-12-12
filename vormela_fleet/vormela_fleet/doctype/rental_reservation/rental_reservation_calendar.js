frappe.views.calendar["Rental Reservation"] = {
	field_map: {
		start: "pickup_datetime",
		end: "return_datetime",
		id: "name",
		title: "customer_name",
		status: "status",
	},
	style_map: { Held: "warning", Confirmed: "info", Cancelled: "danger", "No Show": "danger" },
};
