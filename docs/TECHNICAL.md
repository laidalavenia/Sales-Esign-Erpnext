# Sales E-Sign — Technical Reference

Author: Laida L

This document explains how the app is built: integration points with ERPNext, the main code paths, data rules and design decisions. For installation and day-to-day use, see the [README](../README.md).

---

## Contents

1. [Integration with ERPNext](#1-integration-with-erpnext)
2. [Code Map](#2-code-map)
3. [Main Flows](#3-main-flows)
4. [State Machines](#4-state-machines)
5. [Sales Order Approval Workflow](#5-sales-order-approval-workflow)
6. [Print Format and Signed PDF](#6-print-format-and-signed-pdf)
7. [Emails and Notifications](#7-emails-and-notifications)
8. [Payment Gateway Adapter](#8-payment-gateway-adapter)
9. [Data Consistency Rules](#9-data-consistency-rules)
10. [Permissions](#10-permissions)
11. [Keeping Code and Database in Sync](#11-keeping-code-and-database-in-sync)
12. [Design Decisions](#12-design-decisions)

---

## 1. Integration with ERPNext

| ERPNext object | How the app integrates |
|---|---|
| **Sales Order** | Custom fields (fixtures), `doc_events` hooks, client script (`doctype_js`), approval workflow |
| **Payment Entry** | Created with `erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry("Sales Order", …)`, then submitted. `on_cancel` hook reverts the payment link |
| **Mode of Payment** | `Online Payment` record created by `after_install`; its default account is the bank ledger used on the Payment Entry |
| **Customer / Contact** | Customer email = Sales Order `contact_email`, falling back to `Customer.email_id` |
| **File** | Signed PDF stored as a private file, attached to the Sales Agreement and the Sales Order |
| **Email Queue / Notification** | Customer link emails via `frappe.sendmail`; Sales Rep alerts and the receipt via standard Notifications |

### Sales Order hooks (`hooks.py → doc_events`)

| Event | Handler | Behaviour |
|---|---|---|
| `validate` | `overrides.sales_order.validate` | On *Submit for Approval*: customer email and total > 0 are required |
| `before_submit` | `overrides.sales_order.before_submit` | Same checks before submit (Approve) |
| `on_submit` | `overrides.sales_order.on_submit` | Create Sales Agreement, email signing link |
| `before_update_after_submit` | `overrides.sales_order.before_update_after_submit` | Block content changes once Paid |
| `on_update_after_submit` | `overrides.sales_order.on_update_after_submit` | If the document hash changed: cancel open agreement / link, send a new agreement |
| `before_cancel` | `overrides.sales_order.before_cancel` | Block cancel once Paid |
| `on_cancel` | `overrides.sales_order.on_cancel` | Cancel open agreements and payment links |

Payment Entry: `on_cancel → overrides.payment_entry.on_cancel`.

ERPNext **Update Items** saves the submitted order, so `on_update_after_submit` also runs for item changes.

---

## 2. Code Map

| Layer | File | Responsibility |
|---|---|---|
| Hooks / install | `hooks.py`, `install.py` | Wiring; workflow masters, Mode of Payment, default settings |
| Controllers | `sales_esign/doctype/*/…py` | Status transitions (`mark_*`), validation, system-only saves |
| Services | `services/agreement.py` | Create, view, sign, reject, expire, cancel, supersede, resend agreements |
| | `services/payment.py` | Create payment link, initiate, webhook processing, Payment Entry, expire, cancel, resend |
| | `services/notification.py` | Customer emails (signing / payment) and public URLs |
| | `services/__init__.py` | `set_order_status()`: updates Sales Order status fields without re-running hooks |
| Overrides | `overrides/sales_order.py`, `overrides/payment_entry.py` | ERPNext document events |
| API | `api/public.py`, `api/gateway.py`, `api/internal.py` | Whitelisted endpoints |
| Gateways | `gateways/base.py`, `gateways/simulated.py` | Adapter interface and simulated gateway |
| Web pages | `www/sign.*`, `www/pay/index.*`, `www/pay/gateway.*` | Server-rendered customer pages (`get_context`) |
| Utilities | `utils/tokens.py`, `utils/hashing.py`, `utils/activity.py`, `utils/agreement_document.py` | Tokens, document hash, audit log, agreement HTML / PDF |
| Jobs | `tasks.py` | Expiry and timeout jobs |
| Client | `public/js/sales_order.js` | E-Sign buttons and status headline |

---

## 3. Main Flows

### Approve → agreement

1. `on_submit` → `services.agreement.create_agreement(sales_order)`.
2. Rejects a second active agreement (Pending / Viewed / Signed).
3. Generates a token (`secrets.token_urlsafe(32)`), stores `sha256(token)` in `token_hash`.
4. Computes `document_hash` and copies terms (Sales Order terms or default terms).
5. Sets Sales Order `agreement_status = Pending`, logs *Agreement Created*, emails the link, logs *Signing Link Sent*.

### Opening the signing page

`www/sign.py → get_context` → `services.agreement.load_for_page(token)`:

- unknown token → message shown, nothing changed;
- Pending / Viewed past expiry → marked Expired;
- Pending → marked **Viewed** (`viewed_at`), Sales Order updated, *Agreement Viewed* logged;
- renders the agreement with the print template.

GET requests are not auto-committed by Frappe, so `get_context` commits explicitly.

### Signing

`api.public.sign_agreement` → `services.agreement.sign`:

1. Row lock on the agreement (`for_update`), `assert_signable()` (status, expiry, Sales Order still active).
2. Validates name (3–140 chars), signature (PNG data URL, ≤ 500 KB), terms accepted.
3. Re-computes the document hash; a mismatch blocks signing.
4. `mark_signed()` stores name, image, time, IP, user agent.
5. `attach_signed_pdf()` freezes the PDF.
6. `services.payment.create_payment_link()` and the payment email (PDF attached).

### Payment

1. `api.public.initiate_payment` → `services.payment.initiate`: checks the link (Unpaid, not expired, attempts left), Sales Order active, agreement Signed and document hash unchanged. Reuses an existing Pending attempt, otherwise creates a gateway charge and a **Payment Attempt**.
2. Gateway → `api.gateway.webhook` → `services.payment.handle_webhook`: verifies HMAC, then `process_webhook`:
   - unknown reference → 404;
   - attempt not Pending → `already_processed` (idempotent);
   - failure → attempt Failed, failure counter, link cancelled at the limit;
   - success → amount / currency check, **Payment Entry** created and submitted as Administrator, attempt Success, link Paid, Sales Order Paid.

The whole webhook runs in one transaction; any exception rolls back and returns an error so the gateway retries.

---

## 4. State Machines

Transitions are enforced in the controllers (`TRANSITIONS`). Status changes are only accepted from the controllers' `mark_*` / `reissue` methods (`flags.system_update`); edits through the form or REST are rejected, even for users with Write permission.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Viewed
    Pending --> Signed
    Pending --> Rejected
    Viewed --> Signed
    Viewed --> Rejected
    Pending --> Expired
    Viewed --> Expired
    Expired --> Pending: resend
    Viewed --> Pending: resend
    Pending --> Cancelled
    Viewed --> Cancelled
    Signed --> Cancelled: order changed / cancelled
    Expired --> Cancelled
```

```mermaid
stateDiagram-v2
    [*] --> Unpaid
    Unpaid --> Paid: webhook success
    Unpaid --> Expired
    Unpaid --> Cancelled: order changed / max attempts
    Paid --> Cancelled: Payment Entry cancelled
```

Payment Attempt: `Pending → Success | Failed` (timeout after 30 minutes → Failed).

---

## 5. Sales Order Approval Workflow

| State | Doc status | Editable by |
|---|---|---|
| Draft | 0 | Sales User |
| Pending Approval | 0 | Sales Manager |
| Rejected | 0 | Sales User |
| Approved | 1 (submitted) | Sales Manager |
| Cancelled | 2 | Sales Manager |

| From | Action | To | Allowed | Self approval |
|---|---|---|---|---|
| Draft | Submit for Approval | Pending Approval | Sales User | yes |
| Pending Approval | Approve | Approved | Sales Manager | no |
| Pending Approval | Reject | Rejected | Sales Manager | no |
| Rejected | Revise | Draft | Sales User | yes |
| Approved | Cancel | Cancelled | Sales Manager | yes |

- *Don't Override Status* is on, so ERPNext's own Sales Order status is kept.
- Email alerts are off; the app sends its own emails.
- ERPNext only allows **Update Items** on an Approved order for roles allowed into that state (Sales Manager).
- The workflow is a fixture (`fixtures/workflow.json`). Fixtures are imported alphabetically, so the **Workflow State** and **Workflow Action Master** records it needs are created in `after_install`, which runs before fixtures are imported.

A workflow is **not** used for Sales Agreement / Payment Link (see [Design Decisions](#12-design-decisions)).

---

## 6. Print Format and Signed PDF

- Print Format **Print Format Sales Agreement** (Standard, Jinja, module Sales Esign), default for Sales Agreement through a Property Setter (fixture).
- The template is the file `sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html`; Frappe loads it automatically for standard print formats, so the HTML field stays empty.
- The same file is rendered directly for `/sign` and for the PDF (`utils/agreement_document.py`), because `frappe.get_print()` requires Print permission and customers are Guests.
- On signing, the agreement is frozen as `AGR-…-signed.pdf` (private file) and attached to the Sales Agreement (`signed_pdf`) and the Sales Order. The live template reads items from the Sales Order, so the frozen PDF is the permanent record of what was signed.
- CSS classes in the template are prefixed with `agr-` to avoid clashes with Frappe's print stylesheet in PDFs.

---

## 7. Emails and Notifications

| Message | Sent by | Trigger | Recipient |
|---|---|---|---|
| Order Agreement {SO} Awaits Your Signature | `services/notification.py` | Agreement created / resent | Customer |
| Payment for Order {SO} | `services/notification.py` | Agreement signed / link resent (signed PDF attached) | Customer |
| E-Sign Agreement Rejected | Notification | Agreement → Rejected | Sales Rep (email + bell) |
| E-Sign Agreement Expired | Notification | Agreement → Expired | Sales Rep |
| E-Sign Order Paid | Notification | Payment Link → Paid | Sales Rep |
| E-Sign Payment Link Expired | Notification | Payment Link → Expired / Cancelled | Sales Rep |
| E-Sign Payment Receipt | Notification | Payment Link → Paid | Customer |

Customer link emails are sent from code because the raw token is never stored, so a Notification template could not build the link. Notifications use *Value Change* on `status`, which only fires on `doc.save()`; agreement and payment link status changes therefore always go through `save()`.

---

## 8. Payment Gateway Adapter

```python
class PaymentGateway:
    def create_charge(self, payment_link, return_url) -> dict: ...   # {"reference", "redirect_url"}
    def get_redirect_url(self, reference, return_url) -> str: ...
    def sign_payload(self, raw_body: bytes) -> str: ...
    def verify_webhook(self, raw_body: bytes, signature: str) -> bool: ...
```

`SimulatedGateway` creates `SIM-YYYYMMDD-XXXXXXXX` references, shows `/pay/gateway`, and `simulate_result` builds and signs the same webhook payload a real gateway would send. A real gateway is added by subclassing `PaymentGateway` and registering it in `gateways.GATEWAYS`.

---

## 9. Data Consistency Rules

| Rule | Where |
|---|---|
| Only one active agreement per Sales Order | `create_agreement` |
| Only one Unpaid payment link per Sales Order | `create_payment_link` |
| Payment amount = rounded / grand total − advance paid, must be > 0 | `get_outstanding_amount` |
| Document hash must match before signing and before payment | `assert_order_unchanged` |
| Webhook amount and currency must match the link | `process_webhook` |
| One Pending attempt per link | `initiate` |
| Sales Order status fields are updated with `db.set_value` (no hook recursion) | `set_order_status` |
| Scheduler processes and commits each document separately | `tasks.run_safely` |

**Document hash**: SHA-256 of canonical JSON (sorted keys) containing the Sales Order name, customer, currency, items (code, qty, rate, amount), taxes, discount, grand total and terms.

---

## 10. Permissions

| DocType | System Manager | Sales Manager | Sales User | Accounts User |
|---|---|---|---|---|
| Sales E-Sign Settings | full | read, write | – | – |
| Sales Agreement | full | read, write, report, export, print, email | read, report, print, email | read, report, print |
| Payment Link | full | read, write, report, export, print | read, report, print | read, report, export, print |
| Payment Attempt | full | read, report | – | read, report, export |
| Order Activity Log | full | read, report | read, report | read, report |

- Permissions live in the DocType JSON files. Change them in the DocType form (Permission Rules), **not** in Role Permission Manager, which writes Custom DocPerm records to the database.
- *User Cannot Create* is set on all four transactional DocTypes.
- Guest has no DocType permissions.

---

## 11. Keeping Code and Database in Sync

| Change | Stored in | To apply |
|---|---|---|
| App DocTypes, print format, notifications, workspace, number cards | App files | `bench --site <site> migrate` |
| Sales Order custom fields, property setter, workflow | Database → `fixtures/` | Change via Customize Form, set *Module* = Sales Esign, then `bench --site <site> export-fixtures --app sales_esign` |
| Python code | App files | Picked up on reload (`bench start` in development) |
| `hooks.py`, `public/js` | App files | `bench --site <site> clear-cache` (scheduler changes need `migrate`) |
| `www/` pages and templates | App files | No action (`no_cache`) |

ERPNext DocTypes must be changed through **Customize Form** or **Custom Field**, never through the DocType form: with developer mode on, that writes into the ERPNext repository.

---

## 12. Design Decisions

| Decision | Reason |
|---|---|
| Customer pages rendered server-side | Agreement data is not exposed as a public JSON API; fewer endpoints; *Viewed* is recorded reliably on page load |
| Custom API only for customer actions, webhook and resend | Everything else uses the standard REST API and Desk |
| Tokens stored as SHA-256 hashes | A database leak does not reveal usable links |
| No Workflow on Sales Agreement / Payment Link | Transitions are triggered by Guests, webhooks and the scheduler. Frappe Workflow checks the session user's roles, and the Guest role is implicit for every user, so Guest transitions would appear as Desk actions. Status is guarded in code instead |
| Workflow on Sales Order | Approval is a human, role-based decision, which is what Frappe Workflow is designed for |
| Status updates on Sales Order via `db.set_value` | Avoids re-triggering Sales Order hooks |
| Status updates on agreement / link via `save()` | Required for Value Change notifications |
| Payment Entry created as Administrator | Webhooks arrive as Guest |
| Simulated gateway behind an adapter | Real gateways can be added without changing the flow |
| Signed PDF frozen at signing | The live template reads current Sales Order items; the PDF keeps what was actually signed |
| Copy link creates a new token | The raw token is not stored, so an existing link cannot be shown again; copying therefore replaces it |
