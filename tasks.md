# Central Emergency Alert System - Tasks

## 0. Requirements Cleanup

- [ ] Confirm the truncated Probe Rules section in `prompt.txt`.
  - Current file ends at: `If heartbeat missing for 5 minutes: system`
  - Assumption for planning: mark the probe offline and generate a secondary `PROBE_OFFLINE` alert, matching the timeout table.
- [ ] Normalize requirement text encoding before copying into user-facing documentation.
  - Replace malformed dash and arrow sequences with `-` / `->`.
- [ ] Confirm whether the first implementation target is Django Admin only, a custom operator dashboard, or both.
- [ ] Confirm background job strategy for timeouts.
  - Candidate: Django management command scheduled by systemd/cron.
  - Alternative: Celery/Redis, though Redis is not listed in the stack.

## 1. Project Bootstrap

- [ ] Create a Python 3.12+ virtual environment.
- [ ] Install Django 5.x LTS-compatible dependencies.
- [ ] Create Django project.
- [ ] Configure SQLite3 database.
- [ ] Configure timezone handling.
- [ ] Add environment-based settings for secret key, debug mode, allowed hosts, and deployment paths.
- [ ] Add Gunicorn configuration.
- [ ] Add Caddy deployment configuration.
- [ ] Add basic health-check endpoint.
- [ ] Add README setup instructions.

## 2. App Structure

- [ ] Create an `accounts` app for users and role permissions.
- [ ] Create a `customers` app for beneficiaries, relatives, neighbors, schedules, and probes.
- [ ] Create an `operations` app for pools, alerts, alert history, routing, escalation, and monitoring workflow.
- [ ] Create a `billing` app for contracts, invoices, and payments.
- [ ] Create a `resources` app for nearby ambulances and hospitals.
- [ ] Create a `notifications` app or service layer for contractor, manager, and operator notifications.
- [ ] Register all apps in settings.

## 3. User Model and Roles

- [ ] Implement a custom `User` model extending Django's base user model.
- [ ] Add role choices:
  - `ADMIN`
  - `MANAGER`
  - `OPERATOR`
  - `CONTRACTOR`
  - `BENEFICIARY`
  - `STAFF`
- [ ] Add role helper properties/methods.
- [ ] Configure `AUTH_USER_MODEL`.
- [ ] Create migrations.
- [ ] Add admin screens for user creation and role assignment.
- [ ] Enforce that admins can create and manage all user accounts.
- [ ] Prevent admins from being assigned alerts.

## 4. Core Data Models

- [ ] Implement `OperatorPool`.
  - Manager user.
  - Operators membership.
  - Timezone.
  - Maximum concurrent alert capacity.
  - Active/inactive status.
- [ ] Implement `Customer` / Beneficiary profile.
  - Optional linked beneficiary user account.
  - Contractor user.
  - Contact information.
  - Address.
  - GPS latitude/longitude.
  - Emergency medical notes.
  - Language preference.
- [ ] Implement `Contract`.
  - Contractor.
  - Beneficiary.
  - Service level: `MONITORING_24H`, `BASIC`, `PREMIUM`, `CUSTOM`.
  - Start/end dates.
  - Monthly fee.
  - Payment status.
  - Active/suspended state.
  - Preferred pool.
  - Escalation plan JSON.
- [ ] Implement `CustomerRelative`.
  - Beneficiary.
  - Name and phone.
  - Relationship.
  - Priority order.
  - Property access flag.
- [ ] Implement `CustomerNeighbor`.
  - Beneficiary.
  - Name and phone.
  - Address/contact notes.
  - Priority order.
  - Has key flag.
- [ ] Implement `NearAmbulance`.
  - Name/contact.
  - GPS latitude/longitude.
  - Service radius.
  - 24-hour availability flag.
- [ ] Implement `NearHospital`.
  - Name/contact.
  - GPS latitude/longitude.
  - Emergency department flag.
  - Trauma unit flag.
  - Cardiac unit flag.
- [ ] Implement `MonitoringSchedule`.
  - Beneficiary.
  - Planned call time.
  - Days of week.
  - Next scheduled check.
