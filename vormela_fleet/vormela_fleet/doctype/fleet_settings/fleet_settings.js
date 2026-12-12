frappe.ui.form.on("Fleet Settings", {
	refresh(frm) {
		if (!frappe.user.has_role("System Manager")) return;
		if (frm.doc.__onload?.demo_installed) {
			frm.add_custom_button(__("Remove Demo Data"), () => preview_removal(frm));
		} else {
			frm.add_custom_button(__("Install Demo Data"), () => install_demo(frm));
		}
	},
});

function install_demo(frm) {
	const explanation = __(
		"This adds a company called Bluewater Car Hire with vehicles, customers and rentals to look around in. Your own records are not changed, and you can remove it all from here."
	);
	frappe.confirm(explanation, () => {
		frappe.call({
			method: "vormela_fleet.demo.install",
			freeze: true,
			freeze_message: __("Adding demo data..."),
			callback({ message }) {
				frappe.msgprint(message);
				frm.reload_doc();
			},
		});
	});
}

function remove_demo(preview) {
	return frappe.call({
		method: "vormela_fleet.demo.remove",
		args: { preview },
		freeze: true,
	});
}

function describe(result) {
	const list = (title, lines) =>
		lines?.length
			? `<p>${title}</p><ul>${lines
					.map((line) => `<li>${frappe.utils.escape_html(line)}</li>`)
					.join("")}</ul>`
			: "";
	const removed = Object.entries(result.removed || {}).map(
		([doctype, count]) => `${__(doctype)}: ${count}`
	);
	const advice = result.blocked
		? `<p>${__("If these were only practice, delete them yourself and try again.")}</p>`
		: "";
	return (
		list(__("Nothing can be removed while the demo data is in use:"), result.blocked) +
		advice +
		list(__("Records removed:"), removed) +
		list(
			__("Records kept, because something else uses them or they were changed:"),
			result.kept
		)
	);
}

function preview_removal(frm) {
	remove_demo(1).then(({ message }) => {
		if (message.blocked) {
			frappe.msgprint({ title: __("Demo Data in Use"), message: describe(message) });
			return;
		}
		const question = __("Remove the demo data? This is what will happen.");
		frappe.confirm(`<p>${question}</p>${describe(message)}`, () => {
			remove_demo(0).then(({ message }) => {
				frappe.msgprint({ title: __("Demo Data Removed"), message: describe(message) });
				frm.reload_doc();
			});
		});
	});
}
