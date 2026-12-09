# Sales E-Sign

A Frappe / ERPNext app that adds **customer e-signature and online payment** to the Sales Order process.

A Sales Representative creates a Sales Order, a Sales Manager approves it, and the customer receives an email to review and sign the order agreement online. Once signed, the customer receives a payment link. A successful payment automatically creates a submitted ERPNext **Payment Entry** against the Sales Order. Every step is tracked on the Sales Order and in an audit log.

---

## Quick Start

You need a Frappe bench with **Frappe v15** and **ERPNext v15** already installed.

**1. Install the app**

```bash
cd frappe-bench
bench get-app https://github.com/laidalavenia/Sales-Esign-Erpnext.git
bench --site <your-site> install-app sales_esign
bench --site <your-site> migrate
```

**2. (Optional) Load demo users, customers and items**

```bash
bench --site <your-site> execute sales_esign.demo.create_demo_data
```

**3. Start the server**

```bash
bench start
```

Open `http://<your-site>:8000` and log in.

**4. One-time setup in Desk**

- **Mode of Payment → Online Payment**: set your company's bank account as *Default Account*.
- **Email Account** (optional): add an outgoing account to actually deliver emails. Without it, emails are visible in **Email Queue**.

**5. Try the flow**

1. Log in as a Sales User (demo: `rina.sales@example.com` / `Demo@12345`), create a Sales Order for *PT Graha Sehat Sentosa* → **Save** → **Actions → Submit for Approval**.
2. Log in as a Sales Manager (demo: `dedi.manager@example.com` / `Demo@12345`) → open the order → **Actions → Approve**.
3. Open the signing link from the customer email (or **E-Sign → Copy Signing Link** on the Sales Order) in a private window → **Sign**.
4. On the payment page click **Pay Now** → **Simulate Successful Payment**.
5. Back on the Sales Order: status **Paid** and a submitted **Payment Entry**.

## Contents

