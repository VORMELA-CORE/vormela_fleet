"""The only writer of Fleet Allocation. See docs/architecture/decisions/ADR-0002."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, now_datetime


@dataclass
class Booking:
	source_type: str
	source_name: str
	company: str
	category: str
	start: datetime
	end: datetime | None  # None: no known end
	vehicle: str | None = None
	driver: str | None = None
	hold_expires_at: datetime | None = None
	replaces: tuple[str, str] | None = None
	is_out: bool = False

	def reserve(self) -> str:
		"""Block a vehicle and driver, replacing what the sources held before. Returns the vehicle."""
		with retryable():
			lock("Vehicle Category", self.category)
			until = blocked_until(self.category, self.end)
			vehicle = self.claim_vehicle(until)
			if self.driver:
				self.claim_driver()
			for source in self.sources():
				release(*source)
			self.insert("Vehicle", vehicle, until)
			if self.driver:
				self.insert("Driver", self.driver, self.end)
		return vehicle

	def sources(self):
		own = (self.source_type, self.source_name)
		return [own, self.replaces] if self.replaces else [own]

	def claim_vehicle(self, until):
		for vehicle in [self.vehicle] if self.vehicle else self.vehicles_in_category():
			lock("Vehicle", vehicle)
			if not (clash := self.conflict("Vehicle", vehicle, until)):
				return vehicle
		if self.vehicle:
			_resource, source_type, source_name = clash[0]
			frappe.throw(
				_("Vehicle {0} is already booked for this period by {1} {2}.").format(
					vehicle, _(source_type), source_name
				)
			)
		frappe.throw(_("No {0} vehicle is free for this period.").format(self.category))

	def claim_driver(self):
		lock("Driver", self.driver)
		if self.conflict("Driver", self.driver, self.end):
			frappe.throw(_("Driver {0} is already booked for this period.").format(self.driver))

	def vehicles_in_category(self):
		return frappe.get_all(
			"Vehicle",
			filters={"vf_category": self.category, "company": self.company, "vf_status": "In Service"},
			pluck="name",
			order_by="name asc",
		)

	def conflict(self, resource_type, resource, until):
		start = self.start
		if self.is_out:
			# The past is history, but nobody else may have the resource now.
			start = max(start, now_datetime())
			until = until and max(until, now_datetime())
		allocation = frappe.qb.DocType("Fleet Allocation")
		query = overlapping(resource_type, [resource], start, until)
		for source_type, source_name in self.sources():
			query = query.where(
				(allocation.source_type != source_type) | (allocation.source_name != source_name)
			)
		# A plain read could miss a booking committed after this transaction began.
		return query.limit(1).for_update().run()

	def insert(self, resource_type, resource, until):
		frappe.get_doc(
			{
				"doctype": "Fleet Allocation",
				"resource_type": resource_type,
				"resource": resource,
				"from_datetime": self.start,
				"to_datetime": until,
				"hold_expires_at": self.hold_expires_at,
				"is_out": self.is_out,
				"source_type": self.source_type,
				"source_name": self.source_name,
				"company": self.company,
			}
		).insert(ignore_permissions=True, ignore_links=True)  # a new source is not saved yet


def release(source_type: str, source_name: str):
	frappe.db.delete("Fleet Allocation", {"source_type": source_type, "source_name": source_name})


def check_in(source_type: str, source_name: str, category: str, vehicle: str, returned_at: datetime):
	"""The vehicle is back: free it after the turnaround, and the chauffeur at once."""
	with locked(category, vehicle):
		ends = {"Vehicle": blocked_until(category, returned_at), "Driver": returned_at}
		for resource_type, until in ends.items():
			frappe.db.set_value(
				"Fleet Allocation",
				{"source_type": source_type, "source_name": source_name, "resource_type": resource_type},
				{"to_datetime": until, "is_out": 0},
			)


@contextmanager
def locked(category: str, vehicle: str):
	"""Hold the booking locks, in booking order, around any other change to a vehicle's allocations."""
	with retryable():
		lock("Vehicle Category", category)
		lock("Vehicle", vehicle)
		yield


def blocked_until(category: str, end: datetime | None) -> datetime | None:
	if not end:
		return None
	turnaround = frappe.db.get_value("Vehicle Category", category, "turnaround_minutes")
	return add_to_date(end, minutes=cint(turnaround))


def overlapping(resource_type: str, resources: list[str], start: datetime, end: datetime | None):
	allocation = frappe.qb.DocType("Fleet Allocation")
	now = now_datetime()
	overdue = (allocation.is_out == 1) & (allocation.to_datetime <= now)
	query = (
		frappe.qb.from_(allocation)
		.select(allocation.resource, allocation.source_type, allocation.source_name)
		.where(allocation.resource_type == resource_type)
		.where(allocation.resource.isin(resources))
		.where(allocation.to_datetime.isnull() | (allocation.to_datetime > start) | overdue)
		.where(allocation.hold_expires_at.isnull() | (allocation.hold_expires_at > now))
	)
	return query.where(allocation.from_datetime < end) if end else query


def lock(doctype, name):
	frappe.db.get_value(doctype, name, "name", for_update=True)


@contextmanager
def retryable():
	try:
		yield
	except (frappe.QueryDeadlockError, frappe.QueryTimeoutError):
		frappe.throw(_("Someone else is saving this at the same moment. Please try again."))
