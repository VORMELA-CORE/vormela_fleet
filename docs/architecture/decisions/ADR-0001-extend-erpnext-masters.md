# ADR-0001: Extend ERPNext Vehicle and Driver

Status: accepted, built in Phase 1 (`overrides/vehicle.py`, `overrides/driver.py`)

**Decision.** Use ERPNext `Vehicle` and `Driver` with `vf_` custom fields. Do not require HRMS or ERPNext Asset.

**Why.** Master section 3.1. A parallel vehicle master would split fuel, delivery and asset history. Leased and
third-party vehicles must not be forced to be assets.

**Cost.** Vehicle is named by licence plate and has few fields; changes in ERPNext can affect us.