1. [Quick Start](#quick-start)
2. [Tech Stack](#tech-stack)
3. [Features](#features)
4. [How It Works](#how-it-works)
5. [Screenshots](#screenshots)
6. [Installation](#installation)
7. [Configuration](#configuration)
8. [Using the App](#using-the-app)
9. [Data Model](#data-model)
10. [Statuses](#statuses)
11. [API](#api)
12. [Background Jobs](#background-jobs)
13. [Security](#security)
14. [Project Structure](#project-structure)
15. [Troubleshooting](#troubleshooting)
16. [Contributing](#contributing)

**Full documentation:** [docs/TECHNICAL.md](docs/TECHNICAL.md) covers the business requirements and their interpretation, the proposed workflow and statuses, the **database structure and entity relationships** (ERD and field-level tables), validations and exception handling, potential issues and how they are handled, technical approach and design decisions, assumptions and future improvements.

---

## Tech Stack

| Component | Version | Used for |
|---|---|---|
| Frappe Framework | 15.92.0 | Application framework (DocTypes, REST API, web pages, scheduler) |
| ERPNext | 15.92.2 | Sales Order, Customer, Item, Payment Entry, accounting |
| Python | 3.12.3 | Server-side code |
| MariaDB | 10.6.27 | Database |
| Redis | 8.8.0 | Cache and background job queue (RQ) |
| Node.js / Yarn | 23.11.0 / 1.22.22 | Frappe asset build |
| Bench CLI | 5.31.0 | Site and app management |
| wkhtmltopdf | 0.12.6 (patched Qt) | PDF generation (print format, signed agreement) |
| Jinja | bundled with Frappe | Web pages, email templates, print format |
| jQuery / Bootstrap | 3.7.0 / 4.6.2 (bundled with Frappe) | Customer pages and dialogs |
| jSignature | v2 (bundled with Frappe) | Drawing the signature |

No additional Python or JavaScript packages are required. The payment gateway is simulated; email delivery uses any SMTP account configured in Frappe.

---

## Features

- **Sales Order approval workflow**: Draft → Pending Approval → Approved. Agreements are only sent after a Sales Manager approves the order.
- **Automatic order agreement**: approving the Sales Order creates a **Sales Agreement** and emails a personal signing link to the customer.
- **Customer signing page** (no login): the customer reviews the agreement (items, taxes, totals, terms), types their name, draws a signature and accepts the terms. They can also reject the agreement with a reason.
- **Signed PDF**: the signed agreement is frozen as a PDF and attached to both the Sales Agreement and the Sales Order.
- **Payment link**: sent automatically after signing, with the signed PDF attached.
- **Payment gateway adapter** with a built-in **simulated gateway** (success / failure), HMAC-signed webhooks and idempotent processing.
- **ERPNext accounting**: a successful payment creates and submits a **Payment Entry** (advance against the Sales Order).
- **Order change handling**: changing items after signing (Update Items) cancels the old agreement and payment link and sends a new agreement. Cancelling the order cancels open agreements and links.
- **Expiry and retries**: signing and payment links expire; failed payments can be retried up to a configurable limit.
- **Resend / copy links** from the Sales Order.
- **Notifications** to the Sales Rep (rejected, expired, paid) and a payment receipt to the customer.
- **Audit trail**: every event is logged in **Order Activity Log** and on the Sales Order timeline.
- **Workspace** with number cards (Awaiting Signature, Awaiting Payment, Paid This Month, Rejected or Expired).

No third-party libraries are added. Signatures use **jSignature**, which ships with Frappe.

---

## How It Works

```mermaid
flowchart LR
    A[Sales Rep creates<br/>Sales Order] --> B[Submit for Approval]
    B --> C{Sales Manager}
    C -- Reject --> A
    C -- Approve --> D[Sales Order submitted<br/>Sales Agreement created]
    D --> E[Signing email<br/>to customer]
    E --> F[Customer opens /sign]
    F -- Reject --> G[Agreement Rejected<br/>Sales Rep notified]
    F -- Sign --> H[Signed PDF attached<br/>Payment Link created]
    H --> I[Payment email<br/>to customer]
    I --> J[Customer opens /pay]
    J --> K[Payment gateway]
    K -- Failed --> J
    K -- Success --> L[Webhook → Payment Entry<br/>Sales Order = Paid]
    L --> M[Receipt to customer<br/>Sales Rep notified]
```

```mermaid
sequenceDiagram
    actor Customer
    participant Web as /sign · /pay pages
    participant API as sales_esign API
    participant GW as Payment gateway
    participant ERP as ERPNext

    Customer->>Web: Open signing link (token)
    Web->>ERP: Mark agreement Viewed
    Customer->>API: sign_agreement(token, name, signature)
    API->>ERP: Agreement Signed, PDF attached, Payment Link created
    API-->>Customer: Redirect to /pay
    Customer->>API: initiate_payment(token)
    API->>GW: Create charge
    GW-->>Customer: Checkout page
    GW->>API: webhook (HMAC signed)
    API->>ERP: Payment Entry submitted, Sales Order Paid
```

---

## Screenshots

**1. Signing request email.** Sent when the Sales Order is approved.

![Signing request email](docs/images/01-signing-request-email.png)

**2. Payment request email.** Sent after the customer signs; the signed agreement PDF is attached.

![Payment request email](docs/images/02-payment-request-email.png)

**3. Order payment page** (`/pay`).

![Order payment page](docs/images/03-order-payment-page.png)

**4. Simulated payment gateway** (`/pay/gateway`).

![Simulated payment gateway](docs/images/04-simulated-gateway-page.png)

**5. Payment received.** The Payment Entry is created and the Sales Order is marked Paid.

![Payment received](docs/images/05-payment-received-page.png)

---

## Installation

Requirements: a Frappe bench with **Frappe v15** and **ERPNext v15**, and `wkhtmltopdf` (used by Frappe for PDFs).

```bash
cd frappe-bench
bench get-app https://github.com/laidalavenia/Sales-Esign-Erpnext.git
bench --site <your-site> install-app sales_esign
bench --site <your-site> migrate
bench start
```

Installing the app:

- creates the DocTypes, custom fields on Sales Order, the approval workflow, print format, notifications, workspace and number cards;
- runs `after_install`, which creates the workflow states and actions, the **Online Payment** Mode of Payment and default **Sales E-Sign Settings** (default terms, link validity, webhook secret).

### Demo data (optional)

```bash
bench --site <your-site> execute sales_esign.demo.create_demo_data
```

Creates sample users, customers and items. Existing records are skipped, so it is safe to run more than once.

| Type | Records |
|---|---|
| Users (password `Demo@12345`) | `rina.sales@example.com` (Sales User), `dedi.manager@example.com` (Sales Manager), `sari.finance@example.com` (Accounts User / Manager) |
| Customers | `PT Graha Sehat Sentosa` (contact with email), `CV Maju Bersama` (no email) |
| Items | `WP-STD-01` Water Purifier Standard (5,000,000), `AP-ROOM-01` Air Purifier Room (3,500,000) |

---

## Configuration

### 1. Sales E-Sign Settings

`/app/sales-e-sign-settings` (System Manager / Sales Manager)

| Field | Default | Description |
|---|---|---|
| Default Terms and Conditions | 5 standard clauses | Used when the Sales Order has no terms |
| Signing Link Validity (Hours) | 72 | Lifetime of a signing link |
| Payment Link Validity (Hours) | 24 | Lifetime of a payment link |
| Max Payment Attempts | 5 | Failed attempts allowed before the link is cancelled |
| Mode of Payment | Online Payment | Used on the generated Payment Entry |
| Payment Gateway | Simulated | Gateway adapter |
| Webhook Secret | generated | HMAC key for webhook verification |

### 2. Bank account for the Mode of Payment

Open **Mode of Payment → Online Payment** and set the **Default Account** for your company to a **bank ledger (Asset)**. The installer only fills this automatically when the company's default bank account is an Asset account.

### 3. Outgoing email

Create an **Email Account** with *Enable Outgoing* and *Default Outgoing* checked. Without it, emails stay in **Email Queue** (`/app/email-queue`) and are not delivered.

For Gmail, use an **App Password** (Google Account → Security → 2-Step Verification → App passwords), with server `smtp.gmail.com`, port `587`, **Use TLS** on.

Emails are sent by the Frappe scheduler (`frappe.email.queue.flush`), usually within a few minutes. Make sure the scheduler is enabled (`bench --site <your-site> enable-scheduler`).

### 4. Roles

No new roles are added. Standard ERPNext roles are used:

| Role | Can |
|---|---|
| Sales User | Create Sales Orders, submit for approval, resend / copy links, view agreements and payment links |
| Sales Manager | Approve / reject / cancel Sales Orders, Update Items after approval, edit settings |
| Accounts User | View payment links, attempts and Payment Entries |
| System Manager | Everything |

Agreements, payment links, payment attempts and activity logs are **created by the system only**; users cannot create or edit them manually.

---

## Using the App

1. **Sales Rep** creates a Sales Order (customer with an email contact, items, taxes) → **Save** → **Actions → Submit for Approval**.
2. **Sales Manager** opens the order → **Actions → Approve**. The order is submitted, a Sales Agreement is created and the signing email is sent.
3. **Customer** opens the link, reviews the agreement and clicks **Sign** (or **Reject** with a reason).
4. The signed PDF is attached and the **payment email** is sent automatically.
5. **Customer** opens the payment link → **Pay Now** → completes payment on the gateway page.
6. A **Payment Entry** is created and submitted; the Sales Order shows **Paid**, the customer gets a receipt and the Sales Rep is notified.

### On the Sales Order

The **E-Signature & Payment** section (Terms tab) shows *Agreement Status*, *Sales Agreement*, *Payment Status* and *Payment Link*. A coloured headline shows the current stage.

The **E-Sign** button group provides:

| Button | When | What it does |
|---|---|---|
| Resend Signing Link | Agreement Pending / Viewed / Expired | New link, emailed to the customer |
| Copy Signing Link | Same | New link, copied to the clipboard (no email) |
| Resend Payment Link | Agreement Signed, not paid | New or renewed payment link, emailed |
| Copy Payment Link | Same | New link, copied to the clipboard (no email) |
| View Activity Log | Always | Opens the Order Activity Log for the order |

Resending or copying a link **replaces** the previous link; the old link stops working.

### Order changes and cancellation

| Action | Result |
|---|---|
| Update Items (Sales Manager) before payment | Old agreement and payment link cancelled, new agreement sent |
| Update Items or Cancel after payment | Blocked. Cancel the Payment Entry first |
| Cancel the Sales Order before payment | Agreement and payment link cancelled |
| Cancel the Payment Entry | Payment link cancelled, Sales Order payment status reverts; a new payment link can be sent |

---

## Data Model

```mermaid
erDiagram
    SALES_ORDER ||--o{ SALES_AGREEMENT : "has"
    SALES_AGREEMENT ||--o{ PAYMENT_LINK : "has"
    PAYMENT_LINK ||--o{ PAYMENT_ATTEMPT : "has"
    PAYMENT_LINK |o--o| PAYMENT_ENTRY : "creates"
    SALES_ORDER ||--o{ ORDER_ACTIVITY_LOG : "logs"
    SALES_AGREEMENT |o--o| SALES_AGREEMENT : "replaces"
```

| DocType | Type | Purpose |
|---|---|---|
| **Sales E-Sign Settings** | Single | App settings |
| **Sales Agreement** (`AGR-YYYY-#####`) | Normal | Agreement content, signature evidence (name, image, time, IP, device, document hash), signed PDF |
| **Payment Link** (`PL-YYYY-#####`) | Normal | Amount, expiry, attempt counters, resulting Payment Entry |
| **Payment Attempt** (`PA-YYYY-######`) | Normal | One row per payment try; gateway reference is unique (idempotency) |
| **Order Activity Log** | Normal | Audit trail of every event |

**Customizations on Sales Order** (fixtures): `agreement_status`, `sales_agreement`, `payment_status`, `payment_link` and the `workflow_state` field used by the **Sales Order Approval** workflow.

---

## Statuses

| Sales Agreement | Meaning |
|---|---|
| Pending | Sent, not opened yet |
| Viewed | Customer opened the link |
| Signed | Customer signed (final) |
| Rejected | Customer rejected with a reason (final) |
| Expired | Link expired; can be resent |
| Cancelled | Order changed or cancelled (final) |

| Payment Link | Meaning |
|---|---|
| Unpaid | Waiting for payment |
| Paid | Payment received, Payment Entry created |
| Expired | Link expired |
| Cancelled | Order changed / cancelled, max attempts reached, or Payment Entry cancelled |

On the Sales Order: **Agreement Status** (Not Sent, Pending, Viewed, Signed, Rejected, Expired, Cancelled) and **Payment Status** (Not Applicable, Link Sent, Paid, Expired, Cancelled).

---

## API

Desk data is available through the standard Frappe REST API (`/api/resource/...`). Custom endpoints exist only where the standard API is not enough:

| Endpoint (`POST /api/method/...`) | Access | Purpose |
|---|---|---|
| `sales_esign.api.public.sign_agreement` | Guest + token | Sign the agreement |
| `sales_esign.api.public.reject_agreement` | Guest + token | Reject with a reason |
| `sales_esign.api.public.initiate_payment` | Guest + token | Start a payment attempt |
| `sales_esign.api.gateway.webhook` | `X-Signature` HMAC header | Payment result from the gateway |
| `sales_esign.api.gateway.simulate_result` | Guest + gateway reference | Simulated gateway only |
| `sales_esign.api.internal.resend_signing_link` | Sales User / Manager | Resend (`send_email=1`) or copy (`send_email=0`) |
| `sales_esign.api.internal.resend_payment_link` | Sales User / Manager | Same, for payment links |

Customer pages (`/sign`, `/pay`, `/pay/gateway`) are rendered server-side, so agreement data is never exposed as a public JSON endpoint. Guest endpoints are rate-limited (20 requests / minute).

Example webhook payload:

```json
{
  "gateway_reference": "SIM-20261210-A3174272",
  "status": "success",
  "amount": 9350000,
  "currency": "IDR",
  "paid_at": "2026-12-10 05:45:00"
}
```

The `X-Signature` header is `hex(HMAC-SHA256(webhook_secret, raw_body))`.

---

## Background Jobs

Hourly (`scheduler_events`):

| Job | Does |
|---|---|
| `sales_esign.tasks.expire_agreements` | Pending / Viewed agreements past their expiry → Expired |
| `sales_esign.tasks.expire_payment_links` | Unpaid links past their expiry → Expired |
| `sales_esign.tasks.timeout_pending_attempts` | Attempts pending for more than 30 minutes → Failed |

---

## Security

- Links carry a random 256-bit token; only its **SHA-256 hash** is stored.
- Customers have no Desk access. Guest users have **no DocType permissions**; they can only use the token-based pages and endpoints.
- Agreement and payment statuses can only change through system actions; manual edits (form or REST) are rejected.
- A **document hash** (SHA-256 of items, taxes, totals and terms) is stored on signing and re-checked before payment, so a changed order cannot be paid against an old signature.
- Signing uses row locks to prevent double submission.
- Webhooks are verified with **HMAC-SHA256** and processed **idempotently** (a gateway reference is processed once).
- Payment Entry creation and status updates run in **one database transaction**; on error everything is rolled back and the gateway can retry.

---

## Project Structure

```
sales_esign/
├── hooks.py                    # doc_events, scheduler, fixtures, doctype_js, after_install
├── install.py                  # after_install: workflow masters, Mode of Payment, settings
├── demo.py                     # demo data
├── exceptions.py               # HTTP-mapped errors (404 / 409 / 410 / 401)
├── api/                        # public.py, gateway.py, internal.py
├── services/                   # agreement.py, payment.py, notification.py
├── gateways/                   # base.py (adapter), simulated.py
├── overrides/                  # sales_order.py, payment_entry.py (doc_events)
├── tasks.py                    # scheduler jobs
├── utils/                      # tokens, hashing, activity log, agreement PDF
├── www/                        # sign.html/.py, pay/index.html/.py, pay/gateway.html/.py
├── templates/emails/           # signing_request.html, payment_request.html
├── public/js/sales_order.js    # E-Sign buttons and status headline
├── fixtures/                   # custom fields, property setter, workflow
└── sales_esign/                # module: doctype/, print_format/, notification/, workspace/, number_card/
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Emails stay *Not Sent* | Configure an outgoing Email Account and keep the scheduler running; or run `bench --site <site> execute frappe.email.queue.flush` |
| "Invalid Outgoing Mail Server or Port: Connection unexpectedly closed" with Gmail | Gmail rejected the login. Use an App Password (without spaces), not the account password |
| Payment fails with a Mode of Payment account error | Set a bank (Asset) default account on Mode of Payment **Online Payment** |
| Customer sees "This link is invalid or has been replaced" | The link was resent or copied after the email was sent; use the latest link |
| Submit for Approval fails: "The customer has no email address" | Add an email to the customer's primary contact |
| Changes in the app files are not visible | `bench --site <site> migrate && bench --site <site> clear-cache` |

---

## Contributing

This app uses `pre-commit` for formatting and linting:

```bash
cd apps/sales_esign
pre-commit install
```

Tools: ruff, eslint, prettier, pyupgrade.

## License

MIT
