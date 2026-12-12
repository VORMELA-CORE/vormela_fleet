frappe.ui.form.on("Fleet Assignment", {
	setup(frm) {
		frm.set_query("vehicle", () => ({
			filters: {
				company: frm.doc.company,
				vf_category: ["is", "set"],
				vf_status: "In Service",
			},
		}));
		frm.set_query("employee", () => ({
			filters: { company: frm.doc.company, status: "Active" },
		}));
		frm.set_query("department", () => ({ filters: { company: frm.doc.company } }));
		frm.set_query("driver", () => ({
			filters: { status: "Active", vf_driver_kind: ["!=", "Customer"] },
		}));
	},

	refresh(frm) {
		const { status, docstatus } = frm.doc;
		if (docstatus !== 1 || !frm.perm[0].submit || !["Reserved", "Out"].includes(status))
			return;

		const [label, method] =
			status === "Reserved" ? [__("Check Out"), "check_out"] : [__("Check In"), "check_in"];
		frm.add_custom_button(label, () => {
			ask(
				frm,
				method,
				{ fieldname: "odometer", fieldtype: "Int", label: __("Odometer (Km)"), reqd: 1 },
				label
			);
		}).addClass("btn-primary");

		frm.add_custom_button(__("Change Return Date"), () => {
			ask(frm, "change_return", {
				fieldname: "to_datetime",
				fieldtype: "Datetime",
				label: __("Until"),
				description: __("Leave empty for no known end."),
			});
		});
	},
});

function ask(frm, method, field, title) {
	frappe.prompt(field, (values) => frm.call(method, values).then(() => frm.reload_doc()), title);
}
