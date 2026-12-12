"""Records the product video from a site with the example company, as prepared for the manual's pictures.

    SITE_URL=http://fleet-test.localhost:8000 PASSWORD=... uvx --with playwright python docs/releases/record_demo_video.py

Needs Xvfb and ffmpeg. The browser runs full screen on a virtual 1920x1080 display that ffmpeg records. The run
changes the site (a reservation, a handover, a return and an invoice), so use a disposable site and reinstall
the example data before recording again.

Narration: put one file per scene in VOICE_DIR, named after the scene (`01-home.mp3`, ...). Each scene lasts at
least as long as its narration, and the clips are mixed in at the scene's start. Without them the scenes are timed
from the text. `voice_over.py` makes the clips with ElevenLabs.
Settings: SITE_URL, PASSWORD, USER_EMAIL (default admin@example.com), CHROME, VOICE_DIR, OUT (default demo-video.mp4).
"""

import datetime
import json
import os
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

BASE = os.environ.get("SITE_URL", "http://localhost:8000")
USER = os.environ.get("USER_EMAIL", "admin@example.com")
PASSWORD = os.environ["PASSWORD"]
VOICE = pathlib.Path(os.environ.get("VOICE_DIR", "voice"))
OUT = pathlib.Path(os.environ.get("OUT", "demo-video.mp4")).resolve()
WIDTH, HEIGHT, SCALE, DISPLAY = 1920, 1080, 1.25, ":97"
GRAB = (
	f"ffmpeg -y -loglevel error -f x11grab -draw_mouse 0 -framerate 30 -video_size {WIDTH}x{HEIGHT} -i {DISPLAY}"
	" -c:v libx264 -preset veryfast -crf 10 -pix_fmt yuv444p"
)

SCENES = json.loads((pathlib.Path(__file__).parent / "demo_video_script.json").read_text())

# A plain arrow pointer: the recorded browser draws none of its own.
CURSOR = """
addEventListener("DOMContentLoaded", () => {
	const arrow = document.createElement("div");
	arrow.innerHTML = '<svg width="22" height="30" viewBox="0 0 22 30"><path d="M1 1v24l6-6 4 9 4-2-4-9h8z" '
		+ 'fill="#fff" stroke="#111" stroke-width="1.5" stroke-linejoin="round"/></svg>';
	Object.assign(arrow.style, {position: "fixed", left: "0", top: "0", zIndex: 2147483647,
		pointerEvents: "none", transform: `translate(${window.__x || -40}px, ${window.__y || -40}px)`});
	document.documentElement.appendChild(arrow);
	addEventListener("mousemove", (e) => {
		window.__x = e.clientX; window.__y = e.clientY;
		arrow.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`;
	}, true);
});
"""