- [ ] Implement `ProbeDevice`.
  - Device ID.
  - Device type: SOS button, audio monitor, fall sensor, vital sign monitor.
  - Firmware.
  - Battery level.
  - Signal strength.
  - Last heartbeat.
  - Online status.
  - Active status.
  - GPS latitude/longitude.
  - Assigned beneficiary.
  - API auth token.
- [ ] Implement `Alert`.
  - Probe and beneficiary.
  - Status.
  - Callback result.
  - Severity: `LOW`, `MEDIUM`, `HIGH`, `VITAL`.
  - Alert type, including `PROBE_OFFLINE`.
  - Location snapshot.
  - Assigned pool.
  - Assigned operator.
  - Escalation step counter.
  - Escalation plan snapshot JSON.
  - Callback/intervention/resolution notes.
  - Workflow timestamps.
- [ ] Implement `AlertHistory`.
  - Alert.
  - Actor user, nullable for system actions.
  - Previous status.
  - New status.
  - Changed fields.
  - Notes.
  - Created timestamp.
  - Immutable behavior.
- [ ] Implement `Invoice`.
  - Contract.
  - Billing period.
  - Amount.
  - Status: `DRAFT`, `SENT`, `PAID`, `OVERDUE`, `CANCELLED`.
  - Due date.
- [ ] Implement `Payment`.
  - Invoice.
  - Amount.
  - Method.
  - Reference.
  - Recorded by staff.
  - Recorded timestamp.

## 5. Model Validation and Constraints

- [ ] Ensure only users with role `MANAGER` can manage pools.
- [ ] Ensure only users with role `OPERATOR` can be pool operators.
- [ ] Ensure only contractor users can own contracts.
- [ ] Ensure only beneficiary users can be linked to beneficiary login profiles.
- [ ] Validate escalation plan JSON structure.
  - Required fields: `step`, `action`, `timeout_seconds`.
  - Optional field: `target`.
  - Valid actions: `CALL_CUSTOMER`, `CALL_RELATIVE`, `CALL_NEIGHBOR`, `DISPATCH_AMBULANCE`, `DISPATCH_HOSPITAL`, `NOTIFY_MANAGER`.
- [ ] Validate escalation plan step ordering.
- [ ] Validate monthly fee and payment amounts are non-negative.
- [ ] Validate probe device IDs are unique.
- [ ] Validate probe tokens are unique and stored securely enough for the chosen threat model.
- [ ] Add database indexes for alert status, assigned pool, assigned operator, contract status, probe device ID, and invoice status.

## 6. Role-Based Access Control

- [ ] Implement permission helpers/querysets per role.
- [ ] Admin permissions:
  - Full data access.
  - Manage global settings.
  - View all reports.
  - Audit all actions.
  - Cannot be assigned alerts.
- [ ] Manager permissions:
  - View and manage only their pools.
  - Monitor queue and workload for their pools.
  - Take over alerts in their pools.
  - Reassign alerts between operators in their pools.
  - Read customer contact/address data for their pools.
  - Cannot access other pools, contracts, invoices, or global settings.
- [ ] Operator permissions:
  - View and act on alerts assigned to them.
  - View and claim/act on unassigned alerts in their pool.
  - View customer contacts only for alerts they are handling.
  - Cannot view contracts, invoices, payments, other operators' closed alerts, or settings.
- [ ] Contractor permissions:
  - View their own contracts.
  - View associated beneficiaries.
  - View beneficiary probe status.
  - View beneficiary alert history read-only.
  - Request contract modifications through tickets.
  - Cannot view operators, pools, other contractors, or settings.
- [ ] Beneficiary permissions:
  - View own limited profile.
  - Edit only `phone_secondary` and `language_preference`.
  - View own alert history.
  - View own probe status.
  - Cannot view contracts, invoices, escalation plans, operator identities, or other beneficiaries.
- [ ] Staff permissions:
  - Manage all contracts.
  - Manage beneficiaries on behalf of contractors.
  - Generate invoices.
  - Record payments.
  - Activate/suspend contracts based on payment.
  - View all contractors, beneficiaries, invoices, and payments.
  - Cannot view active alerts, operator queues, pool management, or alert workflow.

