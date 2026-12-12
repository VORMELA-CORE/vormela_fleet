frappe.listview_settings["Rental Reservation"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = {
			Enquiry: "gray",
			Held: "orange",
			Confirmed: "blue",
			Cancelled: "red",
			"No Show": "red",
			Expired: "gray",
			Converted: "green",
		};
		return [__(doc.status), colors[doc.status], `status,=,${doc.status}`];
	},
};
