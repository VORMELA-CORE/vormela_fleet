"""Sends what a user typed in the support dialog to the address set in Fleet Settings, and nothing else."""

from pathlib import Path

import frappe
import requests
from frappe import _
from frappe.rate_limiter import rate_limit

from vormela_fleet.permissions import has_app_permission

KINDS = (
	"Problem",
	"Customization Request",
	"Question",
	"Technical Support",
	"Documentation Feedback",
	"Feature Suggestion",
)
DETAILS = (
	"module",
	"severity",
	"steps",
	"expected",
	"actual",
	"current_process",
	"desired_process",
	"contact",
)
# Pictures and documents only, so that no backup, key or settings file can go out.
ATTACHMENT_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf")
ATTACHMENT_LIMIT = 5 * 1024 * 1024


@frappe.whitelist()
def get_options() -> dict:
	check_user()
	return {
		"configured": bool(frappe.db.get_single_value("Fleet Settings", "support_url")),
		"kinds": KINDS,
		"versions": versions(("frappe", "erpnext", "vormela_fleet")),
		"diagnostics": versions(frappe.get_installed_apps()),
	}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def send(
	kind: str,
	title: str,
	description: str,
	details: dict | str | None = None,
	include_diagnostics: int | str = 0,
	attachment: str | None = None,
) -> dict:
	check_user()
	url = frappe.db.get_single_value("Fleet Settings", "support_url")
	if not url:
		frappe.throw(_("Support is not set up on this site."))
	if kind not in KINDS:
		frappe.throw(_("Choose what the request is about."))

	details = frappe.parse_json(details) or {}
	payload = {key: details[key] for key in DETAILS if details.get(key)}
	payload.update(kind=kind, title=title, description=description)
	payload.update(versions(("frappe", "erpnext", "vormela_fleet")))
	if frappe.utils.cint(include_diagnostics):
		payload["diagnostics"] = frappe.as_json(versions(frappe.get_installed_apps()))
	return post(url, payload, read_attachment(attachment) if attachment else None)


def post(url: str, payload: dict, attachment: tuple | None) -> dict:
	settings = frappe.get_cached_doc("Fleet Settings")
	token = settings.get_password("support_token", raise_exception=False)
	try:
		response = requests.post(
			url,
			data=payload,
			files={"attachment": attachment} if attachment else None,
			headers={"Authorization": f"Bearer {token}"} if token else {},
			timeout=15,
			allow_redirects=False,
		)
		failure = None if 200 <= response.status_code < 300 else f"HTTP {response.status_code}"
	except requests.RequestException as error:
		failure = type(error).__name__
	if not failure:
		return {"sent": True}
	# Only the kind of failure: a traceback could carry the token or the user's text.
	frappe.log_error(title="Support request was not sent", message=failure)
	return {"sent": False}


def read_attachment(file_url: str) -> tuple:
	filters = {"file_url": file_url, "owner": frappe.session.user, "attached_to_doctype": ("is", "not set")}
	name = frappe.db.get_value("File", filters)
	if not name:
		frappe.throw(_("Attach the file in the support dialog."), frappe.PermissionError)
	file = frappe.get_doc("File", name)
	if Path(file.file_name).suffix.lower() not in ATTACHMENT_TYPES:
		frappe.throw(_("Only a picture or a PDF can be attached."))
	content = file.get_content(encodings=[])
	if len(content) > ATTACHMENT_LIMIT:
		frappe.throw(_("The attachment must be smaller than 5 MB."))
	return file.file_name, content


def versions(apps) -> dict:
	return {app: getattr(frappe.get_module(app), "__version__", "") for app in apps}


def check_user():
	if not has_app_permission():
		frappe.throw(_("Support requests are for fleet users."), frappe.PermissionError)