## 7. Django Admin

- [ ] Register all models in Django Admin.
- [ ] Add list displays, filters, search fields, and date hierarchy where useful.
- [ ] Implement admin field-level read-only behavior by role.
- [ ] Implement admin queryset filtering by role.
- [ ] Add inline relatives and neighbors on beneficiary admin.
- [ ] Add inline probe devices on beneficiary admin.
- [ ] Add inline payments on invoice admin.
- [ ] Add inline alert history on alert admin as read-only.
- [ ] Add custom admin actions for staff contract workflows.
- [ ] Add custom admin actions for operator alert workflows.
- [ ] Add custom admin actions for manager intervention workflows.
- [ ] Disable deletion/editing of immutable alert history records.

## 8. Alert Intake API

- [ ] Create probe authentication middleware or endpoint-level token authentication.
- [ ] Implement heartbeat endpoint.
  - Accept device ID and token.
  - Update last heartbeat.
  - Update battery, signal strength, firmware, GPS, and online status if provided.
- [ ] Implement alert signal endpoint.
  - Accept device ID and token.
  - Validate active probe.
  - Validate assigned beneficiary.
  - Validate active, non-suspended contract.
  - Reject and log alerts when no valid contract exists.
  - Notify contractor when alerts are rejected due to invalid/suspended contract.
- [ ] Add request validation and useful API error responses.
- [ ] Add throttling/rate-limit strategy for probe endpoints.
- [ ] Add tests for authentication failures, inactive probes, missing contracts, suspended contracts, and accepted alerts.

## 9. Alert Routing

- [ ] Implement route selection by contract preferred pool.
- [ ] Implement fallback route selection by lowest load ratio:
  - `(active alerts + unassigned queue) / pool max_concurrent`.
- [ ] Ignore inactive pools.
- [ ] Implement operator assignment by lowest non-closed alert count in the selected pool.
- [ ] Leave alert unassigned when no operator is available.
- [ ] Record `ALERT_RECEIVED` history entry on creation.
- [ ] Snapshot contract escalation plan into alert at creation time.
- [ ] Snapshot alert location from probe/customer at creation time.
- [ ] Notify operators in selected pool.
- [ ] Add tests for preferred pool, load-based routing, assignment, unassigned queue, and rejected alerts.

## 10. Alert Workflow Transitions

- [ ] Define allowed alert statuses:
  - `ALERT_RECEIVED`
  - `CALLING_BACK`
  - `FALSE_ALERT`
  - `NO_ASSISTANCE`
  - `ASSISTANCE_NEEDED`
  - `NO_REPLY`
  - `ESCALATING`
  - `INTERVENTION_ACTIVE`
  - `FOLLOW_UP`
  - `RESOLVED`
  - `CLOSED`
  - `MANAGER_INTERVENTION`
- [ ] Treat `IDLE` as probe state, not a real alert status.
- [ ] Implement `start_callback`.
  - Allowed from `ALERT_RECEIVED`.
  - Set status to `CALLING_BACK`.
  - Record `callback_started_at`.
  - Record history.
- [ ] Implement `mark_false_alert`.
  - Allowed from `CALLING_BACK`.
  - Transition `CALLING_BACK -> FALSE_ALERT -> CLOSED`.
  - Close immediately.
  - Record history and notes.
- [ ] Implement `mark_no_assistance`.
  - Allowed from `CALLING_BACK`.
  - Transition `CALLING_BACK -> NO_ASSISTANCE -> CLOSED`.
  - Close immediately.
  - Record history and notes.
- [ ] Implement `mark_assistance_needed`.
  - Allowed from `CALLING_BACK`.
  - Require severity.
  - Transition to `ASSISTANCE_NEEDED`.
  - Auto-start escalation when severity is `VITAL`.
- [ ] Implement `mark_no_reply`.
  - Allowed from `CALLING_BACK`.
  - Transition to `NO_REPLY`.
  - Auto-start escalation.
- [ ] Implement `start_escalation`.
  - Allowed from `ASSISTANCE_NEEDED` for LOW/MEDIUM/HIGH.
  - Auto-called for VITAL and NO_REPLY.
  - Start at escalation step 1.
