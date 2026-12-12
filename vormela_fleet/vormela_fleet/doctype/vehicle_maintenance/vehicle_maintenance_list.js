frappe.listview_settings["Vehicle Maintenance"] = {
	add_fields: ["status", "to_datetime"],
	get_indicator(doc) {
		const open = ["Scheduled", "In Progress"].includes(doc.status);
		if (open && doc.to_datetime && doc.to_datetime < frappe.datetime.now_datetime()) {
			return [__("Overdue"), "red", "status,in,Scheduled,In Progress"];
		}
		const colors = {
			Draft: "gray",
			Scheduled: "blue",
			"In Progress": "orange",
			Completed: "green",
			Cancelled: "red",
		};
		return [__(doc.status), colors[doc.status], `status,=,${doc.status}`];
	},
};
