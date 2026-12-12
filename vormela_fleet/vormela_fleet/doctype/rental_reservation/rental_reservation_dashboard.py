from frappe import _


def get_data():
	return {
		"fieldname": "reservation",
		"transactions": [{"label": _("Rental"), "items": ["Rental Contract"]}],
	}