class Director:
	def __init__(self, page):
		self.page = page
		self.x, self.y = 960 / SCALE, 540 / SCALE
		self.started = None
		self.marks = []

	def scene(self, name):
		"""Waits out the narration of the previous scene, then starts this one."""
		if self.marks:
			last, began = self.marks[-1]
			self.wait_until(began + length(last))
		self.marks.append((name, time.monotonic() - self.started))

	def wait_until(self, at):
		left = at - (time.monotonic() - self.started)
		if left > 0:
			self.page.wait_for_timeout(left * 1000)

	def pause(self, seconds=0.8):
		self.page.wait_for_timeout(seconds * 1000)

	def glide(self, x, y):
		steps = max(18, int(((x - self.x) ** 2 + (y - self.y) ** 2) ** 0.5 / 9))
		for i in range(1, steps + 1):
			t = i / steps
			ease = t * t * (3 - 2 * t)
			self.page.mouse.move(self.x + (x - self.x) * ease, self.y + (y - self.y) * ease)
			self.page.wait_for_timeout(12)
		self.x, self.y = x, y

	def point(self, target):
		target = self.locate(target)
		target.wait_for()
		box = target.bounding_box()
		if not 0 <= box["y"] <= HEIGHT / SCALE - box["height"]:
			target.evaluate("e => e.scrollIntoView({block: 'center', behavior: 'smooth'})")
			self.pause(0.9)
			box = target.bounding_box()
		self.glide(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.55)
		return target

	def click(self, target, settle=0.9):
		self.point(target)
		self.pause(0.25)
		self.page.mouse.click(self.x, self.y)
		self.pause(settle)

	def type(self, target, text, pick=None):
		self.click(target, 0.3)
		for char in text:
			self.page.keyboard.type(char)
			self.page.wait_for_timeout(random.randint(30, 75))
		if pick:
			options = self.page.locator(".awesomplete ul:not([hidden]) [role=option]:not(:has(.link-option))")
			option = options.filter(has_text=pick).first
			option.wait_for()
			# The list is redrawn while results arrive; point at it once it has settled.
			self.pause(0.9)
			self.click(option, 0.6)

	def field(self, name):
		return f".frappe-control[data-fieldname='{name}']:visible :is(input, select)"

	def locate(self, target):
		return self.page.locator(target).first if isinstance(target, str) else target

	def button(self, label):
		return self.page.locator(
			".page-actions button:visible, .page-actions a:visible", has_text=label
		).first

	def save(self):
		self.page.keyboard.press("Control+s")
		self.page.wait_for_function("() => !cur_frm.is_dirty() && !cur_frm.is_new()")
		self.pause(1.2)

	def submit(self):
		self.click(self.button("Submit"), 0.8)
		self.click(self.page.locator(".modal.show").get_by_role("button", name="Yes"), 0.2)
		self.page.wait_for_function("() => cur_frm.doc.docstatus === 1")
		self.pause(1.5)
		self.close_messages()

	def close_messages(self):
		dialog = self.page.locator(".modal.show .msgprint").first
		if dialog.count():
			self.pause(2.5)
			self.click(self.page.locator(".modal.show .btn-modal-close:visible").first, 0.6)

	def open(self, route, ready=".page-head"):
		self.page.goto(f"{BASE}/desk/{route}")
		self.page.wait_for_selector(ready)
		self.page.wait_for_load_state("networkidle")
		self.tidy()
		self.pause(0.8)

	def tidy(self):
		self.page.evaluate(
			"() => document.querySelectorAll('.desk-alert, .alert-container .alert').forEach(e => e.remove())"
		)

	def scroll(self, pixels, seconds=1.6):
		steps = int(seconds * 30)
		for _ in range(steps):
			self.page.mouse.wheel(0, pixels / steps)
			self.page.wait_for_timeout(33)
		self.pause(0.5)


def length(scene):
	clip = VOICE / f"{scene}.mp3"
	if clip.exists():
		probe = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)]
		return float(subprocess.check_output(probe)) + 0.9
	return len(next(s for s in SCENES if s["name"] == scene)["text"].split()) / 2.5 + 1.2


def stamp(when):
	return when.strftime("%d-%m-%Y %H:%M:%S")


