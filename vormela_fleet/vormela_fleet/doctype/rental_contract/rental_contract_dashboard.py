from frappe import _


def get_data():
	return {
		"fieldname": "vf_contract",
		"non_standard_fieldnames": {
			"Vehicle Inspection": "rental_contract",
			"Vehicle Damage": "rental_contract",
		},
		"transactions": [
			{"label": _("Operations"), "items": ["Vehicle Inspection", "Vehicle Damage"]},
			{"label": _("Billing"), "items": ["Sales Invoice", "Journal Entry"]},
		],
	}