- [ ] Implement `mark_follow_up`.
  - Allowed from `INTERVENTION_ACTIVE`.
- [ ] Implement `resolve_alert`.
  - Allowed from `INTERVENTION_ACTIVE` or `FOLLOW_UP`.
  - Allowed for manager from `MANAGER_INTERVENTION`.
  - Require resolution notes.
  - Set `resolved_at`.
- [ ] Implement auto-close from `RESOLVED` after 5 minutes.
- [ ] Prevent non-admin edits to `CLOSED` alerts.
- [ ] Add transition tests for all workflow paths.

## 11. Escalation Engine

- [ ] Implement escalation engine service.
- [ ] Read `escalation_plan_snapshot` from the alert, not the current contract.
- [ ] Execute steps sequentially by `escalation_step`.
- [ ] Increment `escalation_step` after each step.
- [ ] Implement timeout handling per step.
- [ ] Implement failure handling:
  - Missing customer phone.
  - Missing relative.
  - Missing neighbor.
  - No ambulance in range.
  - No hospital in range.
- [ ] Implement `CALL_CUSTOMER` action logging.
- [ ] Implement `CALL_RELATIVE` action selection by highest priority.
- [ ] Implement `CALL_NEIGHBOR` action selection by highest priority.
- [ ] Implement `DISPATCH_AMBULANCE` nearest-resource lookup within 10km.
- [ ] Implement `DISPATCH_HOSPITAL` nearest-resource lookup within 10km.
- [ ] Implement `NOTIFY_MANAGER`.
  - Transition to `MANAGER_INTERVENTION`.
  - Stop engine.
- [ ] Transition to `INTERVENTION_ACTIVE` when all steps are exhausted.
- [ ] Prevent operators from modifying escalation steps while alert is `ESCALATING`.
- [ ] Allow managers to override steps during manager intervention.
- [ ] Add tests for each action, timeout, failure, manager notification, and exhausted plan.

## 12. Manager Intervention

- [ ] Implement manager `take_over_alert`.
  - Allowed for alerts in manager's pools.
  - Transition to `MANAGER_INTERVENTION`.
  - Disable standard operator workflow actions.
- [ ] Implement manager override controls.
  - Change severity.
  - Override escalation step.
  - Reassign to another operator in the same pool.
  - Manually dispatch resources.
  - Transition to `ESCALATING`, `INTERVENTION_ACTIVE`, `FOLLOW_UP`, or `RESOLVED`.
- [ ] Record every manager action in `AlertHistory`.
- [ ] Add permission tests for same-pool and other-pool managers.

## 13. Timeout Jobs

- [ ] Implement unassigned alert notification job.
  - Detect `ALERT_RECEIVED` unassigned for 30 seconds.
  - Intensify notification state.
  - Notify manager if queue grows.
- [ ] Implement callback timeout job.
  - Detect `CALLING_BACK` alerts older than 90 seconds.
  - Transition to `NO_REPLY`.
  - Trigger escalation.
- [ ] Implement escalation step timeout job.
  - Auto-advance incomplete steps after timeout.
- [ ] Implement resolved auto-close job.
  - Detect `RESOLVED` alerts older than 5 minutes.
  - Transition to `CLOSED`.
- [ ] Implement probe heartbeat timeout job.
  - Detect missing heartbeat for 5 minutes.
  - Set `is_online = False`.
  - Generate `PROBE_OFFLINE` secondary alert.
- [ ] Implement invoice overdue job.
  - Mark unpaid invoices `OVERDUE` after 30 days.
  - Warn about contract suspension.
- [ ] Implement contract suspension job.
  - After 7-day overdue grace period, set contract inactive and payment status suspended.
  - Disable probe alerts.
- [ ] Add idempotency protections so repeated job runs do not duplicate actions.
- [ ] Add tests for each timeout job.

## 14. Billing and Contracts

- [ ] Implement staff contract creation workflow.
- [ ] Implement staff contract modification workflow.
- [ ] Implement staff contract renewal workflow.
- [ ] Implement staff contract suspension workflow.
- [ ] Generate monthly invoices for active contracts.
- [ ] Implement invoice status workflow:
  - `DRAFT -> SENT`.
  - `SENT -> PAID`.
  - `SENT -> OVERDUE`.
  - `OVERDUE -> PAID` when payment is recorded.
  - Any allowed status -> `CANCELLED` by authorized staff.