def play(d):
	page = d.page
	# The site's clock, which can differ from this machine's.
	site_now = page.evaluate("() => String(frappe.datetime.now_datetime()).slice(0, 19)")
	now = datetime.datetime.fromisoformat(site_now)
	now = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)
	if not 7 <= now.hour < 21:
		# Recorded out of hours: book the next opening instead of a night pickup.
		now = (now + datetime.timedelta(days=now.hour >= 21)).replace(hour=9, minute=0)

	d.scene("01-home")
	d.pause(2)
	d.point(".number-widget-box")
	d.pause(1.5)
	d.scroll(380, 2.4)
	d.pause(2)
	d.scroll(-380, 1.6)

	d.scene("02-reservation")
	d.click(page.locator(".sidebar-item-label, .standard-sidebar-item", has_text="Reservations").first, 0.3)
	page.wait_for_selector(".frappe-list .list-row-container")
	d.tidy()
	d.pause(1.5)
	d.click(d.button("Add Rental Reservation"))
	page.wait_for_function("() => window.cur_frm && cur_frm.is_new()")
	d.pause(0.6)
	d.type(d.field("customer"), "Daniel Me", pick="Daniel Mensah")
	d.scene("02a-dates")
	d.type(d.field("pickup_datetime"), stamp(now))
	page.keyboard.press("Escape")
	d.type(d.field("return_datetime"), stamp(now + datetime.timedelta(days=3)))
	page.keyboard.press("Escape")
	d.type(d.field("pickup_location"), "Airport", pick="Bluewater Airport Desk")
	d.type(d.field("return_location"), "Airport", pick="Bluewater Airport Desk")
	d.scene("02c-category")
	d.type(d.field("vehicle_category"), "Econ", pick="Economy (ECMR)")
	d.type(d.field("price_list"), "Bluewater", pick="Bluewater Standard Tariff")
	d.save()
	d.scene("02b-confirm")
	d.click(d.button("Confirm"), 0.3)
	page.wait_for_function("() => cur_frm.doc.status === 'Confirmed' && !cur_frm.is_dirty()")
	d.pause(1.2)
	d.point(d.field("vehicle"))

	d.scene("03-contract")
	d.click(d.button("Create Contract"))
	page.wait_for_function("() => cur_frm.doctype === 'Rental Contract' && cur_frm.is_new()")
	d.pause(1)
	d.scene("03a-driver")
	renters = ".frappe-control[data-fieldname='drivers']"
	d.click(f"{renters} .grid-add-row")
	d.type(
		f"{renters} .grid-row[data-idx='1'] [data-fieldname='driver'] input", "Daniel", pick="Daniel Mensah"
	)
	d.save()
	d.scroll(700, 2.2)
	d.pause(1.5)
	d.scroll(-700, 1.4)
	d.scene("03b-submit")
	d.submit()
	walk_in = page.evaluate("() => cur_frm.doc.name")

	d.scene("04-handover")
	d.click(d.button("Hand Over"))
	page.wait_for_function("() => cur_frm.doctype === 'Vehicle Inspection'")
	d.pause(0.8)
	odometer = page.evaluate(
		"() => frappe.db.get_value('Vehicle', cur_frm.doc.vehicle, 'last_odometer').then(r => r.message.last_odometer)"
	)
	d.scene("04a-readings")
	d.type(d.field("odometer"), str(odometer + 12))
	d.point(d.field("fuel_level"))
	page.locator(d.field("fuel_level")).select_option("Full")
	d.pause(0.6)
	d.scroll(400, 1.6)
	d.save()
	d.scene("04b-submit")
	d.submit()
	d.open(f"rental-contract/{walk_in}")
	d.pause(2.5)

	d.scene("05-return")
	contract = page.evaluate(
		"""() => frappe.db.get_value('Rental Contract', {vehicle: 'LG73 NPK', status: 'Active'},
			['name', 'odometer_out']).then(r => r.message)"""
	)
	d.open(f"rental-contract/{contract['name']}")
	d.pause(1.5)
	d.click(d.button("Return Vehicle"))
	page.wait_for_function("() => cur_frm.doctype === 'Vehicle Inspection'")
	d.pause(0.8)
	d.scene("05a-readings")
	d.type(d.field("odometer"), str(contract["odometer_out"] + 386))
	d.point(d.field("fuel_level"))
	page.locator(d.field("fuel_level")).select_option("3/4")
	d.pause(0.6)
	d.save()
	d.scene("05b-submit")
	d.submit()
	d.open(f"rental-contract/{contract['name']}")
	d.pause(1.5)

	d.scene("06-invoice")
	d.click(d.button("Billing"), 0.6)
	d.click(page.locator(".es-menu__label", has_text="Invoice").first)
	page.wait_for_function("() => cur_frm.doctype === 'Sales Invoice'")
	d.tidy()
	d.pause(1.5)
	d.save()
	d.scene("06a-submit")
	d.submit()
	d.scroll(500, 2)
	d.pause(1)
	d.scroll(-500, 1.2)

	d.scene("07-availability")
	d.open("query-report/Vehicle%20Availability", ".dt-scrollable .dt-row")
	d.pause(1.5)
	d.point(".dt-scrollable .dt-row:nth-child(4)")
	d.pause(2)

	d.scene("08-maintenance")
	d.open("query-report/Vehicle%20Service%20Due?within_days=400&within_km=5000", ".dt-scrollable .dt-row")
	d.pause(2)
	d.scene("08a-job")
	d.open("vehicle-maintenance?status=In%20Progress", ".frappe-list .list-row-container")
	d.click(".frappe-list .list-row-container .list-subject a")
	d.pause(3)

	d.scene("09-reports")
	since = (datetime.date.today() - datetime.timedelta(days=150)).isoformat()
	d.open(f"query-report/Vehicle%20Utilization?from_date={since}", ".dt-scrollable .dt-row")
	d.pause(3)
	d.scene("09a-revenue")
	d.open(f"query-report/Rental%20Revenue?from_date={since}", ".dt-scrollable .dt-row")
	d.pause(3.5)
	d.scene("09b-profit")
	d.open(f"query-report/Vehicle%20Profitability?from_date={since}", ".dt-scrollable .dt-row")
	d.pause(3)

	d.scene("10-finance")
	d.open("fleet-finance", ".widget")
	d.pause(1.5)
	d.scroll(450, 2)
	d.pause(2)
	d.scene("10a-expiry")
	d.open("query-report/Fleet%20Document%20Expiry", ".dt-scrollable .dt-row")
	d.pause(2.5)

	d.scene("11-close")
	d.open("vormela-fleet", ".number-widget-box")
	d.glide(1500, 760)
	d.pause(1)
	d.scene("end")


