frappe.ui.form.on("Company", {
	setup(frm) {
		frm.set_query("vf_deposit_account", () => ({
			filters: {
				company: frm.doc.name,
				root_type: "Liability",
				is_group: 0,
				account_type: ["not in", ["Receivable", "Payable"]],
			},
		}));
	},
});
