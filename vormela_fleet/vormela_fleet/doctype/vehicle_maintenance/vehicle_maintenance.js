frappe.ui.form.on("Vehicle Maintenance", {
	setup(frm) {
		frm.set_query("vehicle", () => ({
			filters: {
				vf_category: ["is", "set"],
				vf_status: ["in", ["In Service", "Out of Service"]],
			},
		}));
		frm.ignore_doctypes_on_cancel_all = ["Purchase Invoice"];
	},

	vehicle: set_services,

	refresh(frm) {
		set_services(frm);
		const { status, docstatus } = frm.doc;
		if (docstatus !== 1 || !frm.perm[0].submit) return;
		if (!["Scheduled", "In Progress"].includes(status)) return;

		const action =
			status === "Scheduled"
				? frm.add_custom_button(__("Start Work"), () => run(frm, "start_work"))
				: frm.add_custom_button(__("Complete"), () => complete(frm));
		action.addClass("btn-primary");

		frm.add_custom_button(__("Change End"), () => {
			frappe.prompt(
				{
					fieldname: "to_datetime",
					fieldtype: "Datetime",
					label: __("Until"),
					description: __("Leave empty for no known end."),
				},
				(values) => run(frm, "change_end", values)
			);
		});
	},
});

function run(frm, method, values) {
	return frm.call(method, values).then(() => frm.reload_doc());
}

function complete(frm) {
	frappe.prompt(
		[
			{ fieldname: "odometer", fieldtype: "Int", label: __("Odometer (Km)"), reqd: 1 },
			{ fieldname: "work_done", fieldtype: "Small Text", label: __("Work Done") },
		],
		(values) => run(frm, "complete", values),
		__("Complete")
	);
}

function set_services(frm) {
	if (!frm.doc.vehicle || frm.doc.docstatus) return;
	frappe.db.get_doc("Vehicle", frm.doc.vehicle).then((vehicle) => {
		const services = (vehicle.vf_service_plan || []).map((row) => row.service);
		frm.set_df_property("service", "options", services);
		frm.fields_dict.service.set_data(services);
	});
}
