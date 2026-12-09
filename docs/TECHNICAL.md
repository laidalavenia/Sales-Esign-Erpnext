# Sales E-Sign — Design and Technical Documentation

Author: Laida L

This document explains the business understanding, workflow, database structure, validations and technical decisions behind the app. For installation, configuration and day-to-day use, see the [README](../README.md).

---

## Contents

1. [Business Requirements](#1-business-requirements)
2. [Business Workflow](#2-business-workflow)
3. [Database Structure](#3-database-structure)
4. [Integration with ERPNext](#4-integration-with-erpnext)
5. [Code Map](#5-code-map)
6. [Main Flows](#6-main-flows)
7. [State Machines](#7-state-machines)
8. [Sales Order Approval Workflow](#8-sales-order-approval-workflow)
9. [Validations and Exception Handling](#9-validations-and-exception-handling)
10. [Potential Issues and Handling](#10-potential-issues-and-handling)
11. [Data Consistency Rules](#11-data-consistency-rules)
12. [Print Format and Signed PDF](#12-print-format-and-signed-pdf)
13. [Emails and Notifications](#13-emails-and-notifications)
14. [Payment Gateway Adapter](#14-payment-gateway-adapter)
15. [Permissions](#15-permissions)
16. [Keeping Code and Database in Sync](#16-keeping-code-and-database-in-sync)
17. [Design Decisions](#17-design-decisions)
18. [Assumptions](#18-assumptions)
19. [Future Improvements](#19-future-improvements)

---

## 1. Business Requirements

The goal is one integrated flow inside ERPNext that connects three business processes and keeps every transaction recorded, monitored and consistent.

| Business need | Interpretation in this app |
|---|---|
| Sales Representatives create and manage orders on behalf of customers | Customers do not log in to ERPNext. Sales Reps create **Sales Orders** in Desk; a Sales Manager approves them before anything is sent to the customer |
| Customers review and electronically sign their agreements | Approving a Sales Order creates a **Sales Agreement**. The customer receives a personal link (no login), reviews the order summary and terms, then signs (typed name + drawn signature + consent) or rejects with a reason |
| After signing, customers receive a payment link and pay | Payment is only possible once the agreement is **Signed**. A **Payment Link** is created and emailed automatically right after signing |
| The transaction is properly recorded, monitored and maintained | Each payment becomes an ERPNext **Payment Entry** (real accounting). Every step is written to an **Order Activity Log** and the Sales Order timeline; statuses are visible on the Sales Order, in list views and on a workspace |
| Data stays consistent across modules | Agreement / payment status is mirrored on the Sales Order; changing an order after signing invalidates the old agreement; cancelling an order or a Payment Entry propagates to agreements and links |
| Third-party e-signature and payment gateway are optional | Signatures are captured in-app (jSignature, bundled with Frappe). Payments go through a gateway adapter with a simulated implementation; a real gateway can be plugged in |

---

## 2. Business Workflow

### Actors

| Actor | Access | Responsibilities |
|---|---|---|
| Sales Representative (Sales User) | Desk | Create Sales Orders, submit for approval, follow up, resend links |
| Sales Manager | Desk | Approve / reject orders, change orders after approval, cancel orders, maintain settings |
| Customer | Public pages via personal link (Guest) | Review, sign or reject the agreement; pay |
| Accounts User | Desk | Review payment links, attempts and Payment Entries; cancel Payment Entries (refunds) |
| Payment gateway | Webhook | Report payment results |
| System (scheduler) | Background | Expire links, time out stuck payments |

### End-to-end process

```mermaid
flowchart TB
    subgraph Desk
        A[Sales Rep: create Sales Order] --> B[Submit for Approval]
        B --> C{Sales Manager}
        C -- Reject --> R[Rejected → Revise → Draft]
        C -- Approve --> D[Sales Order submitted]
    end
    subgraph System
        D --> E[Sales Agreement: Pending<br/>signing email]
        H --> I[Signed PDF + Payment Link: Unpaid<br/>payment email]
        L --> M[Payment Entry submitted<br/>Payment Link: Paid<br/>Sales Order: Paid]
    end
    subgraph Customer
        E --> F[Open link → Viewed]
        F -- Reject --> G[Agreement: Rejected]
        F -- Sign --> H[Agreement: Signed]
        I --> J[Open payment page → Pay Now]
        J --> K{Gateway}
        K -- Failed --> J
        K -- Success --> L[Webhook]
    end
```

### Transaction statuses

| Entity | Statuses |
|---|---|
| Sales Order (workflow) | Draft → Pending Approval → Approved / Rejected → Cancelled |
| Sales Order `agreement_status` | Not Sent, Pending, Viewed, Signed, Rejected, Expired, Cancelled |
| Sales Order `payment_status` | Not Applicable, Link Sent, Paid, Expired, Cancelled |
| Sales Agreement | Pending, Viewed, Signed, Rejected, Expired, Cancelled |
| Payment Link | Unpaid, Paid, Expired, Cancelled |
| Payment Attempt | Pending, Success, Failed |

Valid combinations on the Sales Order:

| agreement_status | payment_status |
|---|---|
| Not Sent, Pending, Viewed, Rejected, Expired, Cancelled | Not Applicable or Cancelled |
| Signed | Link Sent, Paid, Expired or Cancelled |

---

## 3. Database Structure

The app uses Frappe DocTypes; each DocType is a MariaDB table named `tab<DocType>`. Standard columns (`name`, `owner`, `creation`, `modified`, `modified_by`, `docstatus`) exist on every table and are omitted below.

### Entity relationships

```mermaid
erDiagram
    CUSTOMER ||--o{ SALES_ORDER : places
    USER ||--o{ SALES_ORDER : "creates (Sales Rep)"
    SALES_ORDER ||--o{ SALES_AGREEMENT : "has (one active at a time)"
    SALES_AGREEMENT |o--o| SALES_AGREEMENT : "replaces (amended_from_agreement)"
    SALES_AGREEMENT ||--o{ PAYMENT_LINK : "has (one Unpaid at a time)"
    SALES_ORDER ||--o{ PAYMENT_LINK : "billed by"
    PAYMENT_LINK ||--o{ PAYMENT_ATTEMPT : "has"
    PAYMENT_LINK |o--o| PAYMENT_ENTRY : "results in"
    PAYMENT_ENTRY }o--|| SALES_ORDER : "advance against"
    SALES_ORDER ||--o{ ORDER_ACTIVITY_LOG : "audit trail"

    SALES_ORDER {
        string name PK
        string customer FK
        string workflow_state
        string agreement_status
        string sales_agreement FK
        string payment_status
        string payment_link FK
    }
    SALES_AGREEMENT {
        string name PK "AGR-YYYY-#####"
        string sales_order FK
        string customer FK
        string status
        string document_hash
        string token_hash UK
        datetime expires_at
        string signed_pdf
    }
    PAYMENT_LINK {
        string name PK "PL-YYYY-#####"
        string sales_order FK
        string sales_agreement FK
        string status
        decimal amount
        int failed_attempt_count
        string payment_entry FK
        string token_hash UK
    }
    PAYMENT_ATTEMPT {
        string name PK "PA-YYYY-######"
        string payment_link FK
        string gateway_reference UK
        string status
        decimal amount
    }
    ORDER_ACTIVITY_LOG {
        string name PK
        string sales_order FK
        string event
        string reference_doctype
        string reference_name
        string actor_type
    }
```

### Cardinality and reasons

| Relationship | Cardinality | Reason |
|---|---|---|
| Sales Order → Sales Agreement | 1 : N (max. 1 active) | An order can be changed after signing; the old agreement is cancelled and a new one created, so history is kept |
| Sales Agreement → Sales Agreement | 0..1 : 0..1 | `amended_from_agreement` links a replacement to the agreement it replaces |
| Sales Agreement → Payment Link | 1 : N (max. 1 Unpaid) | A link can expire, hit the attempt limit or be cancelled; a new link is then created |
| Payment Link → Payment Attempt | 1 : N | Failed payments can be retried; every attempt is kept for audit and idempotency |
| Payment Link → Payment Entry | 0..1 : 0..1 | A successful payment creates exactly one Payment Entry |
| Sales Order → Order Activity Log | 1 : N | Append-only audit trail; `reference_doctype` / `reference_name` point to the related document |

The Sales Order also stores the **current** agreement and payment link (`sales_agreement`, `payment_link`) plus their status, so list views and filters do not need joins.

### Custom fields on Sales Order

| Field | Type | Options | Notes |
|---|---|---|---|
| `workflow_state` | Link | Workflow State | Created by the Sales Order Approval workflow |
| `agreement_status` | Select | Not Sent / Pending / Viewed / Signed / Rejected / Expired / Cancelled | Read only, allow on submit, list view, standard filter, no copy |
| `sales_agreement` | Link | Sales Agreement | Read only, allow on submit, no copy |
| `payment_status` | Select | Not Applicable / Link Sent / Paid / Expired / Cancelled | Read only, allow on submit, list view, standard filter, no copy |
| `payment_link` | Link | Payment Link | Read only, allow on submit, no copy |

### Tables

#### Sales Agreement

Table `tabSales Agreement`, name: `AGR-.YYYY.-.#####`

| Field | Type | Options / Link | Required | Notes |
|---|---|---|:-:|---|
| `sales_order` | Link | Sales Order | ✓ |  |
| `customer` | Link | Customer | ✓ |  |
| `customer_name` | Data |  |  | fetch from `customer.customer_name` |
| `customer_email` | Data | Email | ✓ |  |
| `status` | Select | Pending / Viewed / Signed / Rejected / Expired / Cancelled | ✓ | default `Pending` |
| `sales_person` | Link | User |  |  |
| `expires_at` | Datetime |  | ✓ |  |
| `amended_from_agreement` | Link | Sales Agreement |  |  |
| `currency` | Link | Currency | ✓ |  |
| `grand_total` | Currency | currency | ✓ |  |
| `document_hash` | Data |  |  |  |
| `terms` | Text Editor |  | ✓ |  |
| `signer_name` | Data |  |  |  |
| `signed_at` | Datetime |  |  |  |
| `signer_ip` | Data |  |  |  |
| `signature` | Signature |  |  |  |
| `signed_pdf` | Attach |  |  |  |
| `signer_user_agent` | Small Text |  |  |  |
| `rejection_reason` | Small Text |  |  |  |
| `rejected_at` | Datetime |  |  |  |
| `cancel_reason` | Small Text |  |  |  |
| `sent_at` | Datetime |  |  |  |
| `viewed_at` | Datetime |  |  |  |
| `token_hash` | Data |  |  | unique, hidden |

#### Payment Link

Table `tabPayment Link`, name: `PL-.YYYY.-.#####`

| Field | Type | Options / Link | Required | Notes |
|---|---|---|:-:|---|
| `sales_order` | Link | Sales Order | ✓ |  |
| `sales_agreement` | Link | Sales Agreement | ✓ |  |
| `customer` | Link | Customer | ✓ |  |
| `customer_email` | Data | Email | ✓ |  |
| `sales_person` | Link | User |  | fetch from `sales_agreement.sales_person` |
| `status` | Select | Unpaid / Paid / Expired / Cancelled | ✓ | default `Unpaid` |
| `currency` | Link | Currency | ✓ |  |
| `amount` | Currency | currency | ✓ |  |
| `expires_at` | Datetime |  | ✓ |  |
| `gateway` | Select | Simulated | ✓ | default `Simulated` |
| `attempt_count` | Int |  |  | default `0` |
| `failed_attempt_count` | Int |  |  | default `0` |
| `paid_at` | Datetime |  |  |  |
| `payment_entry` | Link | Payment Entry |  |  |
| `cancel_reason` | Small Text |  |  |  |
| `token_hash` | Data |  |  | unique, hidden |

#### Payment Attempt

Table `tabPayment Attempt`, name: `PA-.YYYY.-.######`

| Field | Type | Options / Link | Required | Notes |
|---|---|---|:-:|---|
| `payment_link` | Link | Payment Link | ✓ |  |
| `sales_order` | Link | Sales Order | ✓ |  |
| `gateway` | Data |  | ✓ |  |
| `gateway_reference` | Data |  | ✓ | unique |
| `status` | Select | Pending / Success / Failed | ✓ | default `Pending` |
| `amount` | Currency |  | ✓ |  |
| `paid_amount` | Currency |  |  |  |
| `failure_reason` | Small Text |  |  |  |
| `webhook_received_at` | Datetime |  |  |  |
| `client_ip` | Data |  |  |  |
| `webhook_payload` | Code | JSON |  |  |

#### Order Activity Log

Table `tabOrder Activity Log`, name: `random hash`

| Field | Type | Options / Link | Required | Notes |
|---|---|---|:-:|---|
| `sales_order` | Link | Sales Order | ✓ |  |
| `event` | Select | Agreement Created / Signing Link Sent / Agreement Viewed / Agreement Signed / Agreement Rejected / Agreement Expired / Agreement Cancelled / Signing Link Resent / Payment Link Created / Payment Link Sent / Payment Link Resent / Payment Initiated / Payment Succeeded / Payment Failed / Payment Link Expired / Payment Link Cancelled / Payment Entry Created / Payment Entry Cancelled / Order Changed | ✓ |  |
| `reference_doctype` | Link | DocType |  |  |
| `reference_name` | Dynamic Link | reference_doctype |  |  |
| `from_status` | Data |  |  |  |
| `to_status` | Data |  |  |  |
| `actor_type` | Select | User / Customer / Gateway / System |  |  |
| `actor` | Data |  |  |  |
| `ip_address` | Data |  |  |  |
| `message` | Small Text |  |  |  |
| `data` | Code | JSON |  |  |

#### Sales E-Sign Settings

Table `tabSales E-Sign Settings` (Single — stored in `tabSingles`)

| Field | Type | Options / Link | Required | Notes |
|---|---|---|:-:|---|
| `default_terms` | Text Editor |  | ✓ |  |
| `signing_link_validity_hours` | Int |  | ✓ | default `72` |
| `payment_link_validity_hours` | Int |  | ✓ | default `24` |
| `max_payment_attempts` | Int |  | ✓ | default `5` |
| `mode_of_payment` | Link | Mode of Payment |  |  |
| `payment_gateway` | Select | Simulated | ✓ | default `Simulated` |
| `webhook_secret` | Password |  |  |  |


Unique keys: `token_hash` (Sales Agreement, Payment Link) and `gateway_reference` (Payment Attempt). Frappe adds indexes for link fields used in filters.

---

## 4. Integration with ERPNext

Built on Frappe 15.92 / ERPNext 15.92 with MariaDB 10.6 and Redis; full versions are listed under [Tech Stack](../README.md#tech-stack) in the README.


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

## 5. Code Map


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

## 6. Main Flows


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

## 7. State Machines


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

## 8. Sales Order Approval Workflow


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

A workflow is **not** used for Sales Agreement / Payment Link (see [Design Decisions](#17-design-decisions)).

---

## 9. Validations and Exception Handling

Custom exceptions map to HTTP status codes so the customer pages and the gateway get a meaningful response (`exceptions.py`):

| Exception | HTTP | Used when |
|---|---|---|
| `InvalidTokenError` | 404 | Unknown or replaced link token |
| `LinkExpiredError` | 410 | Signing / payment link expired |
| `InvalidStateError` | 409 | The current status does not allow the action |
| `InvalidSignatureError` | 401 | Webhook HMAC mismatch |
| `frappe.ValidationError` | 417 | Invalid input |
| `frappe.RateLimitExceededError` | 429 | More than 20 guest requests per minute |

| Area | Rule | Message |
|---|---|---|
| Sales Order | Customer must have an email (checked at Submit for Approval and at submit) | The customer has no email address. Add one so the signing link can be sent. |
| Sales Order | Grand total > 0 | The order total must be greater than 0. |
| Sales Order | No content change after payment | This order has been paid and can no longer be changed. |
| Sales Order | No cancel after payment | This order has been paid. Cancel the Payment Entry first. |
| Sales Order | Only one active agreement | This Sales Order already has an active agreement. |
| Signing | Valid token | This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative. |
| Signing | Not expired | This link has expired. Please contact your sales representative. |
| Signing | Status must be Pending / Viewed | This agreement is already {status}. |
| Signing | Sales Order still active | This order is no longer active. |
| Signing | Full name 3–140 characters | Full name is required (3–140 characters). |
| Signing | Signature present, PNG, ≤ 500 KB | Signature is required. / The signature image is too large. |
| Signing | Terms accepted | You must agree to the terms and conditions. |
| Signing | Order unchanged since agreement (document hash) | The order has changed since the agreement was created. Please contact your sales representative. |
| Rejecting | Reason ≥ 5 characters | A rejection reason is required (at least 5 characters). |
| Payment | Link Unpaid, not expired | This payment link is not active / has expired. |
| Payment | Failed attempts below the limit | Maximum payment attempts reached. |
| Payment | Outstanding amount > 0 | There is no outstanding amount to pay. |
| Payment | Mode of Payment configured | Mode of Payment is not set in Sales E-Sign Settings. |
| Webhook | Valid HMAC signature | Invalid webhook signature. (401) |
| Webhook | Known gateway reference | Unknown gateway reference. (404) |
| Webhook | Amount and currency equal the link | Attempt marked Failed: "Amount mismatch" |
| Records | Status changes only through system actions | Status is managed by the system and cannot be changed manually. |
| Records | Allowed status transitions only | {DocType} status cannot change from {from} to {to}. |

---

## 10. Potential Issues and Handling

| # | Scenario | Handling |
|---|---|---|
| 1 | Customer double-clicks **Sign** | Row lock + status check; the second request gets 409. The button is disabled while submitting |
| 2 | Customer opens an old link after the order changed | Old agreement is Cancelled; page explains the link is no longer valid |
| 3 | Sales Manager changes items after signing (Update Items) | Document hash changes → agreement and payment link cancelled, new agreement emailed |
| 4 | Order changed but somehow not re-signed | Document hash is re-checked before signing and before payment; payment is blocked |
| 5 | Gateway sends the same webhook twice | Attempt is already final → `already_processed`; no second Payment Entry |
| 6 | Webhook arrives but Payment Entry creation fails (e.g. missing bank account) | Whole transaction rolled back, error returned, attempt stays Pending so the gateway retries; error recorded in Error Log |
| 7 | Payment succeeds after the link was cancelled (order cancelled during checkout) | Attempt marked Failed with "manual refund is required" and logged for follow-up |
| 8 | Webhook amount / currency tampered | HMAC verification plus amount and currency comparison against the database |
| 9 | Payment page left open, no result from gateway | Attempt times out after 30 minutes (scheduler) and counts as a failure |
| 10 | Too many failed payments | Link cancelled at the limit; Sales Rep notified and can resend a new link |
| 11 | Customer has no email | Blocked at Submit for Approval |
| 12 | Email delivery fails | Email Queue retries automatically; Sales Rep can resend or copy the link |
| 13 | Link guessed / brute forced | 256-bit random tokens, stored hashed; guest endpoints rate limited |
| 14 | Payment Entry cancelled by Accounts (refund) | Payment link → Cancelled, Sales Order payment status → Cancelled, logged; a new link can be sent |
| 15 | Customer rejects | Sales Rep notified; order can be cancelled and amended, or changed so that a new agreement is sent |
| 16 | Someone edits an agreement status via REST | Rejected: status only changes through system actions |
| 17 | Sales Rep tries to approve their own order or change it after approval | Blocked by the approval workflow (Sales Manager only, no self-approval) |
| 18 | Link copied after the email was sent | The copied link replaces the emailed one; the customer page explains the link was replaced |

---

## 11. Data Consistency Rules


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

## 12. Print Format and Signed PDF


- Print Format **Print Format Sales Agreement** (Standard, Jinja, module Sales Esign), default for Sales Agreement through a Property Setter (fixture).
- The template is the file `sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html`; Frappe loads it automatically for standard print formats, so the HTML field stays empty.
- The same file is rendered directly for `/sign` and for the PDF (`utils/agreement_document.py`), because `frappe.get_print()` requires Print permission and customers are Guests.
- On signing, the agreement is frozen as `AGR-…-signed.pdf` (private file) and attached to the Sales Agreement (`signed_pdf`) and the Sales Order. The live template reads items from the Sales Order, so the frozen PDF is the permanent record of what was signed.
- CSS classes in the template are prefixed with `agr-` to avoid clashes with Frappe's print stylesheet in PDFs.

---

## 13. Emails and Notifications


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

## 14. Payment Gateway Adapter


```python
class PaymentGateway:
    def create_charge(self, payment_link, return_url) -> dict: ...   # {"reference", "redirect_url"}
    def get_redirect_url(self, reference, return_url) -> str: ...
    def sign_payload(self, raw_body: bytes) -> str: ...
    def verify_webhook(self, raw_body: bytes, signature: str) -> bool: ...
```

`SimulatedGateway` creates `SIM-YYYYMMDD-XXXXXXXX` references, shows `/pay/gateway`, and `simulate_result` builds and signs the same webhook payload a real gateway would send. A real gateway is added by subclassing `PaymentGateway` and registering it in `gateways.GATEWAYS`.

---

## 15. Permissions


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

## 16. Keeping Code and Database in Sync


| Change | Stored in | To apply |
|---|---|---|
| App DocTypes, print format, notifications, workspace, number cards | App files | `bench --site <site> migrate` |
| Sales Order custom fields, property setter, workflow | Database → `fixtures/` | Change via Customize Form, set *Module* = Sales Esign, then `bench --site <site> export-fixtures --app sales_esign` |
| Python code | App files | Picked up on reload (`bench start` in development) |
| `hooks.py`, `public/js` | App files | `bench --site <site> clear-cache` (scheduler changes need `migrate`) |
| `www/` pages and templates | App files | No action (`no_cache`) |

ERPNext DocTypes must be changed through **Customize Form** or **Custom Field**, never through the DocType form: with developer mode on, that writes into the ERPNext repository.

---

## 17. Design Decisions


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

---

## 18. Assumptions

1. Customers never log in; access is granted only by personal links sent to the customer's email.
2. One Sales Order corresponds to one agreement at a time and is paid in full with one payment (no instalments).
3. The amount due is the Sales Order rounded / grand total minus advances already paid.
4. A simple electronic signature (typed name, drawn signature, consent, timestamp, IP, device, document hash) is sufficient; certified digital signatures are out of scope.
5. Payments are recorded as **advances** against the Sales Order; invoicing and delivery follow the standard ERPNext process.
6. Every Sales Order needs Sales Manager approval before the agreement is sent.
7. Refunds are handled manually by Accounts by cancelling the Payment Entry.
8. The payment gateway is simulated; real gateway integration uses the same adapter and webhook path.
9. One company and one currency per Sales Order; the Online Payment Mode of Payment has a bank account configured for that company.

---

## 19. Future Improvements

- Real payment gateways (e.g. Midtrans, Xendit) as additional adapters.
- Certified e-signature providers for legally binding signatures.
- Store tokens encrypted so *Copy link* can return the existing link instead of replacing it.
- Approval rules by amount (e.g. only orders above a threshold need approval).
- Partial payments / instalments and automatic Sales Invoice creation after payment.
- WhatsApp or SMS delivery of links.
- Customer portal listing all of a customer's agreements and payments.
- Reports and dashboard charts (conversion from sent → signed → paid, average time to sign / pay).