def main():
	display = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", f"{WIDTH}x{HEIGHT}x24", "-nocursor"])
	time.sleep(1)
	raw = OUT.with_suffix(".raw.mkv")
	try:
		with sync_playwright() as p, tempfile.TemporaryDirectory() as profile:
			# An app window sized in scaled pixels fills the screen; its title bar sits above the top edge.
			context = p.chromium.launch_persistent_context(
				profile,
				executable_path=os.environ.get("CHROME"),
				headless=False,
				no_viewport=True,
				env={**{k: v for k, v in os.environ.items() if k != "WAYLAND_DISPLAY"}, "DISPLAY": DISPLAY},
				args=[
					"--ozone-platform=x11",
					"--app=about:blank",
					f"--window-size={round(WIDTH / SCALE)},{round(HEIGHT / SCALE) + 87}",
					"--window-position=0,-87",
					f"--force-device-scale-factor={SCALE}",
					"--hide-scrollbars",
					"--no-first-run",
					"--disable-features=Translate",
					"--no-sandbox",
				],
			)
			context.add_init_script(CURSOR)
			page = context.pages[0]
			page.request.post(f"{BASE}/api/method/login", form={"usr": USER, "pwd": PASSWORD})
			director = Director(page)
			director.open("vormela-fleet", ".number-widget-box")
			# Setup panels are for a new site; the desk's own view of a working business has none.
			while (dismiss := page.get_by_role("button", name="Dismiss")).count():
				dismiss.first.click()
				page.wait_for_timeout(800)
			page.evaluate("() => window.scrollTo(0, 0)")
			director.pause(1.5)
			grab = subprocess.Popen(
				[*GRAB.split(), str(raw)],
				stdin=subprocess.PIPE,
			)
			time.sleep(0.6)
			director.started = time.monotonic()
			try:
				play(director)
			except Exception:
				page.screenshot(path=OUT.with_suffix(".failed.png"))
				raise
			finally:
				director.pause(1.5)
				grab.communicate(b"q")
				context.close()
	finally:
		display.terminate()
	OUT.with_suffix(".scenes.json").write_text(json.dumps(director.marks, indent=1))
	finish(raw, director.marks)


