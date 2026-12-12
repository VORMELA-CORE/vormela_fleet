/* global vormela_fleet */
frappe.provide("vormela_fleet.support");

const PROBLEM = 'eval:doc.kind == "Problem"';
const CHANGE = 'eval:doc.kind == "Customization Request"';

vormela_fleet.support.open = function () {
	frappe.call("vormela_fleet.support.get_options").then(({ message }) => show(message));
};

function show(options) {
	if (!options.configured) {
		frappe.msgprint({
			title: __("Support Is Not Set Up"),
			message: __(
				"No support address is set, so nothing can be sent. A System Manager can add one in Fleet Settings."
			),
		});
		return;
	}
	const listing = (versions) =>
		Object.entries(versions)
			.map(([app, version]) => `${app} ${version}`)
			.join(", ");
	const dialog = new frappe.ui.Dialog({
		title: __("Vormela Fleet Support"),
		size: "large",
		fields: [
			select("kind", __("About"), options.kinds, { reqd: 1, default: "Question" }),
			{ fieldname: "title", fieldtype: "Data", label: __("Title"), reqd: 1 },
			text("description", __("Description"), { reqd: 1 }),
			select("module", __("Area"), [
				"",
				"Vehicles",
				"Reservations",
				"Contracts",
				"Maintenance",
				"Billing",
				"Reports",
				"Other",
			]),
			select("severity", __("Severity"), ["Low", "Medium", "High"], { depends_on: PROBLEM }),
			text("steps", __("Steps to Reproduce"), { depends_on: PROBLEM }),
			text("expected", __("What You Expected"), { depends_on: PROBLEM }),
			text("actual", __("What Happened"), { depends_on: PROBLEM }),
			text("current_process", __("How You Work Now"), { depends_on: CHANGE }),
			text("desired_process", __("How You Want to Work"), { depends_on: CHANGE }),
			{ fieldname: "contact", fieldtype: "Data", label: __("How to Reach You") },
			{
				fieldname: "attachment",
				fieldtype: "Attach",
				label: __("Picture or PDF"),
				description: __("Check that it shows nothing you do not want to share."),
			},
			{
				fieldname: "include_diagnostics",
				fieldtype: "Check",
				label: __("Also send the list of installed apps"),
				description: frappe.utils.escape_html(listing(options.diagnostics)),
			},
			{
				fieldname: "note",
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__(
					"Sent with your text: {0}. No records, passwords or logs are sent.",
					[frappe.utils.escape_html(listing(options.versions))]
				)}</p>`,
			},
		],
		primary_action_label: __("Send"),
		primary_action(values) {
			const { kind, title, description, include_diagnostics, attachment, ...details } =
				values;
			frappe.call({
				method: "vormela_fleet.support.send",
				args: { kind, title, description, details, include_diagnostics, attachment },
				btn: dialog.get_primary_btn(),
				callback({ message }) {
					if (!message.sent) {
						frappe.msgprint(
							__(
								"The support address could not be reached. Your text is still here; try again later."
							)
						);
						return;
					}
					dialog.hide();
					frappe.show_alert({ message: __("Request sent"), indicator: "green" });
				},
			});
		},
	});
	dialog.show();
}

function select(fieldname, label, choices, extra) {
	return { fieldname, label, fieldtype: "Select", options: choices.join("\n"), ...extra };
}

function text(fieldname, label, extra) {
	return { fieldname, label, fieldtype: "Small Text", ...extra };
}
