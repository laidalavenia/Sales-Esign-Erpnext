# Setup & Build Guide — Custom App `sales_esign`

Panduan lengkap membangun custom app `sales_esign`: instalasi, daftar DocType baru & DocType existing yang di-adjust, konfigurasi field, Role Permission, API, daftar script, cara menjaga sinkron antara repo & database, serta rencana commit.

> **Lokasi menjalankan command**
>
> | Command | Dijalankan dari |
> |---|---|
> | `bench ...` (termasuk `bench start`) | `~/Documents/frappe-projects/frappe-bench` |
> | `git ...` | `~/Documents/frappe-projects/frappe-bench/apps/sales_esign` |
>
> Site: `site.com` (dibuka di browser lewat `http://site.localhost:8000`).

---

## Daftar Isi

1. [Kondisi Awal](#1-kondisi-awal)
2. [Instalasi Custom App](#2-instalasi-custom-app)
3. [Ringkasan Perubahan](#3-ringkasan-perubahan)
4. [DocType Baru — Konfigurasi Lengkap](#4-doctype-baru--konfigurasi-lengkap)
5. [DocType Existing yang Di-adjust](#5-doctype-existing-yang-di-adjust)
6. [Role & Permission (Role Permission Manager)](#6-role--permission-role-permission-manager)
7. [Notification](#7-notification)
8. [Print Format](#8-print-format)
9. [Workspace & Number Card](#9-workspace--number-card)
10. [API](#10-api)
11. [Daftar Script](#11-daftar-script)
12. [Menjaga Sinkron Repo ↔ Database](#12-menjaga-sinkron-repo--database)
13. [Data Master](#13-data-master)
14. [Rencana Commit](#14-rencana-commit)
15. [Command Harian](#15-command-harian)
16. [Cara Install untuk Penguji](#16-cara-install-untuk-penguji)
17. [Troubleshooting](#17-troubleshooting)

---

## 1. Kondisi Awal

| Komponen | Status |
|---|---|
| Frappe / ERPNext | 15.92.0 / 15.92.2 (terpasang di `site.com`) |
| Python / MariaDB | 3.12.3 / 10.6.27 |
| Setup Wizard | ✅ Selesai — Company **PT. Personal Project**, Asia/Jakarta |
| Scheduler | ✅ Aktif |
| Developer mode | ❌ Belum aktif |
| Mode of Payment "Online Payment" | ❌ Belum ada (dibuat otomatis oleh `after_install`) |

---

## 2. Instalasi Custom App

### 2.1 Aktifkan developer mode

Wajib **sebelum** membuat DocType, supaya DocType tersimpan sebagai file di app (bukan hanya di database).

```bash
cd ~/Documents/frappe-projects/frappe-bench
bench set-config -g developer_mode 1
bench --site site.com clear-cache
# restart bench start (Ctrl+C lalu bench start lagi)
```

### 2.2 Buat app

```bash
bench new-app sales_esign
```

| Prompt | Isi |
|---|---|
| App Title | `Sales Esign` (default; **tidak boleh** ada tanda `-`) |
| App Description | `Sales Order, E-Signature & Payment Management integrated with ERPNext` |
| App Publisher | nama kamu |
| App Email | email kamu |
| App License | `mit` |
| Create GitHub Workflow action for unittests | `N` |

Otomatis: `git init` (branch `develop`) + commit **"feat: Initialize App"**.

### 2.3 Install ke site

```bash
bench --site site.com install-app sales_esign
bench --site site.com list-apps        # sales_esign harus muncul
```

### 2.4 Hubungkan ke GitHub

```bash
cd apps/sales_esign
git branch -M main
gh repo create sales_esign --public --source=. --remote=origin   # atau buat lewat website
git push -u origin main
```

Yang di-push **hanya** folder `apps/sales_esign`.

---

## 3. Ringkasan Perubahan

### 3.1 DocType baru (module **Sales Esign**)

| # | DocType | Jenis | Fungsi |
|---|---|---|---|
| 1 | **Sales E-Sign Settings** | Single | Pengaturan (S&K default, masa berlaku link, Mode of Payment, dll.) |
| 2 | **Sales Agreement** | Normal | Perjanjian + bukti tanda tangan |
| 3 | **Payment Link** | Normal | Link pembayaran & status bayar |
| 4 | **Payment Attempt** | Normal | Setiap percobaan bayar (idempotency) |
| 5 | **Order Activity Log** | Normal | Jejak audit |

### 3.2 DocType existing yang di-adjust

| DocType | Adjust | Cara |
|---|---|---|
| **Sales Order** | 6 custom field | Customize Form → fixtures `Custom Field` |
| | Server logic (submit, update after submit, cancel) | `doc_events` di `hooks.py` → `overrides/sales_order.py` |
| | Tombol E-Sign di form | `doctype_js` → `public/js/sales_order.js` |
| **Payment Entry** | Logic saat cancel | `doc_events` → `overrides/payment_entry.py` |
| **Mode of Payment** | Data "Online Payment" | Dibuat oleh `install.py` (data, bukan perubahan struktur) |

> Tidak ada perubahan field pada Payment Entry, Customer, Contact, dan Item.

### 3.3 Komponen lain

| Komponen | Jumlah | Disimpan sebagai |
|---|---|---|
| Notification | 5 | File (Is Standard) |
| Print Format | 1 (+ 1 template Jinja) | File (Standard) |
| Workspace | 1 | File (module Sales Esign) |
| Number Card | 4 | File (Is Standard) |
| Web page (`www/`) | 3 | File |
| Custom API (whitelisted) | 7 | File Python |
| Scheduler job | 3 | `hooks.py` + `tasks.py` |

---

## 4. DocType Baru — Konfigurasi Lengkap

### 4.0 Cara membuat lewat UI (berlaku untuk semua DocType baru)

1. `http://site.localhost:8000/app/doctype/new`
2. **Name** = nama DocType, **Module** = `Sales Esign`, **Custom?** = ❌ (jangan dicentang)
3. Tab **Form** → tambahkan field sesuai tabel
4. Tab **Settings** → isi sesuai tabel "Pengaturan DocType"
5. Tab **Permission Rules** → isi sesuai [§6](#6-role--permission-role-permission-manager)
6. **Save** → file JSON otomatis terbentuk di `apps/sales_esign/sales_esign/sales_esign/doctype/<nama_doctype>/`

Nama kolom pada tabel field sama dengan nama checkbox / properti di Form Builder (klik field → panel kanan). ✅ = dicentang.

> **Fetch From & Fetch on Save if Empty**: tanpa *Fetch on Save if Empty*, Frappe mengambil ulang nilai dari dokumen yang di-link **setiap kali dokumen disimpan** (DocType non-submittable). Sales Agreement disimpan berkali-kali (Viewed, Signed, Cancelled), jadi field hasil fetch wajib dicentang *Fetch on Save if Empty* agar data saat perjanjian dibuat tetap.

> **Kolom Keterangan** hanya menyebut properti yang perlu diisi selain kolom tabel; properti lain dibiarkan kosong.
>
> Di panel kanan field (Form Builder) ada 4 jenis *Depends On*. Yang dipakai di app ini hanya **Display Depends On (JS)**:
>
> | Properti | Fieldname | Fungsi | Dipakai? |
> |---|---|---|---|
> | **Display Depends On (JS)** | `depends_on` | Field/section **tampil** hanya jika kondisi benar | ✅ `signature_section`, `rejection_section` |
> | Mandatory Depends On (JS) | `mandatory_depends_on` | Field **wajib diisi** hanya jika kondisi benar | ❌ |
> | Read Only Depends On (JS) | `read_only_depends_on` | Field **read only** hanya jika kondisi benar | ❌ (semua field sudah Read Only permanen) |
> | Collapsible Depends On (JS) | `collapsible_depends_on` | Section yang Collapsible **terbuka otomatis** jika kondisi benar (muncul setelah *Collapsible* dicentang) | ❌ |
>
> **Collapsible** (khusus Section Break) = section bisa dilipat dan tertutup secara default.

> **In List Filter** = field muncul sebagai filter di bar atas List View (fieldname properti: `in_standard_filter`). Jangan tertukar dengan **In Filter** (properti lama, tidak dipakai Desk v15) atau **In Global Search** (pencarian global Ctrl+K, tidak dipakai di app ini).

---

### 4.1 Sales E-Sign Settings

**Pengaturan DocType**

| Properti | Nilai |
|---|---|
| Module | Sales Esign |
| Is Single | ✅ |
| Track Changes | ✅ |

**Field**

| # | Label | Fieldname | Type | Options | Default | Mandatory | Keterangan |
|---|---|---|---|---|---|:-:|---|
| 1 | Agreement | `agreement_section` | Section Break | | | | |
| 2 | Default Terms and Conditions | `default_terms` | Text Editor | | | ✅ | Dipakai jika Sales Order tidak punya S&K |
| 3 | Link Validity | `validity_section` | Section Break | | | | |
| 4 | Signing Link Validity (Hours) | `signing_link_validity_hours` | Int | | 72 | ✅ | |
| 5 | Payment Link Validity (Hours) | `payment_link_validity_hours` | Int | | 24 | ✅ | |
| 6 | | `validity_column_break` | Column Break | | | | |
| 7 | Max Payment Attempts | `max_payment_attempts` | Int | | 5 | ✅ | |
| 8 | Payment | `payment_section` | Section Break | | | | |
| 9 | Mode of Payment | `mode_of_payment` | Link | Mode of Payment | | | Wajib saat membuat Payment Entry (divalidasi di kode) |
| 10 | Payment Gateway | `payment_gateway` | Select | `Simulated` | Simulated | ✅ | |
| 11 | | `payment_column_break` | Column Break | | | | |
| 12 | Webhook Secret | `webhook_secret` | Password | | | | Dibuat otomatis oleh `after_install` |

**Validasi (controller `sales_e_sign_settings.py`)**: semua angka > 0.

---

### 4.2 Sales Agreement

**Pengaturan DocType**

| Properti | Nilai |
|---|---|
| Module | Sales Esign |
| Naming Rule | Expression (old style) → Auto Name `AGR-.YYYY.-.#####` |
| Title Field | `customer_name` |
| Show Title in Link Fields | ✅ |
| Search Fields | `sales_order,customer,status` |
| Sort Field / Order | `creation` / DESC |
| Track Changes | ✅ |
| User Cannot Create (`in_create`) | ✅ (hanya dibuat sistem) |
| Allow Rename | ❌ |
| Default Print Format | **Tidak diisi di DocType** (Frappe menolak untuk DocType standar). Diatur lewat Customize Form → lihat §8.2 |

**Field**

| # | Label | Fieldname | Type | Options | Default | Mandatory | Read Only | In List View | In List Filter | Unique | Hidden | Keterangan |
|---|---|---|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| 1 | Sales Order | `sales_order` | Link | Sales Order | | ✅ | ✅ | ✅ | ✅ | | | |
| 2 | Customer | `customer` | Link | Customer | | ✅ | ✅ | | ✅ | | | |
| 3 | Customer Name | `customer_name` | Data | | | | ✅ | ✅ | | | | Fetch From: `customer.customer_name`, **Fetch on Save if Empty ✅** (nama customer saat perjanjian dibuat tidak ikut berubah jika master Customer diubah) |
| 4 | Customer Email | `customer_email` | Data | Email | | ✅ | ✅ | | | | | Options `Email` = validasi format email. Diisi kode dari `Sales Order.contact_email`, fallback `Customer.email_id` |
| 5 | | `column_break_main` | Column Break | | | | | | | | | |
| 6 | Status | `status` | Select | `Pending`<br/>`Viewed`<br/>`Signed`<br/>`Rejected`<br/>`Expired`<br/>`Cancelled` | Pending | ✅ | ✅ | ✅ | ✅ | | | |
| 7 | Sales Person | `sales_person` | Link | User | | | ✅ | | ✅ | | | Owner Sales Order; penerima Notification |
| 8 | Expires At | `expires_at` | Datetime | | | ✅ | ✅ | | | | | |
| 9 | Replaces Agreement | `amended_from_agreement` | Link | Sales Agreement | | | ✅ | | | | | Agreement lama yang digantikan |
| 10 | Order Summary | `order_section` | Section Break | | | | | | | | | |
| 11 | Currency | `currency` | Link | Currency | | ✅ | ✅ | | | | | |
| 12 | Grand Total | `grand_total` | Currency | `currency` | | ✅ | ✅ | ✅ | | | | |
| 13 | Document Hash | `document_hash` | Data | | | | ✅ | | | | | SHA-256 isi pesanan (dihitung saat dibuat, diverifikasi saat tanda tangan & bayar) |
| 14 | Terms and Conditions | `terms` | Text Editor | | | ✅ | ✅ | | | | | |
| 15 | Signature | `signature_section` | Section Break | | | | | | | | | **Display Depends On (JS)**: `eval:doc.status=="Signed"` → section (beserta isinya) hanya tampil jika Signed |
| 16 | Signer Name | `signer_name` | Data | | | | ✅ | | | | | |
| 17 | Signed At | `signed_at` | Datetime | | | | ✅ | | | | | |
| 18 | Signer IP | `signer_ip` | Data | | | | ✅ | | | | | |
| 19 | | `column_break_signature` | Column Break | | | | | | | | | |
| 20 | Signature | `signature` | Signature | | | | ✅ | | | | | Gambar tanda tangan (jSignature) |
| 21 | Signed PDF | `signed_pdf` | Attach | | | | ✅ | | | | | PDF beku saat Signed (lihat §8) |
| 22 | Signer Device | `signer_user_agent` | Small Text | | | | ✅ | | | | | |
| 23 | Rejection / Cancellation | `rejection_section` | Section Break | | | | | | | | | **Display Depends On (JS)**: `eval:in_list(["Rejected","Cancelled"], doc.status)` → hanya tampil jika Rejected / Cancelled |
| 24 | Rejection Reason | `rejection_reason` | Small Text | | | | ✅ | | | | | |
| 25 | Rejected At | `rejected_at` | Datetime | | | | ✅ | | | | | |
| 26 | Cancel Reason | `cancel_reason` | Small Text | | | | ✅ | | | | | |
| 27 | Tracking | `tracking_section` | Section Break | | | | | | | | | **Collapsible** ✅ (Collapsible Depends On (JS) kosong → selalu tertutup, bisa dibuka manual) |
| 28 | Sent At | `sent_at` | Datetime | | | | ✅ | | | | | |
| 29 | Viewed At | `viewed_at` | Datetime | | | | ✅ | | | | | |
| 30 | Token Hash | `token_hash` | Data | | | | ✅ | | | ✅ | ✅ | SHA-256 dari token link. **Jangan centang Mandatory** (Frappe menolak Hidden + Mandatory); selalu diisi oleh kode |

---

### 4.3 Payment Link

**Pengaturan DocType**

| Properti | Nilai |
|---|---|
| Module | Sales Esign |
| Naming Rule | Expression (old style) → Auto Name `PL-.YYYY.-.#####` |
| Title Field | `customer` |
| Search Fields | `sales_order,customer,status` |
| Sort Field / Order | `creation` / DESC |
| Track Changes | ✅ |
| User Cannot Create | ✅ |
| Allow Rename | ❌ |

**Field**

| # | Label | Fieldname | Type | Options | Default | Mandatory | Read Only | In List View | In List Filter | Unique | Hidden | Keterangan |
|---|---|---|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| 1 | Sales Order | `sales_order` | Link | Sales Order | | ✅ | ✅ | ✅ | ✅ | | | |
| 2 | Sales Agreement | `sales_agreement` | Link | Sales Agreement | | ✅ | ✅ | | | | | |
| 3 | Customer | `customer` | Link | Customer | | ✅ | ✅ | | ✅ | | | |
| 4 | Customer Email | `customer_email` | Data | Email | | ✅ | ✅ | | | | | Options `Email` = validasi format email. Disalin kode dari Sales Agreement; penerima Notification bukti bayar |
| 5 | Sales Person | `sales_person` | Link | User | | | ✅ | | | | | Fetch From: `sales_agreement.sales_person`, **Fetch on Save if Empty ✅** |
| 6 | | `column_break_main` | Column Break | | | | | | | | | |
| 7 | Status | `status` | Select | `Unpaid`<br/>`Paid`<br/>`Expired`<br/>`Cancelled` | Unpaid | ✅ | ✅ | ✅ | ✅ | | | |
| 8 | Currency | `currency` | Link | Currency | | ✅ | ✅ | | | | | |
| 9 | Amount | `amount` | Currency | `currency` | | ✅ | ✅ | ✅ | | | | |
| 10 | Expires At | `expires_at` | Datetime | | | ✅ | ✅ | | | | | |
| 11 | Gateway | `gateway` | Select | `Simulated` | Simulated | ✅ | ✅ | | | | | |
| 12 | Result | `result_section` | Section Break | | | | | | | | | |
| 13 | Attempt Count | `attempt_count` | Int | | 0 | | ✅ | | | | | |
| 14 | Failed Attempt Count | `failed_attempt_count` | Int | | 0 | | ✅ | | | | | |
| 15 | Paid At | `paid_at` | Datetime | | | | ✅ | | | | | |
| 16 | | `column_break_result` | Column Break | | | | | | | | | |
| 17 | Payment Entry | `payment_entry` | Link | Payment Entry | | | ✅ | | | | | |
| 18 | Cancel Reason | `cancel_reason` | Small Text | | | | ✅ | | | | | |
| 19 | Token Hash | `token_hash` | Data | | | | ✅ | | | ✅ | ✅ | **Jangan centang Mandatory** (Frappe menolak Hidden + Mandatory); selalu diisi oleh kode |

---

### 4.4 Payment Attempt

**Pengaturan DocType**

| Properti | Nilai |
|---|---|
| Module | Sales Esign |
| Naming Rule | Expression (old style) → Auto Name `PA-.YYYY.-.######` |
| Title Field | `gateway_reference` |
| Sort Field / Order | `creation` / DESC |
| User Cannot Create | ✅ |
| Allow Rename | ❌ |

**Field**

| # | Label | Fieldname | Type | Options | Default | Mandatory | Read Only | In List View | In List Filter | Unique | Keterangan |
|---|---|---|---|---|---|:-:|:-:|:-:|:-:|:-:|---|
| 1 | Payment Link | `payment_link` | Link | Payment Link | | ✅ | ✅ | ✅ | ✅ | | |
| 2 | Sales Order | `sales_order` | Link | Sales Order | | ✅ | ✅ | | ✅ | | |
| 3 | Gateway | `gateway` | Data | | | ✅ | ✅ | | | | |
| 4 | Gateway Reference | `gateway_reference` | Data | | | ✅ | ✅ | ✅ | | ✅ | Kunci idempotency |
| 5 | | `column_break_main` | Column Break | | | | | | | | |
| 6 | Status | `status` | Select | `Pending`<br/>`Success`<br/>`Failed` | Pending | ✅ | ✅ | ✅ | ✅ | | |
| 7 | Amount | `amount` | Currency | | | ✅ | ✅ | ✅ | | | |
| 8 | Paid Amount | `paid_amount` | Currency | | | | ✅ | | | | Dari webhook |
| 9 | Failure Reason | `failure_reason` | Small Text | | | | ✅ | | | | |
| 10 | Webhook | `webhook_section` | Section Break | | | | | | | | **Collapsible** ✅ (Collapsible Depends On (JS) kosong) |
| 11 | Webhook Received At | `webhook_received_at` | Datetime | | | | ✅ | | | | |
| 12 | Client IP | `client_ip` | Data | | | | ✅ | | | | |
| 13 | Webhook Payload | `webhook_payload` | Code | JSON | | | ✅ | | | | |

---

### 4.5 Order Activity Log

**Pengaturan DocType**

| Properti | Nilai |
|---|---|
| Module | Sales Esign |
| Naming Rule | Random (hash) |
| Title Field | `event` |
| Sort Field / Order | `creation` / DESC |
| User Cannot Create | ✅ |
| Allow Rename | ❌ |

**Field**

| # | Label | Fieldname | Type | Options | Mandatory | Read Only | In List View | In List Filter | Keterangan |
|---|---|---|---|---|:-:|:-:|:-:|:-:|---|
| 1 | Sales Order | `sales_order` | Link | Sales Order | ✅ | ✅ | ✅ | ✅ | |
| 2 | Event | `event` | Select | lihat di bawah | ✅ | ✅ | ✅ | ✅ | |
| 3 | Reference Type | `reference_doctype` | Link | DocType | | ✅ | | | |
| 4 | Reference Name | `reference_name` | Dynamic Link | `reference_doctype` | | ✅ | ✅ | | |
| 5 | | `column_break_main` | Column Break | | | | | | |
| 6 | From Status | `from_status` | Data | | | ✅ | | | |
| 7 | To Status | `to_status` | Data | | | ✅ | ✅ | | |
| 8 | Actor Type | `actor_type` | Select | `User`<br/>`Customer`<br/>`Gateway`<br/>`System` | | ✅ | | ✅ | |
| 9 | Actor | `actor` | Data | | | ✅ | | | |
| 10 | IP Address | `ip_address` | Data | | | ✅ | | | |
| 11 | Detail | `detail_section` | Section Break | | | | | | |
| 12 | Message | `message` | Small Text | | | ✅ | | | |
| 13 | Data | `data` | Code | JSON | | ✅ | | | |

Options `event`:

```
Agreement Created
Signing Link Sent
Agreement Viewed
Agreement Signed
Agreement Rejected
Agreement Expired
Agreement Cancelled
Signing Link Resent
Payment Link Created
Payment Link Sent
Payment Link Resent
Payment Initiated
Payment Succeeded
Payment Failed
Payment Link Expired
Payment Link Cancelled
Payment Entry Created
Payment Entry Cancelled
Order Changed
```

---

## 5. DocType Existing yang Di-adjust

> **Penting:** DocType milik ERPNext/Frappe (Sales Order, Payment Entry, dll.) **selalu** diubah lewat **Customize Form** (`/app/customize-form`) atau form **Custom Field** (`/app/custom-field/new`), **bukan** `/app/doctype/Sales Order`. Dengan developer mode aktif, Save di form DocType akan menulis ke file JSON di repo ERPNext: tidak ikut repo `sales_esign` dan hilang saat ERPNext di-update. Form DocType hanya untuk DocType module **Sales Esign**.

### 5.1 Sales Order

#### 5.1.1 Custom Field

Dibuat lewat **Customize Form** (`/app/customize-form?doc_type=Sales Order`), disisipkan **setelah field `terms`**. Di Customize Form checkbox filter bernama **In Standard Filter** (sama dengan *In List Filter* di Form Builder DocType).

| # | Label | Fieldname | Type | Options | Default | Insert After | Read Only | Allow on Submit | In List View | In Standard Filter | No Copy | Lainnya |
|---|---|---|---|---|---|---|:-:|:-:|:-:|:-:|:-:|---|
| 1 | E-Signature & Payment | `esign_section` | Section Break | | | `terms` | | | | | | **Collapsible** ✅ (Collapsible Depends On (JS) kosong) |
| 2 | Agreement Status | `agreement_status` | Select | `Not Sent`<br/>`Pending`<br/>`Viewed`<br/>`Signed`<br/>`Rejected`<br/>`Expired`<br/>`Cancelled` | Not Sent | `esign_section` | ✅ | ✅ | ✅ | ✅ | ✅ | |
| 3 | Sales Agreement | `sales_agreement` | Link | Sales Agreement | | `agreement_status` | ✅ | ✅ | | | ✅ | |
| 4 | | `esign_column_break` | Column Break | | | `sales_agreement` | | | | | | |
| 5 | Payment Status | `payment_status` | Select | `Not Applicable`<br/>`Link Sent`<br/>`Paid`<br/>`Expired`<br/>`Cancelled` | Not Applicable | `esign_column_break` | ✅ | ✅ | ✅ | ✅ | ✅ | |
| 6 | Payment Link | `payment_link` | Link | Payment Link | | `payment_status` | ✅ | ✅ | | | ✅ | |

Setelah dibuat: buka `/app/custom-field?dt=Sales Order` → tiap field isi **Module (for export)** = `Sales Esign` → lalu export fixtures (lihat [§12.3](#123-custom-field-property-setter--custom-docperm-fixtures)).

> **Update status di kode memakai `frappe.db.set_value` / `doc.db_set`**, bukan `doc.save()`, supaya tidak memicu ulang hook `on_update_after_submit` Sales Order.

#### 5.1.2 Server logic (`doc_events`)

| Event | Fungsi | Isi |
|---|---|---|
| `before_submit` | `sales_esign.overrides.sales_order.before_submit` | Validasi email customer & grand total > 0 |
| `on_submit` | `sales_esign.overrides.sales_order.on_submit` | Buat Sales Agreement, kirim email link tanda tangan, set `agreement_status = Pending` |
| `before_update_after_submit` | `sales_esign.overrides.sales_order.before_update_after_submit` | Tolak perubahan jika `payment_status = Paid` |
| `on_update_after_submit` | `sales_esign.overrides.sales_order.on_update_after_submit` | Jika `document_hash` berubah → cancel agreement & link aktif, buat agreement baru |
| `before_cancel` | `sales_esign.overrides.sales_order.before_cancel` | Tolak jika `payment_status = Paid` |
| `on_cancel` | `sales_esign.overrides.sales_order.on_cancel` | Cancel agreement & link aktif, set status `Cancelled` |

> ERPNext **Update Items** memanggil `save()` pada Sales Order yang sudah submit, sehingga `on_update_after_submit` ikut terpicu.

#### 5.1.3 Client logic (`doctype_js` → `public/js/sales_order.js`)

| Event | Isi |
|---|---|
| `refresh` | Tombol grup **E-Sign**: *Resend Signing Link*, *Copy Signing Link* (jika `agreement_status` ∈ Pending/Viewed/Expired); *Resend Payment Link* (jika `payment_status` ∈ Link Sent/Expired/Cancelled & agreement Signed); *View Activity Log* (selalu, jika docstatus = 1) |
| `refresh` | Dashboard indicator / headline: "Menunggu tanda tangan", "Menunggu pembayaran", "Lunas" |

### 5.2 Payment Entry

| Event | Fungsi | Isi |
|---|---|---|
| `on_cancel` | `sales_esign.overrides.payment_entry.on_cancel` | Jika ada Payment Link dengan `payment_entry` = PE ini → link `Cancelled`, Sales Order `payment_status = Cancelled`, log |

Tidak ada custom field.

### 5.3 Mode of Payment

Tidak ada perubahan struktur. `after_install` membuat record **Online Payment** (Type: Bank) dengan default account = akun bank default Company (jika ada).

---

## 6. Role & Permission (Role Permission Manager)

**Tidak ada role baru.** Memakai role standar ERPNext: `System Manager`, `Sales Manager`, `Sales User`, `Accounts User`.

### 6.1 DocType baru

Permission DocType baru diatur di tab **Permission Rules** DocType (tersimpan di JSON DocType → ikut repo). Hasilnya sama dengan yang terlihat di **Role Permission Manager** (`/app/permission-manager`).

| DocType | Role | Level | Read | Write | Create | Delete | Submit | Report | Export | Print | Email |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Sales E-Sign Settings | System Manager | 0 | ✅ | ✅ | ✅ | | | | | ✅ | |
| | Sales Manager | 0 | ✅ | ✅ | | | | | | | |
| Sales Agreement | System Manager | 0 | ✅ | ✅ | ✅ | ✅ | | ✅ | ✅ | ✅ | ✅ |
| | Sales Manager | 0 | ✅ | ✅ | | | | ✅ | ✅ | ✅ | ✅ |
| | Sales User | 0 | ✅ | | | | | ✅ | | ✅ | ✅ |
| | Accounts User | 0 | ✅ | | | | | ✅ | | ✅ | |
| Payment Link | System Manager | 0 | ✅ | ✅ | ✅ | ✅ | | ✅ | ✅ | ✅ | ✅ |
| | Sales Manager | 0 | ✅ | ✅ | | | | ✅ | ✅ | ✅ | |
| | Sales User | 0 | ✅ | | | | | ✅ | | ✅ | |
| | Accounts User | 0 | ✅ | | | | | ✅ | ✅ | ✅ | |
| Payment Attempt | System Manager | 0 | ✅ | ✅ | ✅ | ✅ | | ✅ | ✅ | | |
| | Sales Manager | 0 | ✅ | | | | | ✅ | | | |
| | Accounts User | 0 | ✅ | | | | | ✅ | ✅ | | |
| Order Activity Log | System Manager | 0 | ✅ | | | ✅ | | ✅ | ✅ | | |
| | Sales Manager | 0 | ✅ | | | | | ✅ | | | |
| | Sales User | 0 | ✅ | | | | | ✅ | | | |
| | Accounts User | 0 | ✅ | | | | | ✅ | | | |

Catatan:

- **Create** sengaja tidak diberikan ke user bisnis → dokumen hanya dibuat oleh sistem (kode memakai `ignore_permissions=True`).
- **Write** Sales Manager dibutuhkan untuk aksi seperti cancel agreement; semua field tetap Read Only di form.
- **Guest** tidak diberi permission apa pun → customer hanya bisa mengakses data lewat halaman ber-token & custom API.

### 6.2 DocType existing

| DocType | Perubahan permission | Keterangan |
|---|---|---|
| Sales Order | Tidak ada | Sales User / Sales Manager sudah punya akses standar ERPNext |
| Payment Entry | Tidak ada | Payment Entry dibuat sistem dengan `ignore_permissions` |
| Mode of Payment | Tidak ada | |

> Jika nanti ada perubahan permission pada DocType existing lewat Role Permission Manager, Frappe menyimpannya sebagai **Custom DocPerm** (di database) → harus di-export sebagai fixtures (lihat §12.3).

### 6.3 Cara cek di Role Permission Manager

1. `/app/permission-manager`
2. Pilih Document Type = `Sales Agreement` (atau DocType lain) → pastikan sesuai tabel 6.1.

---

## 7. Notification

Dibuat di `/app/notification/new` dengan **Is Standard = ✅** dan **Module = Sales Esign** → otomatis tersimpan sebagai file di `apps/sales_esign/sales_esign/sales_esign/notification/`.

| # | Name / Subject | Document Type | Send Alert On | Value Changed | Condition | Receiver By Document Field | Channel |
|---|---|---|---|---|---|---|---|
| 1 | E-Sign Agreement Rejected | Sales Agreement | Value Change | `status` | `doc.status == "Rejected"` | `sales_person` | Email + Send System Notification |
| 2 | E-Sign Agreement Expired | Sales Agreement | Value Change | `status` | `doc.status == "Expired"` | `sales_person` | Email + Send System Notification |
| 3 | E-Sign Order Paid | Payment Link | Value Change | `status` | `doc.status == "Paid"` | `sales_person` | Email + Send System Notification |
| 4 | E-Sign Payment Link Expired | Payment Link | Value Change | `status` | `doc.status in ("Expired", "Cancelled")` | `sales_person` | Email + Send System Notification |
| 5 | E-Sign Payment Receipt | Payment Link | Value Change | `status` | `doc.status == "Paid"` | `customer_email` | Email |

> **Penting:** Notification "Value Change" hanya terpicu jika dokumen disimpan dengan `doc.save()`. Karena itu perubahan status **Sales Agreement & Payment Link** di kode memakai `doc.save(ignore_permissions=True)` (bukan `db_set`).

Email berisi **link tanda tangan / pembayaran** ke customer **tidak** memakai Notification; dikirim dari kode (`services/notification.py` + `templates/emails/`), karena token asli tidak disimpan di database.

---

## 8. Print Format

### 8.1 Konsep

Satu template Jinja dipakai untuk **3 kebutuhan**, sehingga dokumen yang dibaca customer sebelum tanda tangan **sama persis** dengan dokumen resmi yang dicetak / di-PDF-kan.

```mermaid
flowchart LR
    T["print_format_sales_agreement.html<br/>(satu-satunya sumber tampilan)"]
    T --> PF["Print Format 'Print Format Sales Agreement'<br/>(Desk: Print / PDF / Email)"]
    T --> WEB["Halaman /sign<br/>(embed di atas kotak tanda tangan)"]
    T --> PDF["PDF saat Signed<br/>(attach ke Sales Agreement & Sales Order,<br/>lampiran email link pembayaran)"]
```

**Kenapa halaman `/sign` & PDF tidak memakai `frappe.get_print()`?**
`get_print()` melewati halaman `printview` yang mengecek permission **Print**. Customer di `/sign` adalah **Guest**, sehingga akan ditolak. Karena itu template di-render langsung dengan `frappe.render_template()` (tanpa membuka permission Guest ke DocType), sedangkan Print Format di Desk membaca file template yang sama secara otomatis.

**Di mana template-nya?** Frappe otomatis membaca file `<nama_print_format>.html` di folder Print Format standar (`frappe/www/printview.py` → `get_print_format`), sehingga field **HTML** di UI dibiarkan **kosong**. File yang sama di-render oleh `/sign` dan PDF.

**Kenapa PDF dibekukan saat Signed?**
Template membaca item dari Sales Order secara *live*. Jika order berubah (agreement lama otomatis Cancelled), print agreement lama akan menampilkan item baru. PDF saat Signed menjadi **salinan permanen** isi yang benar-benar disetujui (didukung `document_hash`).

### 8.2 Pengaturan Print Format

Dibuat di `/app/print-format/new`:

| Properti | Nilai |
|---|---|
| Name | `Print Format Sales Agreement` |
| DocType | `Sales Agreement` |
| Module | `Sales Esign` |
| Standard | `Yes` (developer mode → tersimpan sebagai file) |
| Custom Format | ✅ |
| Print Format Type | `Jinja` |
| PDF Generator | `wkhtmltopdf` (terpasang: 0.12.6 with patched qt) |
| Disabled | ❌ |
| HTML | **Kosong**: Frappe membaca file `print_format/print_format_sales_agreement/print_format_sales_agreement.html` |

Lalu set sebagai default. Untuk DocType standar (bukan custom), Frappe **menolak** Default Print Format di form DocType (*"Standard DocType cannot have default print format, use Customize Form"*), jadi:

1. `/app/customize-form?doc_type=Sales Agreement` → **Default Print Format** = `Print Format Sales Agreement` → **Update**. Frappe membuat **Property Setter** (`Sales Agreement-main-default_print_format`).
2. `/app/property-setter` → buka Property Setter tersebut → **Module (for export)** = `Sales Esign` → Save.
3. `bench --site site.com export-fixtures --app sales_esign` → tersimpan di `sales_esign/fixtures/property_setter.json` (filter fixtures `Property Setter` module `Sales Esign` di `hooks.py`).

Hasil file:

```
apps/sales_esign/sales_esign/sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.json
apps/sales_esign/sales_esign/sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html
```

Isi `sales_agreement.json` (dibuat otomatis saat Save, contoh ringkas):

```json
{
 "doctype": "Print Format",
 "name": "Print Format Sales Agreement",
 "doc_type": "Sales Agreement",
 "module": "Sales Esign",
 "standard": "Yes",
 "custom_format": 1,
 "print_format_type": "Jinja",
 "pdf_generator": "wkhtmltopdf",
 "disabled": 0,
 "html": ""
}
```

### 8.3 Field tambahan di Sales Agreement

| # | Label | Fieldname | Type | Mandatory | Read Only | Keterangan |
|---|---|---|---|:-:|:-:|---|
| 21 | Signed PDF | `signed_pdf` | Attach | | ✅ | Diisi otomatis saat Signed; letakkan setelah `signature` |

### 8.4 Template — `sales_esign/sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html`

```html
{#- Loaded by Frappe for this Print Format and rendered directly for /sign and the signed PDF -#}
{%- set so = frappe.get_doc("Sales Order", doc.sales_order) -%}
{%- set money = frappe.utils.fmt_money -%}
<style>
  .agr { font-family: Arial, Helvetica, sans-serif; font-size: 12px; color: #222; }
  .agr h2 { font-size: 18px; margin: 0 0 4px; }
  .agr .muted { color: #666; }
  .agr table { width: 100%; border-collapse: collapse; }
  .agr .head td { padding: 3px 0; vertical-align: top; }
  .agr .head td.label { width: 22%; color: #666; }
  .agr .items { margin-top: 14px; }
  .agr .items th { background: #f4f4f4; text-align: left; }
  .agr .items th, .agr .items td { border-bottom: 1px solid #ddd; padding: 6px; }
  .agr .num { text-align: right; white-space: nowrap; }
  .agr .totals td { padding: 4px 6px; }
  .agr .totals .grand td { font-weight: bold; border-top: 2px solid #222; }
  .agr .terms { border: 1px solid #ddd; padding: 10px; margin-top: 6px; }
  .agr .sign { margin-top: 24px; width: 50%; }
  .agr .sign img { height: 80px; }
  .agr .sign .line { border-top: 1px solid #222; padding-top: 4px; }
  .agr .stamp { display: inline-block; padding: 2px 10px; border: 2px solid; border-radius: 4px; font-weight: bold; }
  .agr .stamp.signed { color: #1a7f37; }
  .agr .stamp.void { color: #b42318; }
  .agr .audit { margin-top: 6px; font-size: 10px; color: #666; word-break: break-all; }
</style>

<div class="agr">
  <h2>Perjanjian Pesanan</h2>
  <div class="muted">{{ so.company }}</div>

  <table class="head" style="margin-top: 12px">
    <tr>
      <td class="label">No. Perjanjian</td><td>{{ doc.name }}</td>
      <td class="label">No. Pesanan</td><td>{{ doc.sales_order }}</td>
    </tr>
    <tr>
      <td class="label">Pelanggan</td><td>{{ doc.customer_name | e }}</td>
      <td class="label">Tanggal Pesanan</td><td>{{ frappe.utils.formatdate(so.transaction_date) }}</td>
    </tr>
    <tr>
      <td class="label">Status</td>
      <td>
        {%- if doc.status == "Signed" -%}<span class="stamp signed">DITANDATANGANI</span>
        {%- elif doc.status in ("Rejected", "Cancelled", "Expired") -%}<span class="stamp void">{{ doc.status | upper }}</span>
        {%- else -%}{{ doc.status }}{%- endif -%}
      </td>
      <td class="label">Berlaku s/d</td><td>{{ frappe.utils.format_datetime(doc.expires_at) }}</td>
    </tr>
  </table>

  <table class="items">
    <thead>
      <tr><th>No</th><th>Item</th><th class="num">Qty</th><th class="num">Harga</th><th class="num">Jumlah</th></tr>
    </thead>
    <tbody>
      {%- for row in so.items %}
      <tr>
        <td>{{ row.idx }}</td>
        <td>{{ row.item_name | e }}</td>
        <td class="num">{{ frappe.utils.flt(row.qty) }} {{ row.uom }}</td>
        <td class="num">{{ money(row.rate, currency=so.currency) }}</td>
        <td class="num">{{ money(row.amount, currency=so.currency) }}</td>
      </tr>
      {%- endfor %}
    </tbody>
  </table>

  <table class="totals" style="width: 45%; margin-left: auto; margin-top: 8px">
    <tr><td>Total</td><td class="num">{{ money(so.total, currency=so.currency) }}</td></tr>
    {%- for tax in so.taxes %}
    <tr><td>{{ tax.description | e }}</td><td class="num">{{ money(tax.tax_amount, currency=so.currency) }}</td></tr>
    {%- endfor %}
    {%- if so.discount_amount %}
    <tr><td>Diskon</td><td class="num">- {{ money(so.discount_amount, currency=so.currency) }}</td></tr>
    {%- endif %}
    <tr class="grand"><td>Grand Total</td><td class="num">{{ money(doc.grand_total, currency=doc.currency) }}</td></tr>
  </table>

  <h4 style="margin-top: 18px">Syarat &amp; Ketentuan</h4>
  <div class="terms">{{ doc.terms }}</div>

  <div class="sign">
    {%- if doc.status == "Signed" and doc.signature %}
      <img src="{{ doc.signature }}" alt="Tanda tangan">
      <div class="line">{{ doc.signer_name | e }}</div>
      <div class="muted">Ditandatangani {{ frappe.utils.format_datetime(doc.signed_at) }}</div>
      <div class="audit">IP {{ doc.signer_ip }} · Hash {{ doc.document_hash }}</div>
    {%- elif doc.status == "Rejected" %}
      <div class="muted">Ditolak {{ frappe.utils.format_datetime(doc.rejected_at) }}: {{ doc.rejection_reason | e }}</div>
    {%- else %}
      <div style="height: 80px"></div>
      <div class="line">{{ doc.customer_name | e }}</div>
      <div class="muted">(Belum ditandatangani)</div>
    {%- endif %}
  </div>
</div>
```

> Data dari customer (`signer_name`, `rejection_reason`) & nama item di-escape dengan `| e`. `terms` adalah HTML dari Settings / Sales Order (input internal), jadi ditampilkan apa adanya.

### 8.5 Helper — `sales_esign/utils/agreement_document.py`

```python
import frappe
from frappe.utils.pdf import get_pdf

TEMPLATE = "sales_esign/sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html"


def render_agreement_html(agreement) -> str:
	"""HTML perjanjian untuk halaman /sign dan PDF (tanpa cek permission Print)."""
	return frappe.render_template(TEMPLATE, {"doc": agreement})


def build_agreement_pdf(agreement) -> bytes:
	body = render_agreement_html(agreement)
	html = f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>{body}</body></html>"
	return get_pdf(html)


def attach_signed_pdf(agreement) -> bytes:
	"""Bekukan perjanjian yang sudah Signed menjadi PDF dan attach ke Sales Agreement & Sales Order."""
	pdf = build_agreement_pdf(agreement)
	file_name = f"{agreement.name}-signed.pdf"

	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"content": pdf,
			"is_private": 1,
			"attached_to_doctype": "Sales Agreement",
			"attached_to_name": agreement.name,
			"attached_to_field": "signed_pdf",
		}
	).insert(ignore_permissions=True)

	# file yang sama ikut muncul di sidebar Attachments Sales Order
	frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"file_url": file.file_url,
			"is_private": 1,
			"attached_to_doctype": "Sales Order",
			"attached_to_name": agreement.sales_order,
		}
	).insert(ignore_permissions=True)

	agreement.db_set("signed_pdf", file.file_url)
	return pdf
```

### 8.6 Integrasi di halaman `/sign`

`sales_esign/www/sign.py`

```python
import frappe

from sales_esign.services import agreement as agreement_service
from sales_esign.utils.agreement_document import render_agreement_html

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.show_sidebar = False
	context.token = frappe.form_dict.get("token") or ""

	result = agreement_service.load_for_page(context.token)  # validasi token/expiry, tandai Viewed
	context.error = result.error
	context.agreement = result.agreement

	if result.agreement:
		context.agreement_html = render_agreement_html(result.agreement)
		context.can_sign = result.agreement.status in ("Pending", "Viewed")

	# request GET tidak di-commit otomatis oleh Frappe → commit perubahan status Viewed
	frappe.db.commit()
	return context
```

`sales_esign/www/sign.html` (bagian yang meng-embed Print Format + jSignature)

```html
{% extends "templates/web.html" %}

{% block title %}Perjanjian Pesanan{% endblock %}

{% block page_content %}
{% if error %}
  <div class="alert alert-warning">{{ error }}</div>
{% else %}
  <div class="agreement-doc border rounded p-4 mb-4">{{ agreement_html }}</div>

  {% if can_sign %}
  <form id="sign-form" class="border rounded p-4">
    <div class="form-group">
      <label>Nama Lengkap</label>
      <input id="signer-name" class="form-control" maxlength="140" required>
    </div>
    <div class="form-group">
      <label>Tanda Tangan</label>
      <div id="signature" class="border rounded"></div>
      <button type="button" id="clear-signature" class="btn btn-sm btn-default mt-2">Hapus</button>
    </div>
    <div class="form-check mb-3">
      <input id="agree-terms" type="checkbox" class="form-check-input">
      <label for="agree-terms" class="form-check-label">Saya telah membaca dan menyetujui syarat &amp; ketentuan</label>
    </div>
    <button type="button" id="btn-reject" class="btn btn-default">Tolak</button>
    <button type="submit" id="btn-sign" class="btn btn-primary">Tanda Tangani</button>
  </form>
  {% endif %}

  <button type="button" class="btn btn-default mt-3" onclick="window.print()">Cetak / Simpan PDF</button>
{% endif %}
{% endblock %}

{% block script %}
<script src="/assets/frappe/js/lib/jSignature.min.js"></script>
<script>
frappe.ready(() => {
  const token = {{ token | tojson }};
  const $pad = $("#signature");
  if (!$pad.length) return;

  $pad.jSignature({ height: 160, width: "100%" });
  $("#clear-signature").on("click", () => $pad.jSignature("reset"));

  $("#sign-form").on("submit", (e) => {
    e.preventDefault();
    if (!$pad.jSignature("getData", "native").length) {
      frappe.msgprint("Tanda tangan wajib diisi.");
      return;
    }
    const [mime, data] = $pad.jSignature("getData", "image");   // ["image/png;base64", "..."]
    $("#btn-sign").prop("disabled", true);
    frappe.call({
      method: "sales_esign.api.public.sign_agreement",
      args: {
        token,
        signer_name: $("#signer-name").val(),
        signature: `data:${mime},${data}`,
        agree_terms: $("#agree-terms").is(":checked") ? 1 : 0,
      },
      callback: (r) => { window.location.href = r.message.payment_url; },
      always: () => $("#btn-sign").prop("disabled", false),
    });
  });

  $("#btn-reject").on("click", () => {
    const reason = window.prompt("Alasan penolakan:");
    if (!reason) return;
    frappe.call({
      method: "sales_esign.api.public.reject_agreement",
      args: { token, reason },
      callback: () => window.location.reload(),
    });
  });
});
</script>
{% endblock %}
```

### 8.7 Integrasi saat tanda tangan & email

`sales_esign/services/agreement.py` (potongan `sign()`)

```python
from sales_esign.services import notification, payment
from sales_esign.utils.agreement_document import attach_signed_pdf


def sign(agreement, signer_name, signature, ip, user_agent):
	agreement.mark_signed(signer_name, signature, ip=ip, user_agent=user_agent)  # status Signed + doc.save()
	pdf = attach_signed_pdf(agreement)                                           # bekukan PDF
	link, raw_token = payment.create_payment_link(agreement)
	notification.send_payment_request(link, raw_token, agreement_pdf=pdf)        # PDF jadi lampiran email
	return link, raw_token
```

`sales_esign/services/notification.py` (potongan)

```python
def send_payment_request(link, raw_token, agreement_pdf=None):
	attachments = []
	if agreement_pdf:
		attachments.append({"fname": f"{link.sales_agreement}.pdf", "fcontent": agreement_pdf})

	frappe.sendmail(
		recipients=[link.customer_email],
		subject=_("Pembayaran Pesanan {0}").format(link.sales_order),
		template="payment_request",
		args={"link": link, "url": payment_url(raw_token)},
		attachments=attachments,
		reference_doctype="Payment Link",
		reference_name=link.name,
	)
```

### 8.8 Daftar integrasi Print Format

| # | Dipakai di | Cara | File | Commit |
|---|---|---|---|---|
| 1 | Desk → Sales Agreement → **Print** / PDF / Email | Print Format default DocType | `print_format/print_format_sales_agreement/print_format_sales_agreement.json` | #6 |
| 2 | Halaman customer `/sign` (sebelum & sesudah tanda tangan) | `render_agreement_html()` di `get_context` | `www/sign.py`, `www/sign.html` | #6 |
| 3 | Tombol **Cetak / Simpan PDF** di `/sign` | `window.print()` browser | `www/sign.html` | #6 |
| 4 | PDF beku saat Signed → attach ke **Sales Agreement** (`signed_pdf`) | `attach_signed_pdf()` | `utils/agreement_document.py`, `services/agreement.py` | #6 |
| 5 | PDF yang sama ter-attach di **Sales Order** (sidebar Attachments) | `attach_signed_pdf()` | `utils/agreement_document.py` | #6 |
| 6 | Lampiran email **link pembayaran** | `send_payment_request(..., agreement_pdf=pdf)` | `services/notification.py` | #7 |

### 8.9 Cek hasil

Cek template tanpa browser:

```bash
bench --site site.com console
```

```python
from sales_esign.utils.agreement_document import render_agreement_html, build_agreement_pdf
doc = frappe.get_doc("Sales Agreement", "AGR-2026-00001")
print(render_agreement_html(doc)[:500])
open("/tmp/agr.pdf", "wb").write(build_agreement_pdf(doc))   # buka /tmp/agr.pdf
```

Di Desk: buka Sales Agreement → **Print** → pilih *Print Format Sales Agreement* → **PDF**.

---

## 9. Workspace & Number Card

### 9.1 Number Card

Dibuat di `/app/number-card/new`, **Is Standard = ✅**, **Module = Sales Esign**.

| Name | Document Type | Function | Filters |
|---|---|---|---|
| Awaiting Signature | Sales Agreement | Count | `status` in (`Pending`, `Viewed`) |
| Awaiting Payment | Payment Link | Count | `status` = `Unpaid` |
| Paid This Month | Payment Link | Count | `status` = `Paid`, `paid_at` Timespan *this month* |
| Rejected or Expired | Sales Agreement | Count | `status` in (`Rejected`, `Expired`) |

### 9.2 Workspace "Sales E-Sign"

`/app/workspace` → **New** → Title `Sales E-Sign`, Module `Sales Esign`, Public ✅.

| Blok | Isi |
|---|---|
| Number Card | 4 kartu di atas |
| Shortcut | Sales Order, Sales Agreement, Payment Link |
| Card "Transactions" | Sales Order, Sales Agreement, Payment Link, Payment Attempt |
| Card "Monitoring" | Order Activity Log |
| Card "Settings" | Sales E-Sign Settings, Notification |

Save → tersimpan di `apps/sales_esign/sales_esign/sales_esign/workspace/sales_e_sign/`.

---

## 10. API

### 10.1 Apakah perlu custom API?

Prinsip: **pakai REST API standar Frappe (`/api/resource`) jika cukup; custom API hanya jika tidak bisa / tidak aman memakai REST standar.**

| Kebutuhan | Pakai | Alasan |
|---|---|---|
| Sales Rep melihat daftar / detail Sales Agreement, Payment Link, Payment Attempt, Activity Log | **REST standar** `/api/resource/...` | CRUD read biasa, permission role sudah mengatur |
| Sales Manager membaca / mengubah Settings | **REST standar** `/api/resource/Sales E-Sign Settings/Sales E-Sign Settings` | Single DocType biasa |
| Status pesanan | **REST standar** `/api/resource/Sales Order/<name>` (field `agreement_status`, `payment_status`) | Field custom ikut ter-expose |
| Halaman customer menampilkan perjanjian & tagihan | **Tidak pakai API** — dirender server-side oleh `www/*.py` (`get_context`) | Lebih aman (data tidak perlu di-expose sebagai endpoint JSON) dan lebih sederhana |
| Customer tanda tangan / tolak / mulai bayar | **Custom API (guest)** | Customer tidak login (Guest). Jika Guest diberi permission di `/api/resource`, **semua** data agreement bisa dibaca orang lain. Perlu cari dokumen lewat hash token, validasi status, row lock, dan mengubah beberapa dokumen dalam satu transaksi |
| Webhook payment gateway | **Custom API (guest)** | Perlu baca raw body untuk verifikasi HMAC & idempotency — tidak bisa lewat REST standar |
| Resend / copy link | **Custom API (login)** | Membuat token baru (token asli hanya ada saat dibuat), mengirim email, menulis log — bukan sekadar update field |

Kesimpulan: **7 custom API**, sisanya REST standar.

### 10.2 Custom API

Format panggilan: `POST /api/method/<path>` dengan body JSON. Error → HTTP 4xx dengan `exc_type` (lihat dokumen Technical Design §13.1).

| # | Endpoint | File | Auth | Rate limit | Parameter | Respons sukses | Commit |
|---|---|---|---|---|---|---|---|
| 1 | `sales_esign.api.public.sign_agreement` | `api/public.py` | Guest + token | 20/menit | `token`, `signer_name`, `signature` (data URL PNG), `agree_terms` | `agreement`, `status`, `signed_at`, `payment_url` | #6 |
| 2 | `sales_esign.api.public.reject_agreement` | `api/public.py` | Guest + token | 20/menit | `token`, `reason` | `agreement`, `status` | #6 |
| 3 | `sales_esign.api.public.initiate_payment` | `api/public.py` | Guest + token | 20/menit | `token` | `payment_attempt`, `gateway_reference`, `redirect_url` | #7 |
| 4 | `sales_esign.api.gateway.simulate_result` | `api/gateway.py` | Guest + reference | 20/menit | `gateway_reference`, `result` (`success`/`failed`) | `status`, `return_url` | #7 |
| 5 | `sales_esign.api.gateway.webhook` | `api/gateway.py` | Header `X-Signature` (HMAC-SHA256) | — | `gateway_reference`, `status`, `amount`, `currency`, `paid_at`, `failure_reason` | `result` (`processed` / `already_processed`), `payment_entry` | #7, #8 |
| 6 | `sales_esign.api.internal.resend_signing_link` | `api/internal.py` | Login (Sales User / Sales Manager) | — | `sales_order`, `send_email` (default 1; 0 = copy link) | `url`, `sent_to`, `expires_at` | #10 |
| 7 | `sales_esign.api.internal.resend_payment_link` | `api/internal.py` | Login (Sales User / Sales Manager) | — | `sales_order`, `send_email` | `url`, `sent_to`, `expires_at` | #10 |

### 10.3 REST API standar yang dipakai

| Method | Endpoint | Dipakai untuk |
|---|---|---|
| GET | `/api/resource/Sales Order/<name>` | Status pesanan (`agreement_status`, `payment_status`, `sales_agreement`, `payment_link`) |
| GET | `/api/resource/Sales Agreement?filters=[["sales_order","=","<SO>"]]&fields=["name","status","signed_at"]` | Riwayat perjanjian per pesanan |
| GET | `/api/resource/Payment Link?filters=[["sales_order","=","<SO>"]]&fields=["*"]` | Riwayat link pembayaran |
| GET | `/api/resource/Payment Attempt?filters=[["payment_link","=","<PL>"]]` | Riwayat percobaan bayar |
| GET | `/api/resource/Order Activity Log?filters=[["sales_order","=","<SO>"]]&order_by=creation asc` | Timeline aktivitas (dipakai tombol *View Activity Log*) |
| GET / PUT | `/api/resource/Sales E-Sign Settings/Sales E-Sign Settings` | Baca / ubah pengaturan |

Write (POST/PUT/DELETE) ke Sales Agreement, Payment Link, Payment Attempt, Activity Log otomatis ditolak oleh permission (tidak ada role dengan Create, dan field Read Only).

### 10.4 Halaman web (bukan API, tapi endpoint publik)

| URL | File | Isi | Commit |
|---|---|---|---|
| `/sign?token=` | `www/sign.html`, `www/sign.py` | Render perjanjian (server-side), form tanda tangan → panggil API #1 / #2 | #6 |
| `/pay?token=` | `www/pay/index.html`, `www/pay/index.py` | Render tagihan & status → panggil API #3 | #7 |
| `/pay/gateway?ref=` | `www/pay/gateway.html`, `www/pay/gateway.py` | Halaman simulasi gateway → panggil API #4 | #7 |

---

## 11. Daftar Script

Semua logic ditulis sebagai **file di app** (bukan DocType *Server Script* / *Client Script* di database), karena:

- otomatis ikut repo & ter-install di site lain tanpa fixtures tambahan;
- Server Script berjalan di sandbox terbatas (tidak bisa `hashlib`, `hmac`, row lock, import modul) yang dibutuhkan untuk token, hash, dan webhook;
- bisa diberi unit test.

### 11.1 Server-side (Python)

| # | File (di `apps/sales_esign/sales_esign/`) | Jenis | Isi | Commit |
|---|---|---|---|---|
| 1 | `hooks.py` | Config | `doc_events`, `doctype_js`, `scheduler_events`, `fixtures`, `after_install` | #4, #5, #10 |
| 2 | `install.py` | Install hook | `after_install`: default Settings, `webhook_secret`, Mode of Payment "Online Payment" | #2 |
| 3 | `exceptions.py` | Util | `InvalidTokenError` (404), `LinkExpiredError` (410), `InvalidStateError` (409), `InvalidSignatureError` (401) | #5 |
| 4 | `utils/tokens.py` | Util | `generate_token()`, `hash_token()` | #5 |
| 5 | `utils/hashing.py` | Util | `compute_document_hash(sales_order, terms)` | #5 |
| 6 | `utils/activity.py` | Util | `log_event(...)` → Order Activity Log + comment di timeline SO | #5 |
| 7 | `sales_esign/doctype/sales_e_sign_settings/sales_e_sign_settings.py` | Controller | Validasi angka > 0; helper `get_settings()` | #2 |
| 8 | `sales_esign/doctype/sales_agreement/sales_agreement.py` | Controller | `assert_signable()`, `mark_viewed()`, `mark_signed()`, `mark_rejected()`, `mark_cancelled()`, `mark_expired()`, validasi transisi status | #3, #6 |
| 9 | `sales_esign/doctype/payment_link/payment_link.py` | Controller | `assert_payable()`, `mark_paid()`, `register_failure()`, `mark_cancelled()`, `mark_expired()` | #3, #7 |
| 10 | `sales_esign/doctype/payment_attempt/payment_attempt.py` | Controller | `mark_success()`, `mark_failed()` | #3, #7 |
| 11 | `sales_esign/doctype/order_activity_log/order_activity_log.py` | Controller | (kosong / default) | #3 |
| 12 | `overrides/sales_order.py` | doc_events | `before_submit`, `on_submit`, `before_update_after_submit`, `on_update_after_submit`, `before_cancel`, `on_cancel` | #5, #9 |
| 13 | `overrides/payment_entry.py` | doc_events | `on_cancel` | #9 |
| 14 | `services/agreement.py` | Service | `create_agreement()`, `sign()`, `reject()`, `supersede()`, `cancel_for_order()`, `resend()` | #5, #6, #9, #10 |
| 15 | `services/payment.py` | Service | `create_payment_link()`, `initiate()`, `process_webhook()`, `create_payment_entry()`, `resend()` | #7, #8, #10 |
| 16 | `services/notification.py` | Service | `send_signing_request()`, `send_payment_request()` (`frappe.sendmail`) | #5, #7 |
| 17 | `gateways/base.py` | Adapter | Interface `PaymentGateway` | #7 |
| 18 | `gateways/simulated.py` | Adapter | `SimulatedGateway`: `create_charge()`, `sign_payload()`, `verify_webhook()` | #7 |
| 19 | `api/public.py` | API | API #1–#3 | #6, #7 |
| 20 | `api/gateway.py` | API | API #4–#5 | #7 |
| 21 | `api/internal.py` | API | API #6–#7 | #10 |
| 22 | `tasks.py` | Scheduler | `expire_agreements()`, `expire_payment_links()`, `timeout_pending_attempts()` | #10 |
| 23 | `www/sign.py` | Web page controller | `get_context()`: cari agreement by token, tandai Viewed, siapkan data | #6 |
| 24 | `www/pay/index.py` | Web page controller | `get_context()`: data tagihan & attempt terakhir | #7 |
| 25 | `www/pay/gateway.py` | Web page controller | `get_context()`: data attempt simulasi | #7 |
| 26 | `demo.py` | Script | `create_demo_data()`: customer + contact email, item, sales order draft | #14 |
| 27 | `utils/agreement_document.py` | Util | `render_agreement_html()`, `build_agreement_pdf()`, `attach_signed_pdf()` | #6 |

### 11.2 Client-side (JavaScript) & template

| # | File | Jenis | Isi | Commit |
|---|---|---|---|---|
| 1 | `public/js/sales_order.js` | Client script (`doctype_js` Sales Order) | Tombol E-Sign, headline status | #10 |
| 2 | `sales_esign/doctype/sales_agreement/sales_agreement.js` | Form script | Indikator status, tombol *Open Sales Order* | #3 |
| 3 | `sales_esign/doctype/sales_agreement/sales_agreement_list.js` | List script | Warna indikator status | #3 |
| 4 | `sales_esign/doctype/payment_link/payment_link.js` | Form script | Indikator status, tombol *View Attempts* | #3 |
| 5 | `sales_esign/doctype/payment_link/payment_link_list.js` | List script | Warna indikator status | #3 |
| 6 | `www/sign.html` | Jinja page + JS inline | Embed Print Format perjanjian, jSignature (`/assets/frappe/js/lib/jSignature.min.js`), submit ke API | #6 |
| 6a | `sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html` | Template Jinja | Isi Print Format (dibaca otomatis oleh Desk; di-render `/sign` & PDF) | #6 |
| 6b | `sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.json` | Print Format | Print Format "Print Format Sales Agreement" (Standard) | #6 |
| 7 | `www/pay/index.html` | Jinja page + JS inline | Tampilan tagihan, tombol bayar | #7 |
| 8 | `www/pay/gateway.html` | Jinja page + JS inline | Tombol simulasi berhasil / gagal | #7 |
| 9 | `templates/emails/signing_request.html` | Email template | Email link tanda tangan | #5 |
| 10 | `templates/emails/payment_request.html` | Email template | Email link pembayaran | #7 |

### 11.3 Test

| # | File | Isi | Commit |
|---|---|---|---|
| 1 | `sales_esign/doctype/sales_agreement/test_sales_agreement.py` | Submit SO → agreement, sign, reject, double sign, expired, token salah | #13 |
| 2 | `sales_esign/doctype/payment_link/test_payment_link.py` | Initiate, webhook sukses/gagal, idempotency, HMAC salah, amount mismatch, max attempt | #13 |
| 3 | `tests/test_order_changes.py` | Update Items setelah sign, cancel SO sebelum/sesudah bayar | #13 |

---

## 12. Menjaga Sinkron Repo ↔ Database

### 12.1 Konsep

| Jenis | Sumber kebenaran | Masuk ke repo lewat | Masuk ke DB site lewat |
|---|---|---|---|
| DocType baru (field, permission, settings) | **File JSON** di app | Otomatis saat Save (developer mode) | `bench migrate` |
| Notification / Print Format / Workspace / Number Card (Standard) | **File JSON** di app | Otomatis saat Save (developer mode) | `bench migrate` |
| Custom Field / Property Setter / Custom DocPerm pada DocType existing | **Database** | `bench export-fixtures` | `bench migrate` / `install-app` (import fixtures) |
| Python / JS / HTML | **File** di app | git | langsung (JS/CSS: `bench build`) |
| Data transaksi & master (Customer, Item, SO, Settings values) | **Database** | ❌ tidak masuk repo | — (dibuat oleh `after_install` / `demo.py`) |

### 12.2 Alur kerja setiap membuat / mengubah DocType

```
1. Pastikan developer_mode = 1
2. Buat / ubah DocType di UI (Module = Sales Esign, Custom? = tidak)
3. Save                    → file JSON di apps/sales_esign/.../doctype/<nama>/ ter-update
4. cd apps/sales_esign
   git status              → pastikan file JSON berubah
   git diff                → cek perubahannya
5. git add -A && git commit -m "feat: ..." && git push
```

Kebalikannya — kalau mengubah file JSON langsung di editor / setelah `git pull`:

```bash
bench --site site.com migrate
```

> Untuk **DocType**, Frappe v15 mendeteksi perubahan JSON lewat hash isi file, jadi `migrate` cukup.
> Untuk JSON **selain DocType** (Notification, Workspace, Number Card) yang diedit manual, Frappe membandingkan field `modified` — naikkan nilai `modified` di file, atau paksa reload:
> ```bash
> bench --site site.com reload-doc sales_esign notification "E-Sign Order Paid"
> ```
> Paksa reload satu DocType:
> ```bash
> bench --site site.com reload-doctype "Sales Agreement"
> ```

### 12.3 Custom Field, Property Setter & Custom DocPerm (fixtures)

Perubahan pada DocType **existing** (Sales Order) tersimpan di database, jadi harus di-export.

1. Set **Module (for export)** = `Sales Esign` pada setiap Custom Field (dan Property Setter jika ada).
2. `hooks.py`:

   ```python
   fixtures = [
       {"dt": "Custom Field", "filters": [["module", "=", "Sales Esign"]]},
       {"dt": "Property Setter", "filters": [["module", "=", "Sales Esign"]]},
   ]
   ```

   Jika ada perubahan permission DocType existing lewat Role Permission Manager, tambahkan:

   ```python
   {"dt": "Custom DocPerm", "filters": [["parent", "in", ["Sales Order"]]]},
   ```

3. Export & commit:

   ```bash
   bench --site site.com export-fixtures --app sales_esign
   cd apps/sales_esign && git add sales_esign/fixtures && git commit -m "..."
   ```

4. Di site lain: `install-app` / `migrate` otomatis meng-import fixtures.

### 12.4 Aturan agar tidak "out of sync"

| ✅ Lakukan | ❌ Hindari |
|---|---|
| Developer mode aktif saat development | Membuat DocType dengan **Custom?** dicentang |
| Selalu pilih Module `Sales Esign` | Mengubah DocType milik ERPNext lewat *Edit DocType* (akan menimpa file ERPNext) — pakai Customize Form |
| `export-fixtures` setiap ubah Customize Form | Membuat Server Script / Client Script di UI untuk logic utama |
| `bench migrate` setiap `git pull` / ubah JSON manual | Rename DocType / fieldname setelah ada data tanpa patch |
| `git status` sebelum commit untuk memastikan file JSON ikut | Commit folder `sites/` atau seluruh bench |

### 12.5 Cek cepat apakah sudah sinkron

```bash
cd ~/Documents/frappe-projects/frappe-bench
bench --site site.com migrate                       # tanpa error
bench --site site.com export-fixtures --app sales_esign
cd apps/sales_esign && git status                   # bersih = repo & DB sinkron
```

---

## 13. Data Master

Tidak masuk repo. Dibuat manual atau otomatis.

| Data | Otomatis oleh | Manual |
|---|---|---|
| Sales E-Sign Settings (default) | `after_install` | `/app/sales-e-sign-settings` |
| Mode of Payment "Online Payment" | `after_install` | `/app/mode-of-payment/new` → Type Bank, Accounts: Company = PT. Personal Project, Default Account = akun Bank |
| Akun Bank | — | `/app/account/new` → Parent `Bank Accounts - <abbr>`, Account Type `Bank` |
| Customer + Contact (email) | `demo.py` | `/app/customer/new` → Primary Contact dengan email |
| Item | `demo.py` | `/app/item/new` (mis. `WP-ICON` Rp 5.000.000, `AP-STORM` Rp 3.500.000) |
| User Sales Rep | `demo.py` | `/app/user/new` → role `Sales User` |

```bash
bench --site site.com execute sales_esign.demo.create_demo_data
```

Email di development dilihat di `/app/email-queue`.

---

## 14. Rencana Commit

Dijalankan di `apps/sales_esign`, dipush setiap selesai satu commit.

| # | Commit message | File utama |
|---|---|---|
| 0 | `feat: Initialize App` | (otomatis `bench new-app`) |
| 1 | `docs: add functional spec, technical design and setup guide` | `docs/` |
| 2 | `feat: add Sales E-Sign Settings and install defaults` | doctype `sales_e_sign_settings/`, `install.py`, `hooks.py` (after_install) |
| 3 | `feat: add Sales Agreement, Payment Link, Payment Attempt and Order Activity Log doctypes` | 4 folder doctype + form/list JS |
| 4 | `feat: add e-sign and payment status fields to Sales Order` | `fixtures/custom_field.json`, `hooks.py` (fixtures) |
| 5 | `feat: create sales agreement and send signing link on Sales Order submit` | `overrides/sales_order.py`, `services/agreement.py`, `services/notification.py`, `utils/*`, `exceptions.py`, `templates/emails/signing_request.html` |
| 6 | `feat: add customer signing page and agreement print format` | `www/sign.*`, `api/public.py` (sign, reject), `print_format/print_format_sales_agreement/`, `utils/agreement_document.py` |
| 7 | `feat: add payment link and simulated payment gateway` | `services/payment.py`, `gateways/*`, `api/gateway.py`, `api/public.py` (initiate), `www/pay/*`, `templates/emails/payment_request.html` |
| 8 | `feat: create Payment Entry on successful payment` | `services/payment.py` (create_payment_entry) |
| 9 | `feat: handle Sales Order changes, cancellation and Payment Entry cancel` | `overrides/sales_order.py`, `overrides/payment_entry.py` |
| 10 | `feat: add expiry scheduler and resend actions` | `tasks.py`, `api/internal.py`, `public/js/sales_order.js`, `hooks.py` |
| 11 | `feat: add notifications for sales rep and payment receipt` | `notification/*` |
| 12 | `feat: add Sales E-Sign workspace and number cards` | `workspace/*`, `number_card/*` |
| 13 | `test: add agreement, payment and order change tests` | `test_*.py` |
| 14 | `feat: add demo data script` | `demo.py` |
| 15 | `docs: update README with installation and demo steps` | `README.md` |

```bash
cd ~/Documents/frappe-projects/frappe-bench/apps/sales_esign
git add -A
git commit -m "<message>"
git push
```

---

## 15. Command Harian

| Kebutuhan | Command (dari `frappe-bench`) |
|---|---|
| Jalankan server | `bench start` |
| Setelah ubah JSON / hooks / fixtures / `git pull` | `bench --site site.com migrate` |
| Setelah ubah JS/CSS di `public/` | `bench build --app sales_esign` |
| Setelah ubah `hooks.py` | `bench --site site.com clear-cache` + restart `bench start` |
| Export custom field | `bench --site site.com export-fixtures --app sales_esign` |
| Console Python | `bench --site site.com console` |
| Jalankan job scheduler manual | `bench --site site.com execute sales_esign.tasks.expire_agreements` |
| Aktifkan & jalankan test | `bench --site site.com set-config allow_tests true` lalu `bench --site site.com run-tests --app sales_esign` |
| Lihat error | `/app/error-log` atau `tail -f logs/web.error.log` |

---

## 16. Cara Install untuk Penguji

```bash
cd frappe-bench
bench get-app https://github.com/<username>/sales_esign
bench --site <site> install-app sales_esign
bench --site <site> migrate
bench --site <site> execute sales_esign.demo.create_demo_data   # opsional
bench start
```

Demo:

1. Buka Sales Order demo → **Submit**.
2. **E-Sign → Copy Signing Link** → buka di jendela incognito → tanda tangan.
3. Klik **Lanjut ke Pembayaran** → **Bayar Sekarang** → *Simulasikan Gagal* → coba lagi → *Simulasikan Berhasil*.
4. Kembali ke Sales Order → status **Paid**, buka Payment Entry & Activity Log.

---

## 17. Troubleshooting

| Masalah | Penyebab | Solusi |
|---|---|---|
| DocType baru tidak muncul di folder app | Developer mode belum aktif / "Custom?" dicentang | Aktifkan developer mode, buat ulang tanpa centang Custom |
| `git status` tidak menunjukkan perubahan setelah Save DocType | Module salah / developer mode off | Cek Module = Sales Esign; `bench set-config -g developer_mode 1` |
| Perubahan JSON dari repo tidak muncul di UI | Belum migrate | `bench --site site.com migrate` / `reload-doctype` |
| Custom field hilang di site lain | Belum export fixtures | `export-fixtures` + commit `fixtures/` |
| Perubahan `hooks.py` tidak berefek | Cache | `clear-cache` + restart `bench start` |
| Perubahan JS tidak berefek | Asset belum di-build | `bench build --app sales_esign`, hard refresh (Cmd+Shift+R) |
| Notification tidak terkirim | Status diubah dengan `db_set` | Ubah status lewat `doc.save()` |
| Payment Entry gagal dibuat | Mode of Payment belum punya akun untuk Company | Lengkapi Mode of Payment Accounts |
| Email tidak terkirim | Belum ada Email Account (normal di dev) | Lihat isi di `/app/email-queue` |
| Scheduler tidak jalan | Nonaktif | `bench --site site.com enable-scheduler` |
| `site.com:8000` tidak bisa dibuka | HSTS preload domain asli | Pakai `http://site.localhost:8000` |
