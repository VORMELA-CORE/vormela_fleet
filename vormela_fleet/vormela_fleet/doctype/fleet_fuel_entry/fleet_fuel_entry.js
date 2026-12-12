frappe.ui.form.on("Fleet Fuel Entry", {
	setup(frm) {
		// A driver cannot search Vehicle, only the ones they hold now.
		frm.set_query("vehicle", () =>
			frappe.model.can_read("Vehicle")
				? { filters: { vf_category: ["is", "set"] } }
				: { query: "vormela_fleet.permissions.held_vehicle_query" }
		);
	},
});