def chunks(text, most=84):
	"""Sentences, with the long ones cut at a comma, so a caption stays within two lines."""
	parts = []
	for sentence in re.split(r"(?<=[.!?:])\s+", text):
		while len(sentence) > most and ", " in sentence[: most + 1]:
			cut = sentence[: most + 1].rindex(", ") + 1
			parts.append(sentence[:cut])
			sentence = sentence[cut:].strip()
		parts.append(sentence)
	return parts


def captions(marks):
	"""(start, end, text) for each caption: a clip's text, spread over the clip by length."""
	lines = []
	for name, at in marks:
		if not (VOICE / f"{name}.mp3").exists():
			continue
		start, span = at + 0.4, length(name) - 0.9
		parts = chunks(next(s["text"] for s in SCENES if s["name"] == name))
		total = sum(len(part) for part in parts)
		for part in parts:
			end = start + span * len(part) / total
			lines.append((start, end, part))
			start = end
	return lines


def clock(seconds, comma):
	whole, millis = divmod(round(seconds * 1000), 1000)
	return f"{whole // 3600:02d}:{whole // 60 % 60:02d}:{whole % 60:02d}{',' if comma else '.'}{millis:03d}"


# Black on a white bar with square corners, 36 px on the 1080 px frame.
ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans,36,&H00000000,&H00000000,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,3,14,0,2,260,260,44,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def write_captions(marks):
	lines = captions(marks)
	ass = OUT.with_suffix(".ass")
	ass.write_text(
		ASS_HEAD
		+ "".join(
			f"Dialogue: 0,{clock(a, False)},{clock(b, False)},Caption,,0,0,0,,{text}\n"
			for a, b, text in lines
		)
	)
	srt = "".join(
		f"{i}\n{clock(a, True)} --> {clock(b, True)}\n{text}\n\n" for i, (a, b, text) in enumerate(lines, 1)
	)
	OUT.with_suffix(".srt").write_text(srt)
	return ass


def finish(raw, marks):
	"""Mixes the narration in at each scene's start and encodes the delivery file."""
	clips = [(name, at) for name, at in marks if (VOICE / f"{name}.mp3").exists()]
	command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw)]
	for name, _at in clips:
		command += ["-i", str(VOICE / f"{name}.mp3")]
	video = [
		"-map",
		"0:v",
		"-c:v",
		"libx264",
		"-preset",
		"slow",
		"-crf",
		"16",
		"-pix_fmt",
		"yuv420p",
		"-movflags",
		"+faststart",
	]
	length = float(
		subprocess.check_output(
			["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)]
		)
	)
	fade_out = f"st={length - 0.9:.2f}:d=0.9"
	subtitles = f"ass={write_captions(marks)}," if clips else ""
	command += ["-vf", f"{subtitles}fade=t=in:st=0:d=0.6,fade=t=out:{fade_out}"]
	if clips:
		delays = "".join(
			f"[{i + 1}:a]adelay={int((at + 0.4) * 1000)}:all=1[a{i}];" for i, (_name, at) in enumerate(clips)
		)
		mix = "".join(f"[a{i}]" for i in range(len(clips)))
		graph = f"{delays}{mix}amix=inputs={len(clips)}:normalize=0,loudnorm=I=-16:TP=-1.5,afade=t=in:d=0.5,afade=t=out:{fade_out}[voice]"
		command += ["-filter_complex", graph, *video, "-map", "[voice]", "-c:a", "aac", "-b:a", "192k"]
	else:
		command += video
	subprocess.run([*command, str(OUT)], check=True)
	print("video", OUT)


if __name__ == "__main__":
	if "--finish" in sys.argv:
		# Mix again from the last recording, after changing the narration or the captions.
		finish(OUT.with_suffix(".raw.mkv"), json.loads(OUT.with_suffix(".scenes.json").read_text()))
	else:
		main()
