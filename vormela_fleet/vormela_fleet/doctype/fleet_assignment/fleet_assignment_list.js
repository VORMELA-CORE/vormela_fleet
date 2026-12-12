frappe.listview_settings["Fleet Assignment"] = {
	add_fields: ["status", "to_datetime"],
	has_indicator_for_draft: true,
	get_indicator(doc) {
		const overdue = doc.to_datetime && doc.to_datetime < frappe.datetime.now_datetime();
		if (doc.status === "Out" && overdue) {
			return [__("Overdue"), "red", "status,=,Out"];
		}
		const colors = {
			Draft: "gray",
			Reserved: "blue",
			Out: "orange",
			Returned: "green",
			Cancelled: "red",
		};
		return [__(doc.status), colors[doc.status], `status,=,${doc.status}`];
	},
};
