"""Takes the manual's screenshots from a running site that has the example company installed.

    uvx --with playwright python docs/user/capture_screenshots.py

Settings come from the environment: SITE_URL (default http://localhost:8000), PASSWORD (the one all
users share), CHROME (path to a Chromium or headless shell; otherwise Playwright's own) and ONLY (picture
names, comma separated, to retake just those).
The site needs the example data (Fleet Settings > Install Demo Data) on a site without accounting entries.
Then run prepare_capture_site.py: it adds one user per role and dates the records as a business would have.
"""

import datetime
import json
import os
import pathlib
import urllib.parse

from playwright.sync_api import sync_playwright

BASE = os.environ.get("SITE_URL", "http://localhost:8000")
PASSWORD = os.environ["PASSWORD"]
CHROME = os.environ.get("CHROME")
ONLY = {name for name in os.environ.get("ONLY", "").split(",") if name}


def wanted(name):
	return not ONLY or name in ONLY


OUT = pathlib.Path(__file__).parent / "images"
COMPANY = "Bluewater Car Hire"


def quote(name):
	return urllib.parse.quote(name, safe="")


class Session:
	def __init__(self, browser, user):
		self.page = browser.new_page(viewport={"width": 1280, "height": 860})
		self.page.set_default_timeout(45000)
		self.page.request.post(
			f"{BASE}/api/method/login", form={"usr": f"{user}@example.com", "pwd": PASSWORD}
		)

	def find(self, doctype, filters, field="name"):
		url = f"{BASE}/api/resource/{quote(doctype)}?filters={quote(json.dumps(filters))}&fields={quote(json.dumps([field]))}&limit=1"
		rows = self.page.request.get(url).json()["data"]
		return rows[0][field] if rows else None

	def go(self, route, wait="form"):
		page = self.page
		page.goto(f"{BASE}/desk/{route}")
		if wait == "form":
			page.wait_for_function(
				"() => window.cur_frm && cur_frm.doc && !cur_frm.doc.__islocal || window.cur_frm && cur_frm.doc"
			)
		elif wait == "report":
			page.wait_for_selector(".page-form, .msgprint", timeout=60000)
			page.wait_for_timeout(2500)
		elif wait == "workspace":
			page.wait_for_selector(".codex-editor")
		elif wait == "list":
			page.wait_for_selector(".result .list-row-container, .no-result", timeout=60000)
		page.wait_for_load_state("networkidle")
		page.wait_for_timeout(1800)
		page.evaluate(
			"() => { document.querySelectorAll('.desk-alert, .alert-container .alert').forEach(e => e.remove()); }"
		)

	def shot(self, name, full=False):
		self.page.screenshot(path=OUT / f"{name}.png", full_page=full)
		print("captured", name)


