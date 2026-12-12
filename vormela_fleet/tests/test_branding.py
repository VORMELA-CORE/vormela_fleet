import json
from pathlib import Path

from frappe.tests import UnitTestCase

from vormela_fleet import hooks

APP = Path(hooks.__file__).parent


class UnitTestBranding(UnitTestCase):
	def test_apps_screen_and_desktop_icon_use_the_same_logo_file(self):
		desktop_icon = json.loads((APP / "desktop_icon" / "vormela_fleet.json").read_text())
		self.assertEqual(desktop_icon["logo_url"], hooks.app_logo_url)
		logo = APP / "public" / hooks.app_logo_url.removeprefix("/assets/vormela_fleet/")
		self.assertTrue(logo.is_file(), logo)