- [ ] Implement payment recording by staff.
- [ ] Prevent contractors from modifying invoices and payments.
- [ ] Implement manual contract reactivation after overdue payment.
- [ ] Add tests for invoice generation, payment recording, overdue marking, suspension, and reactivation.

## 15. Contractor Modification Requests

- [ ] Define a contract modification request/ticket model.
- [ ] Allow contractors to create requests for their own contracts.
- [ ] Allow staff to review, approve, reject, and process requests.
- [ ] Notify staff on new request.
- [ ] Notify contractor on request outcome.
- [ ] Add permission and workflow tests.

## 16. Notifications

- [ ] Define notification channels supported for first release.
  - In-admin notification.
  - Email.
  - External SMS/phone integration, if required.
- [ ] Notify operators for new alerts in their pool.
- [ ] Repeat sound/visual notification for unassigned alerts after timeout.
- [ ] Notify managers when queues grow or escalation reaches manager step.
- [ ] Notify contractors when probe alerts are rejected due to contract issues.
- [ ] Notify staff for contract modification requests.
- [ ] Add notification audit/log model if notifications need tracking.

## 17. Reports

- [ ] Implement admin report for operator performance.
- [ ] Implement admin report for pool statistics.
- [ ] Implement admin report for contractor revenue.
- [ ] Implement admin report for alert response times.
- [ ] Add date filters and export options if required.
- [ ] Restrict reports to admins unless explicitly extended.

## 18. Security and Audit

- [ ] Ensure all state changes create `AlertHistory` entries where relevant.
- [ ] Make `AlertHistory` immutable through model/admin protections.
- [ ] Add audit fields to mutable business models where needed.
  - Created by.
  - Updated by.
  - Created at.
  - Updated at.
- [ ] Protect probe tokens from accidental admin list display.
- [ ] Add CSRF/session settings appropriate for Django Admin deployment.
- [ ] Add authentication and authorization tests for every role boundary.
- [ ] Add database backup guidance for SQLite deployment.

## 19. Testing

- [ ] Add model tests.
- [ ] Add service-layer tests for routing.
- [ ] Add service-layer tests for workflow transitions.
- [ ] Add service-layer tests for escalation.
- [ ] Add admin permission tests.
- [ ] Add API tests for probe endpoints.
- [ ] Add billing workflow tests.
- [ ] Add timeout job tests.
- [ ] Add regression tests for cross-tenant data isolation.
- [ ] Add fixtures/factories for users, pools, customers, contracts, probes, alerts, and invoices.

## 20. Deployment

- [ ] Add production settings documentation.
- [ ] Add Gunicorn service file or run command.
- [ ] Add Caddy reverse proxy config.
- [ ] Add static files collection instructions.
- [ ] Add migration instructions.
- [ ] Add scheduled job instructions.
- [ ] Add SQLite backup and restore instructions.
- [ ] Add basic operational runbook.

## 21. Acceptance Criteria

- [ ] Probe alerts can be received, authenticated, routed, assigned, and audited.
- [ ] Operators can process all standard callback outcomes.
- [ ] VITAL assistance and NO_REPLY both trigger escalation automatically.
- [ ] LOW/MEDIUM/HIGH assistance requires manual escalation by operator.
- [ ] Escalation uses the alert's frozen plan snapshot.
- [ ] Managers can take over and override alerts only within their pools.
- [ ] Staff can manage contracts, invoices, payments, and beneficiaries without seeing active alert queues.
- [ ] Contractors can see only their contracts, beneficiaries, probe status, and alert history.
- [ ] Beneficiaries can see only their own limited profile, probe status, and alert history.
- [ ] Admins can audit and report across the full system but cannot be assigned alerts.
- [ ] Overdue billing suspends contracts after the grace period and blocks probe alerts.
- [ ] Missing probe heartbeat marks the device offline and creates a secondary alert.
- [ ] All role-based data isolation rules are covered by tests.
