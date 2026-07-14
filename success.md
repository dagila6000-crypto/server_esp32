# Successful Build Tasks

Test command:

```powershell
python manage.py test
```

Result:

```text
Found 11 test(s).
System check identified no issues (0 silenced).
Ran 11 tests in 0.088s
OK
```

Migration command:

```powershell
python manage.py migrate
```

Result: all migrations applied successfully.

## Completed and Verified

- [x] Created Django project.
- [x] Configured SQLite3 database.
- [x] Configured timezone setting through environment variable.
- [x] Added environment-based settings for secret key, debug mode, allowed hosts, and deployment paths.
- [x] Added basic health-check endpoint.
- [x] Created `accounts` app for users and role permissions.
- [x] Created `customers` app for beneficiaries, relatives, neighbors, schedules, and probes.
- [x] Created `operations` app for pools, alerts, alert history, routing, escalation, and monitoring workflow.
- [x] Created `billing` app for contracts, invoices, and payments.
- [x] Created `resources` app for nearby ambulances and hospitals.
- [x] Created `notifications` app for system/admin notifications.
- [x] Registered all apps in settings.
- [x] Implemented custom `User` model extending Django base user model.
- [x] Added role choices: `ADMIN`, `MANAGER`, `OPERATOR`, `CONTRACTOR`, `BENEFICIARY`, `STAFF`.
- [x] Added role helper properties.
- [x] Configured `AUTH_USER_MODEL`.
- [x] Created migrations.
- [x] Applied migrations successfully.
- [x] Added admin screen for user creation and role assignment.
- [x] Implemented `OperatorPool`.
- [x] Implemented `Customer`.
- [x] Implemented `Contract`.
- [x] Implemented `CustomerRelative`.
- [x] Implemented `CustomerNeighbor`.
- [x] Implemented `NearAmbulance`.
- [x] Implemented `NearHospital`.
- [x] Implemented `MonitoringSchedule`.
- [x] Implemented `ProbeDevice`.
- [x] Implemented `Alert`.
- [x] Implemented `AlertHistory`.
- [x] Implemented `Invoice`.
- [x] Implemented `Payment`.
- [x] Implemented `ContractModificationRequest`.
- [x] Added model validation for manager, operator, contractor, beneficiary, payment, and escalation plan constraints.
- [x] Added database indexes for alert status, assigned pool/operator, contract status, probe device ID, and invoice status.
- [x] Registered core models in Django Admin.
- [x] Added admin list displays, filters, search fields, and read-only audit history.
- [x] Added inline relatives, neighbors, probe devices, payments, and alert history.
- [x] Disabled add/change/delete for `AlertHistory` in admin and model behavior.
- [x] Created probe token authentication helper.
- [x] Implemented heartbeat endpoint.
- [x] Implemented alert signal endpoint.
- [x] Implemented alert route selection by preferred pool.
- [x] Implemented fallback route selection by lowest pool load ratio.
- [x] Implemented operator assignment by lowest active alert count.
- [x] Implemented unassigned alert behavior when no operator is available.
- [x] Recorded `ALERT_RECEIVED` history on alert creation.
- [x] Snapshotted escalation plan into alert at creation.
- [x] Snapshotted alert location from probe/customer at creation.
- [x] Created operator notifications for new alerts in a pool.
- [x] Defined allowed alert statuses.
- [x] Treated `IDLE` as probe state only, not alert state.
- [x] Implemented `start_callback`.
- [x] Implemented immediate close for `FALSE_ALERT`.
- [x] Implemented immediate close for `NO_ASSISTANCE`.
- [x] Implemented `mark_assistance_needed`.
- [x] Implemented VITAL auto-escalation.
- [x] Implemented `mark_no_reply`.
- [x] Implemented `start_escalation`.
- [x] Implemented `resolve_alert`.
- [x] Implemented auto-close from `RESOLVED` after 5 minutes.
- [x] Implemented basic escalation engine service.
- [x] Escalation reads the alert's frozen `escalation_plan_snapshot`.
- [x] Escalation executes steps sequentially by `escalation_step`.
- [x] Escalation increments `escalation_step`.
- [x] Escalation handles missing relative, neighbor, ambulance, and hospital resources.
- [x] Implemented `CALL_CUSTOMER`, `CALL_RELATIVE`, `CALL_NEIGHBOR`, `DISPATCH_AMBULANCE`, `DISPATCH_HOSPITAL`, and `NOTIFY_MANAGER` action handling.
- [x] Implemented transition to `MANAGER_INTERVENTION` on `NOTIFY_MANAGER`.
- [x] Implemented transition to `INTERVENTION_ACTIVE` when escalation plan is exhausted.
- [x] Implemented manager `take_over_alert`.
- [x] Recorded manager and workflow actions in `AlertHistory`.
- [x] Implemented resolved alert timeout job function.
- [x] Implemented probe heartbeat timeout job function.
- [x] Added model tests.
- [x] Added service-layer tests for routing.
- [x] Added service-layer tests for workflow transitions.
- [x] Added service-layer tests for escalation.
- [x] Added API tests for probe endpoints.
- [x] Added billing validation tests.

## Not Marked Successful

- [ ] Python 3.12+ virtual environment.
  - Current `python` is 3.9.10.
- [ ] Django 5.x LTS dependency installation.
  - Current installed Django is 4.2.30.
- [ ] Gunicorn configuration.
- [ ] Caddy deployment configuration.
- [ ] README setup instructions.
- [ ] Full role-based admin queryset isolation.
- [ ] Full billing invoice generation and suspension jobs.
- [ ] Full reporting screens.
- [ ] Full deployment runbook.
