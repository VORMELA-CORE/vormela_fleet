frappe.ui.form.on("Rental Reservation", {
	setup(frm) {
		frm.set_query("vehicle", () => ({
			filters: {
				vf_category: frm.doc.vehicle_category,
				company: frm.doc.company,
				vf_status: "In Service",
			},
		}));
		frm.set_query("driver", () => ({
			filters: { status: "Active", vf_driver_kind: ["!=", "Customer"] },
		}));
	},

	refresh(frm) {
		if (frm.is_new() || !frm.perm[0].write) return;
		const move = (status, values = {}) =>
			frm.set_value({ status, ...values }).then(() => frm.save());
		const { status } = frm.doc;

		if (status === "Enquiry") frm.add_custom_button(__("Hold"), () => move("Held"));
		if (["Enquiry", "Held"].includes(status)) {
			frm.add_custom_button(__("Confirm"), () => move("Confirmed")).addClass("btn-primary");
		}
		if (status === "Confirmed") {
			frm.add_custom_button(__("No Show"), () => move("No Show"));
			frm.add_custom_button(__("Create Contract"), () => make_contract(frm)).addClass(
				"btn-primary"
			);
		}
		if (["Enquiry", "Held", "Confirmed"].includes(status)) {
			frm.add_custom_button(__("Cancel Reservation"), () => {
				frappe.prompt(
					{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
					({ reason }) => move("Cancelled", { cancellation_reason: reason })
				);
			});
			frm.add_custom_button(__("Quotation"), () => {
				frm.call("make_quotation").then(({ message }) => {
					if (message) frappe.set_route("Form", "Quotation", message);
				});
			});
		}
	},
});

function make_contract(frm) {
	const doc = frm.doc;
	frappe.new_doc("Rental Contract", {
		reservation: doc.name,
		customer: doc.customer,
		company: doc.company,
		vehicle_category: doc.vehicle_category,
		vehicle: doc.vehicle,
		driver: doc.driver,
		price_list: doc.price_list,
		start_datetime: doc.pickup_datetime,
		end_datetime: doc.return_datetime,
		pickup_location: doc.pickup_location,
		return_location: doc.return_location,
	});
}