def main():
	OUT.mkdir(exist_ok=True)
	failed = []
	with sync_playwright() as p:
		browser = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}), args=["--no-sandbox"])
		users = {
			name: Session(browser, name)
			for name in ("admin", "manager", "agent", "rental", "workshop", "accounts")
		}

		def take(name, user, route, wait="form", full=False, before=None):
			if not wanted(name):
				return
			try:
				session = users[user]
				session.go(route, wait)
				if before:
					before(session.page)
					session.page.wait_for_timeout(1200)
				session.shot(name, full)
			except Exception as error:
				failed.append((name, str(error).splitlines()[0]))

		rental = users["rental"]
		active = rental.find(
			"Rental Contract", {"company": COMPANY, "status": "Active", "vehicle": "LG73 NPK", "docstatus": 1}
		)
		overdue = rental.find(
			"Rental Contract", {"company": COMPANY, "status": "Active", "vehicle": "LK72 HDF", "docstatus": 1}
		)
		confirmed = rental.find(
			"Rental Contract", {"company": COMPANY, "status": "Confirmed", "docstatus": 1}
		)
		returned = rental.find("Rental Contract", {"company": COMPANY, "status": "Returned", "docstatus": 1})
		reservation = rental.find("Rental Reservation", {"company": COMPANY, "status": "Confirmed"})
		invoice = users["accounts"].find("Sales Invoice", {"company": COMPANY, "docstatus": 1})
		out_assignment = users["manager"].find("Fleet Assignment", {"company": COMPANY, "status": "Out"})
		job = users["workshop"].find("Vehicle Maintenance", {"company": COMPANY, "status": "In Progress"})
		return_inspection = rental.find(
			"Vehicle Inspection", {"rental_contract": returned, "inspection_type": "Return"}
		)
		customer_driver = rental.find("Driver", {"vf_customer": "Amelia Hart"})
		company = quote(COMPANY)
		# Reports take the company from the user; a company in the address is checked against rights
		# a Fleet Manager need not have. They open on the current month: show the example history.
		since = f"from_date={datetime.date.today() - datetime.timedelta(days=150)}"

		def cards(pg):
			pg.evaluate(
				"() => document.querySelector('.number-widget-box')?.scrollIntoView({block: 'start'})"
			)

		take("01-operations-dashboard", "rental", "vormela-fleet", "workspace", before=cards)
		take("02-setup-checklist", "manager", "vormela-fleet", "workspace")
		take("03-finance-dashboard", "accounts", "fleet-finance", "workspace", before=cards)
		take(
			"04-company-deposit-account",
			"admin",
			f"company/{company}",
			before=lambda pg: pg.evaluate("() => cur_frm.scroll_to_field('vf_deposit_account')"),
		)
		take("05-fleet-settings", "admin", "fleet-settings", full=True)
		take("06-vehicle-category", "manager", "vehicle-category/SUV%20%28IFAR%29")
		take("07-vehicle", "manager", "vehicle/LT23%20FGA")
		take("08-fleet-register", "manager", "query-report/Fleet%20Register", "report")
		take("09-vehicle-documents", "manager", f"fleet-document?company={company}", "list")
		take("10-customer", "rental", "customer/Northgate%20Consulting")
		take("11-driver", "rental", f"driver/{quote(customer_driver)}" if customer_driver else "driver")
		take("12-reservations", "rental", f"rental-reservation?company={company}", "list")
		take("13-reservation", "rental", f"rental-reservation/{reservation}")
		take("14-availability", "rental", "query-report/Vehicle%20Availability", "report")
		take("15-contract-confirmed", "rental", f"rental-contract/{confirmed}")
		take("16-contract-out", "rental", f"rental-contract/{active}")
		take("16b-contract-overdue", "rental", f"rental-contract/{overdue}")
		take("17-handover-inspection", "rental", f"vehicle-inspection/{return_inspection}")
		take("18-contract-returned", "rental", f"rental-contract/{returned}")
		take(
			"19-extend-dialog",
			"rental",
			f"rental-contract/{active}",
			before=lambda pg: pg.get_by_role("button", name="Extend").click(),
		)
		take(
			"20-billing-menu",
			"accounts",
			f"rental-contract/{returned}",
			before=lambda pg: pg.get_by_role("button", name="Billing").click(),
		)
		take("21-sales-invoice", "accounts", f"sales-invoice/{invoice}")
		take("22-maintenance", "workshop", f"vehicle-maintenance/{job}")
		take(
			"23-service-due",
			"workshop",
			"query-report/Vehicle%20Service%20Due?within_days=400&within_km=5000",
			"report",
		)
		take("24-fuel", "manager", "fleet-fuel-entry", "list")
		take("25-assignment", "manager", f"fleet-assignment/{out_assignment}")
		take("26-rental-activity", "rental", "query-report/Rental%20Activity", "report")
		take("27-utilization", "manager", f"query-report/Vehicle%20Utilization?{since}", "report")
		take("28-revenue", "accounts", f"query-report/Rental%20Revenue?{since}", "report")
		take("29-billing-report", "accounts", f"query-report/Rental%20Billing?{since}", "report")
		take(
			"30-profitability",
			"accounts",
			f"query-report/Vehicle%20Profitability?{since}",
			"report",
		)
		take(
			"31-document-expiry",
			"manager",
			"query-report/Fleet%20Document%20Expiry",
			"report",
		)
		take(
			"32-operating-costs",
			"accounts",
			f"query-report/Vehicle%20Operating%20Costs?{since}",
			"report",
		)
		take("33-agent-dashboard", "agent", "vormela-fleet", "workspace", before=cards)

		try:
			page = users["rental"].page
			page.goto(
				f"{BASE}/printview?doctype=Rental%20Contract&name={returned}&format=Rental%20Agreement&no_letterhead=0"
			)
			page.wait_for_load_state("networkidle")
			page.wait_for_timeout(1500)
			users["rental"].shot("34-rental-agreement-print", full=True)
		except Exception as error:
			failed.append(("34-rental-agreement-print", str(error).splitlines()[0]))

		if wanted("35-support-dialog"):
			try:
				page = users["agent"].page
				page.goto(f"{BASE}/desk/vormela-fleet")
				page.wait_for_selector(".codex-editor")
				page.wait_for_timeout(1500)
				page.evaluate("() => vormela_fleet.support.open()")
				page.wait_for_selector(".modal.show")
				page.wait_for_timeout(800)
				users["agent"].shot("35-support-dialog")
			except Exception as error:
				failed.append(("35-support-dialog", str(error).splitlines()[0]))

		if wanted("36-removal-preview"):
			try:
				page = users["admin"].page
				page.goto(f"{BASE}/desk/fleet-settings")
				page.wait_for_function("() => window.cur_frm && cur_frm.doc")
				page.wait_for_timeout(1500)
				page.get_by_role("button", name="Remove Demo Data").click()
				page.wait_for_selector(".modal.show", timeout=120000)
				page.wait_for_timeout(1200)
				users["admin"].shot("36-removal-preview")
				page.get_by_role("button", name="No").last.click()
			except Exception as error:
				failed.append(("36-removal-preview", str(error).splitlines()[0]))

		if wanted("37-apps-screen"):
			try:
				page = users["manager"].page
				page.goto(f"{BASE}/apps")
				page.wait_for_load_state("networkidle")
				page.wait_for_timeout(1500)
				users["manager"].shot("37-apps-screen")
			except Exception as error:
				failed.append(("37-apps-screen", str(error).splitlines()[0]))

		browser.close()
	print("failed:", failed)


main()
