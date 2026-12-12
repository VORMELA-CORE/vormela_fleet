frappe.listview_settings["Fleet Document"] = {
	add_fields: ["expires_on"],
	get_indicator(doc) {
		if (!doc.expires_on) return;
		const days = frappe.datetime.get_day_diff(doc.expires_on, frappe.datetime.get_today());
		if (days < 0) return [__("Expired"), "red", "expires_on,<,Today"];
		const color = days <= 30 ? "orange" : "green";
		const label = days <= 30 ? __("Expiring") : __("Valid");
		return [label, color, "expires_on,>=,Today"];
	},
};
