frappe.ui.form.on("Rental Contract", {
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
		frm.set_query("driver", "drivers", () => ({ filters: { status: "Active" } }));
		frm.set_query("damage", "charges", () => ({
			filters: { vehicle: frm.doc.vehicle, status: ["in", ["Open", "Repaired"]] },
		}));
	},

	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		add_movement_buttons(frm);
		add_billing_buttons(frm);
	},
});

function add_movement_buttons(frm) {
	const { status } = frm.doc;
	if (!["Confirmed", "Active"].includes(status)) return;

	const [label, inspection_type] =
		status === "Confirmed" ? [__("Hand Over"), "Handover"] : [__("Return Vehicle"), "Return"];
	frm.add_custom_button(label, () => {
		frappe.new_doc("Vehicle Inspection", { rental_contract: frm.doc.name, inspection_type });
	}).addClass("btn-primary");

	if (!frm.perm[0].submit) return;
	frm.add_custom_button(__("Extend"), () => {
		frappe.prompt(
			{
				fieldname: "end_datetime",
				fieldtype: "Datetime",
				label: __("New Due Back"),
				reqd: 1,
			},
			(values) => frm.call("extend_rental", values).then(() => frm.reload_doc())
		);
	});
}

function add_billing_buttons(frm) {
	const billing = frm.doc.__onload?.billing;
	if (billing) {
		const money = (value) => format_currency(value, frm.doc.currency);
		frm.set_intro(
			__("Invoiced {0} before tax, unpaid {1}, deposit held {2}.", [
				money(billing.invoiced),
				money(billing.outstanding),
				money(billing.deposit_held),
			])
		);
	}
	if (frappe.model.can_create("Sales Invoice")) {
		frm.add_custom_button(
			__("Invoice"),
			() => {
				frappe.model.open_mapped_doc({
					method: "vormela_fleet.billing.make_sales_invoice",
					frm,
				});
			},
			__("Billing")
		);
	}
	if (!billing || !frm.doc.deposit_amount || !frappe.model.can_create("Journal Entry")) return;
	const held = billing.deposit_held;
	if (held < frm.doc.deposit_amount) {
		add_deposit_button(frm, __("Receive Deposit"), "receive", frm.doc.deposit_amount - held);
	}
	if (held > 0) {
		add_deposit_button(frm, __("Refund Deposit"), "refund", held);
		if (billing.outstanding > 0) {
			const amount = Math.min(held, billing.outstanding);
			add_deposit_button(frm, __("Apply Deposit to Invoice"), "apply", amount);
		}
	}
}

function add_deposit_button(frm, label, action, amount) {
	const other =
		action === "apply"
			? {
					fieldname: "invoice",
					fieldtype: "Link",
					options: "Sales Invoice",
					label: __("Invoice"),
					get_query: () => ({
						filters: {
							vf_contract: frm.doc.name,
							docstatus: 1,
							outstanding_amount: [">", 0],
						},
					}),
			  }
			: {
					fieldname: "account",
					fieldtype: "Link",
					options: "Account",
					label: __("Bank or Cash Account"),
					get_query: () => ({
						filters: {
							company: frm.doc.company,
							account_type: ["in", ["Bank", "Cash"]],
							is_group: 0,
						},
					}),
			  };
	const fields = [
		{
			fieldname: "amount",
			fieldtype: "Currency",
			label: __("Amount"),
			default: amount,
			reqd: 1,
		},
		{ ...other, reqd: 1 },
	];
	frm.add_custom_button(
		label,
		() => {
			frappe.prompt(
				fields,
				(values) => {
					frappe.call({
						method: "vormela_fleet.deposits.make_deposit_entry",
						args: { contract: frm.doc.name, action, ...values },
						callback({ message }) {
							const [doc] = frappe.model.sync(message);
							frappe.set_route("Form", doc.doctype, doc.name);
						},
					});
				},
				label
			);
		},
		__("Billing")
	);
}
