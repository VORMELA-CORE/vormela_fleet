frappe.ui.form.on("Vehicle Inspection", {
	setup(frm) {
		frm.set_query("rental_contract", () => ({
			filters: {
				docstatus: 1,
				status: frm.doc.inspection_type === "Return" ? "Active" : "Confirmed",
			},
		}));
	},

	onload(frm) {
		if (!frm.is_new() || frappe.model.can_read("Rental Contract")) return;
		frm.set_df_property("inspection_type", "options", ["Periodic"]);
		frm.set_value("inspection_type", "Periodic");
	},

	refresh(frm) {
		if (frm.is_new() || !frappe.model.can_create("Vehicle Damage")) return;
		frm.add_custom_button(__("Record Damage"), () => {
			frappe.new_doc("Vehicle Damage", {
				vehicle: frm.doc.vehicle,
				rental_contract: frm.doc.rental_contract,
				inspection: frm.doc.name,
			});
		});
		frappe.db
			.count("Vehicle Damage", { filters: { vehicle: frm.doc.vehicle, status: "Open" } })
			.then((count) => {
				if (count) frm.set_intro(__("Open damage records on this vehicle: {0}", [count]));
			});
	},
});
