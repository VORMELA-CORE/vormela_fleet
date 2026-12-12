frappe.listview_settings["Rental Contract"] = {
	add_fields: ["status", "end_datetime"],
	has_indicator_for_draft: true,
	get_indicator(doc) {
		if (doc.status === "Active" && doc.end_datetime < frappe.datetime.now_datetime()) {
			return [__("Overdue"), "red", "status,=,Active"];
		}
		const colors = {
			Draft: "gray",
			Confirmed: "blue",
			Active: "orange",
			Returned: "green",
			Cancelled: "red",
		};
		return [__(doc.status), colors[doc.status], `status,=,${doc.status}`];
	},
};
