# Functional & Technical Specification
# Sales Order, E-Signature & Payment Management (`sales_esign`)

| | |
|---|---|
| **Dokumen** | Functional Specification Document (FSD) + Technical Design |
| **Aplikasi** | `sales_esign` — custom Frappe app, terintegrasi dengan ERPNext |
| **Versi dokumen** | 1.0 |
| **Tanggal** | 7 Desember 2026 |
| **Konteks** | Technical Test — Full Stack Programmer, Coway Indonesia |
| **Status** | Draft untuk implementasi |

---

## Daftar Isi

1. [Ringkasan](#1-ringkasan)
2. [Pemahaman Kebutuhan Bisnis](#2-pemahaman-kebutuhan-bisnis)
3. [Ruang Lingkup](#3-ruang-lingkup)
4. [Aktor & Hak Akses](#4-aktor--hak-akses)
5. [Proses Bisnis (Business Process)](#5-proses-bisnis-business-process)
6. [Status & State Machine](#6-status--state-machine)
7. [Functional Requirements](#7-functional-requirements)
8. [Business Rules & Validasi](#8-business-rules--validasi)
9. [Exception Handling & Edge Cases](#9-exception-handling--edge-cases)
10. [Integrasi dengan ERPNext](#10-integrasi-dengan-erpnext)
11. [Database Schema](#11-database-schema)
12. [Relasi Database (ERD)](#12-relasi-database-erd)
13. [API Specification](#13-api-specification)
14. [Halaman / UI](#14-halaman--ui)
15. [Notifikasi Email](#15-notifikasi-email)
16. [Tech Stack](#16-tech-stack)
17. [Third Party & Simulasi](#17-third-party--simulasi)
18. [Keamanan](#18-keamanan)
19. [Struktur Kode Aplikasi](#19-struktur-kode-aplikasi)
20. [Testing & Skenario Uji](#20-testing--skenario-uji)
21. [Instalasi & Demo](#21-instalasi--demo)
22. [Asumsi](#22-asumsi)
23. [Pengembangan Selanjutnya](#23-pengembangan-selanjutnya)
24. [Glosarium](#24-glosarium)

---

## 1. Ringkasan

Perusahaan membutuhkan aplikasi terpusat yang terintegrasi dengan ERPNext untuk mengelola siklus pesanan pelanggan dari awal sampai lunas:

1. **Sales Order** — Sales Representative membuat dan mengelola pesanan atas nama pelanggan.
2. **E-Signature** — Pelanggan meninjau dan menandatangani perjanjian (agreement) secara elektronik.
3. **Payment** — Setelah agreement ditandatangani, pelanggan menerima link pembayaran dan membayar pesanan.

Solusi dibangun sebagai **custom Frappe app (`sales_esign`)** di atas ERPNext v15. Prinsip desain utama:

> **Gunakan doctype standar ERPNext untuk data master & akuntansi (Customer, Item, Sales Order, Payment Entry), dan tambahkan doctype baru hanya untuk proses yang belum ada di ERPNext (agreement, tanda tangan, link pembayaran, jejak audit).**

Dengan begitu data tetap konsisten (satu sumber kebenaran), laporan dan akuntansi ERPNext tetap berjalan normal, dan aplikasi tidak menduplikasi fungsi yang sudah ada.

---

## 2. Pemahaman Kebutuhan Bisnis

| Kebutuhan dari soal | Interpretasi |
|---|---|
| "Sales Representatives create and manage customer orders on behalf of customers" | Pelanggan **tidak** login ke ERP. Sales Rep (user internal) yang membuat Sales Order di ERPNext. |
| "Customers can review and electronically sign their agreements" | Pelanggan menerima **link unik** (tanpa login) untuk melihat ringkasan order + syarat & ketentuan, lalu **menandatangani** atau **menolak**. |
| "After completing the electronic signature process, customers can receive a payment link" | Pembayaran **hanya bisa** dilakukan setelah agreement berstatus **Signed**. Link pembayaran dibuat & dikirim **otomatis** setelah tanda tangan. |
| "Proceed with payment for their orders" | Pembayaran disimulasikan, tetapi hasilnya dicatat sebagai **Payment Entry** resmi di ERPNext (masuk ke akuntansi). |
| "Properly recorded, monitored, and maintained" | Setiap perubahan status tercatat (audit log), status terlihat langsung di Sales Order, dan ada dashboard/list untuk monitoring. |
| "Ensure data consistency across the different modules" | Status agreement & payment disinkronkan ke Sales Order; perubahan order setelah tanda tangan membatalkan agreement; cancel order membatalkan agreement & link pembayaran. |

---

## 3. Ruang Lingkup

### 3.1 In Scope
- Custom field status di **Sales Order**.
- DocType **Sales Agreement**, **Payment Link**, **Payment Attempt**, **Order Activity Log**, **Sales E-Sign Settings**.
- Pembuatan agreement otomatis saat Sales Order di-submit.
- Halaman publik untuk pelanggan: **tanda tangan** (`/sign`) dan **pembayaran** (`/pay`).
- Simulasi payment gateway (sukses / gagal) dengan mekanisme webhook.
- Pembuatan **Payment Entry** ERPNext otomatis saat pembayaran sukses.
- Notifikasi email (link tanda tangan, link pembayaran, bukti bayar, notifikasi ke Sales Rep).
- Kedaluwarsa (expiry) link otomatis via scheduler.
- Audit trail lengkap.
- Unit/integration test untuk alur utama.

### 3.2 Out of Scope
- Integrasi riil dengan penyedia e-signature tersertifikasi atau payment gateway (disimulasikan, tetapi arsitektur sudah disiapkan — lihat [§17](#17-third-party--simulasi)).
- Pembayaran sebagian / cicilan (diasumsikan **lunas sekali bayar**).
- Multi-currency (diasumsikan **IDR**).
- Refund otomatis.
- Aplikasi mobile.

---

## 4. Aktor & Hak Akses

| Aktor | Tipe | Role Frappe | Hak |
|---|---|---|---|
| **Sales Representative** | User internal | `Sales User` | Membuat, mengubah, submit Sales Order miliknya; melihat status agreement & payment; kirim ulang link. |
| **Sales Manager** | User internal | `Sales Manager` | Semua hak Sales Rep untuk semua order; membatalkan agreement / link pembayaran; mengubah settings. |
| **Accounts User** | User internal | `Accounts User` | Melihat Payment Link, Payment Attempt, Payment Entry. |
| **Customer** | Eksternal (Guest) | — (akses via token) | Melihat agreement miliknya, tanda tangan / tolak, membayar. **Hanya** data yang terkait token. |
| **Payment Gateway** | Sistem eksternal | — (akses via HMAC signature) | Mengirim notifikasi hasil pembayaran (webhook). |
| **Scheduler** | Sistem | Administrator | Menandai link yang kedaluwarsa. |

### 4.1 Matriks Permission DocType

| DocType | Sales User | Sales Manager | Accounts User | System Manager |
|---|---|---|---|---|
| Sales Agreement | Read (miliknya) | Read, Write, Cancel | Read | Full |
| Payment Link | Read (miliknya) | Read, Write, Cancel | Read | Full |
| Payment Attempt | — | Read | Read | Full |
| Order Activity Log | Read | Read | Read | Full |
| Sales E-Sign Settings | — | Read, Write | — | Full |

> Agreement & Payment Link **tidak bisa dibuat manual** oleh user. Keduanya hanya dibuat oleh sistem (lewat hook / API) supaya alurnya tidak bisa dilompati.

---

## 5. Proses Bisnis (Business Process)

### 5.1 Alur Utama (End-to-End)

```mermaid
flowchart TD
    A([Mulai]) --> B["Sales Rep membuat Sales Order (Draft)"]
    B --> C{"Validasi SO:<br/>customer punya email,<br/>grand total > 0"}
    C -- Gagal --> B
    C -- Lolos --> D["Sales Rep submit Sales Order"]
    D --> E["Sistem membuat Sales Agreement<br/>status = Pending<br/>generate token + expiry"]
    E --> F["Email link tanda tangan ke Customer<br/>SO.agreement_status = Pending"]
    F --> G["Customer membuka /sign?token=..."]
    G --> H{"Token valid &<br/>belum expired?"}
    H -- Tidak --> H1["Tampilkan halaman error<br/>(link tidak valid / kedaluwarsa)"]
    H -- Ya --> I["Agreement status = Viewed<br/>tampilkan ringkasan order + S&K"]
    I --> J{"Keputusan Customer"}
    J -- Tolak --> K["Agreement = Rejected<br/>SO.agreement_status = Rejected<br/>notifikasi Sales Rep"]
    K --> K1["Sales Rep revisi order<br/>(Cancel & Amend SO)"]
    K1 --> D
    J -- Tanda tangan --> L["Validasi: nama, tanda tangan,<br/>centang persetujuan"]
    L --> M["Agreement = Signed<br/>simpan signature, IP, waktu,<br/>document hash"]
    M --> N["Sistem membuat Payment Link<br/>status = Unpaid"]
    N --> O["Email link pembayaran ke Customer<br/>SO.agreement_status = Signed<br/>SO.payment_status = Link Sent"]
    O --> P["Customer membuka /pay?token=..."]
    P --> Q{"Link valid, belum expired,<br/>belum dibayar?"}
    Q -- Tidak --> Q1["Tampilkan halaman error / status"]
    Q -- Ya --> R["Customer klik Bayar<br/>→ Payment Attempt dibuat"]
    R --> S["Simulated Gateway"]
    S --> T{"Hasil pembayaran<br/>(webhook)"}
    T -- Gagal --> U["Attempt = Failed<br/>Link tetap Unpaid<br/>Customer boleh coba lagi"]
    U --> P
    T -- Sukses --> V["Attempt = Success<br/>Payment Link = Paid"]
    V --> W["Buat & submit Payment Entry<br/>(advance terhadap Sales Order)"]
    W --> X["SO.payment_status = Paid<br/>email bukti bayar ke Customer<br/>notifikasi Sales Rep"]
    X --> Y["Lanjut proses standar ERPNext:<br/>Delivery Note → Sales Invoice"]
    Y --> Z([Selesai])
```

### 5.2 Swimlane (Siapa melakukan apa)

```mermaid
flowchart LR
    subgraph SR["Sales Representative"]
        s1["Buat Sales Order"] --> s2["Submit SO"]
        s9["Revisi / kirim ulang link"]
    end
    subgraph SYS["Sistem (sales_esign + ERPNext)"]
        y1["Buat Sales Agreement + token"] --> y2["Kirim email link tanda tangan"]
        y3["Simpan tanda tangan + hash"] --> y4["Buat Payment Link"] --> y5["Kirim email link bayar"]
        y6["Proses webhook"] --> y7["Buat Payment Entry"] --> y8["Update status SO + email bukti"]
    end
    subgraph CU["Customer"]
        c1["Buka link & review"] --> c2["Tanda tangan"]
        c3["Buka link bayar"] --> c4["Bayar"]
    end
    subgraph PG["Payment Gateway (simulasi)"]
        p1["Proses pembayaran"] --> p2["Kirim webhook"]
    end
    s2 --> y1
    y2 --> c1
    c2 --> y3
    y5 --> c3
    c4 --> p1
    p2 --> y6
    y8 -.-> s9
```

### 5.3 Sequence Diagram — Pembuatan & Penandatanganan Agreement

```mermaid
sequenceDiagram
    autonumber
    actor SR as Sales Rep
    participant ERP as ERPNext (Sales Order)
    participant APP as sales_esign
    participant MAIL as Email Queue
    actor C as Customer

    SR->>ERP: Submit Sales Order
    ERP->>APP: doc_event on_submit
    APP->>APP: Validasi (email customer, total > 0)
    APP->>APP: Buat Sales Agreement (Pending)<br/>token, token_hash, expires_at
    APP->>ERP: Update SO.agreement_status = Pending
    APP->>MAIL: Email "Mohon tanda tangani pesanan Anda" + link
    MAIL-->>C: Email
    C->>APP: GET /sign?token=xxx
    APP->>APP: Cari agreement by sha256(token)<br/>cek status & expiry
    APP->>APP: Status Pending → Viewed (log)
    APP-->>C: Halaman ringkasan order + S&K + kanvas tanda tangan
    C->>APP: POST sign_agreement(token, signer_name, signature, agree)
    APP->>APP: Lock agreement (FOR UPDATE)<br/>validasi ulang status & expiry
    APP->>APP: Hitung document_hash dari SO saat ini
    APP->>APP: Simpan signature, IP, user agent, signed_at<br/>status = Signed
    APP->>APP: Buat Payment Link (Unpaid)
    APP->>ERP: SO.agreement_status = Signed, payment_status = Link Sent
    APP->>MAIL: Email link pembayaran
    APP-->>C: Halaman sukses + tombol "Lanjut ke pembayaran"
```

### 5.4 Sequence Diagram — Pembayaran

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant APP as sales_esign
    participant GW as Simulated Gateway
    participant ERP as ERPNext (Payment Entry)
    participant MAIL as Email Queue

    C->>APP: GET /pay?token=yyy
    APP->>APP: Validasi link (Unpaid, belum expired,<br/>agreement Signed, hash cocok)
    APP-->>C: Halaman tagihan (nomor order, total)
    C->>APP: POST initiate_payment(token)
    APP->>APP: Buat Payment Attempt (Pending)<br/>gateway_reference unik
    APP-->>C: redirect_url ke halaman gateway
    C->>GW: Pilih "Bayar Sukses" / "Bayar Gagal"
    GW->>APP: POST webhook(reference, status, amount, signature HMAC)
    APP->>APP: Verifikasi HMAC
    APP->>APP: Lock Payment Link (FOR UPDATE)
    alt Attempt sudah diproses sebelumnya
        APP-->>GW: 200 OK (idempotent, tidak diproses ulang)
    else status = success
        APP->>APP: Validasi amount == link.amount
        APP->>ERP: Buat & submit Payment Entry (Receive, advance ke SO)
        APP->>APP: Attempt = Success, Link = Paid
        APP->>APP: SO.payment_status = Paid
        APP->>MAIL: Email bukti bayar + notifikasi Sales Rep
        APP-->>GW: 200 OK
    else status = failed
        APP->>APP: Attempt = Failed (simpan alasan)
        APP-->>GW: 200 OK
    end
    GW-->>C: Redirect ke /pay?token=yyy (tampilkan hasil)
```

### 5.5 Alur Perubahan & Pembatalan Order

```mermaid
flowchart TD
    A["Sales Order sudah Submitted"] --> B{"Aksi Sales Rep"}
    B -- "Update Items<br/>(qty / rate / item berubah)" --> C{"Agreement sudah Signed?"}
    C -- Belum --> C1["Agreement lama = Cancelled<br/>buat Agreement baru (Pending)<br/>kirim ulang link"]
    C -- Sudah, belum bayar --> C2["Agreement = Cancelled<br/>Payment Link = Cancelled<br/>buat Agreement baru → tanda tangan ulang"]
    C -- Sudah dibayar --> C3["DITOLAK: order yang sudah dibayar<br/>tidak boleh diubah"]
    B -- "Cancel SO" --> D{"Sudah dibayar?"}
    D -- Ya --> D1["DITOLAK: batalkan Payment Entry dulu<br/>(proses refund manual)"]
    D -- Tidak --> D2["Agreement = Cancelled<br/>Payment Link = Cancelled<br/>link lama tidak bisa dipakai"]
    D2 --> E["Amend SO → submit → Agreement baru"]
```

### 5.6 Alur Kedaluwarsa (Scheduler)

```mermaid
flowchart TD
    A["Scheduler (tiap jam)"] --> B["Cari Sales Agreement<br/>status in (Pending, Viewed)<br/>expires_at < now"]
    B --> C["Set status = Expired<br/>SO.agreement_status = Expired<br/>log + notifikasi Sales Rep"]
    A --> D["Cari Payment Link<br/>status = Unpaid<br/>expires_at < now"]
    D --> E["Set status = Expired<br/>SO.payment_status = Expired<br/>log + notifikasi Sales Rep"]
    C --> F["Sales Rep klik 'Resend Signing Link'<br/>→ token baru + expiry baru"]
    E --> G["Sales Rep klik 'Resend Payment Link'<br/>→ Payment Link baru"]
```

---

## 6. Status & State Machine

### 6.1 Sales Agreement

```mermaid
stateDiagram-v2
    [*] --> Pending: SO di-submit
    Pending --> Viewed: Customer membuka link
    Pending --> Expired: Lewat expires_at
    Viewed --> Signed: Customer tanda tangan
    Viewed --> Rejected: Customer menolak
    Viewed --> Expired: Lewat expires_at
    Pending --> Cancelled: SO dicancel / diubah
    Viewed --> Cancelled: SO dicancel / diubah
    Signed --> Cancelled: SO diubah / dicancel sebelum dibayar
    Expired --> Pending: Resend (token baru)
    Signed --> [*]
    Rejected --> [*]
    Cancelled --> [*]
```

| Status | Arti | Bisa ditandatangani? |
|---|---|---|
| `Pending` | Agreement dibuat, link sudah dikirim, belum dibuka | Ya |
| `Viewed` | Customer sudah membuka link | Ya |
| `Signed` | Customer sudah tanda tangan | Tidak (final) |
| `Rejected` | Customer menolak (dengan alasan) | Tidak (final) |
| `Expired` | Link kedaluwarsa | Tidak, perlu resend |
| `Cancelled` | Dibatalkan karena SO dicancel / diubah | Tidak (final) |

### 6.2 Payment Link

```mermaid
stateDiagram-v2
    [*] --> Unpaid: Agreement Signed
    Unpaid --> Paid: Webhook sukses
    Unpaid --> Unpaid: Webhook gagal (boleh retry)
    Unpaid --> Expired: Lewat expires_at
    Unpaid --> Cancelled: SO dicancel / diubah / max attempt
    Paid --> [*]
    Expired --> [*]
    Cancelled --> [*]
```

### 6.3 Payment Attempt

```mermaid
stateDiagram-v2
    [*] --> Pending: Customer klik Bayar
    Pending --> Success: Webhook success
    Pending --> Failed: Webhook failed
    Success --> [*]
    Failed --> [*]
```

### 6.4 Status Ringkas di Sales Order (custom field)

| Field | Nilai |
|---|---|
| `agreement_status` | `Not Sent`, `Pending`, `Viewed`, `Signed`, `Rejected`, `Expired`, `Cancelled` |
| `payment_status` | `Not Applicable`, `Link Sent`, `Paid`, `Expired`, `Cancelled` |

Kombinasi yang valid:

| agreement_status | payment_status yang mungkin |
|---|---|
| Not Sent / Pending / Viewed / Rejected / Expired / Cancelled | Not Applicable, Cancelled |
| Signed | Link Sent, Paid, Expired |

---

## 7. Functional Requirements

| ID | Requirement | Aktor | Prioritas |
|---|---|---|---|
| **FR-01** | Sales Rep dapat membuat Sales Order untuk customer (fitur standar ERPNext). | Sales Rep | Must |
| **FR-02** | Saat SO di-submit, sistem membuat **Sales Agreement** otomatis dan mengirim link tanda tangan ke email customer. | Sistem | Must |
| **FR-03** | Customer dapat membuka link tanda tangan **tanpa login** dan melihat: nomor order, tanggal, daftar item (qty, harga, subtotal), pajak, grand total, syarat & ketentuan. | Customer | Must |
| **FR-04** | Customer dapat menandatangani dengan: mengetik nama lengkap, menggambar tanda tangan, mencentang persetujuan S&K. | Customer | Must |
| **FR-05** | Customer dapat **menolak** agreement dengan alasan wajib diisi; Sales Rep mendapat notifikasi. | Customer | Must |
| **FR-06** | Sistem mencatat bukti tanda tangan: gambar tanda tangan, nama, waktu, IP, user agent, dan **document hash** (SHA-256). | Sistem | Must |
| **FR-07** | Setelah agreement Signed, sistem membuat **Payment Link** dan mengirimnya ke customer. | Sistem | Must |
| **FR-08** | Customer dapat membayar melalui link pembayaran (gateway simulasi: sukses / gagal). | Customer | Must |
| **FR-09** | Pembayaran sukses menghasilkan **Payment Entry** ERPNext yang ter-submit dan terhubung ke Sales Order sebagai advance. | Sistem | Must |
| **FR-10** | Status agreement & payment selalu tersinkron di Sales Order dan terlihat di list view (dengan indikator warna). | Sistem | Must |
| **FR-11** | Pembayaran gagal dapat dicoba ulang sampai batas `max_payment_attempts`. | Customer | Must |
| **FR-12** | Link tanda tangan & link pembayaran punya masa berlaku; scheduler menandai yang kedaluwarsa. | Sistem | Should |
| **FR-13** | Sales Rep dapat **Resend Signing Link** / **Resend Payment Link** dari tombol di Sales Order. | Sales Rep | Should |
| **FR-14** | Perubahan item SO (Update Items) atau cancel SO otomatis membatalkan agreement/link yang belum final. | Sistem | Must |
| **FR-15** | Semua kejadian penting tercatat di **Order Activity Log** dan ditampilkan sebagai timeline di SO. | Sistem | Should |
| **FR-16** | Customer dapat mengunduh PDF agreement yang sudah ditandatangani. | Customer | Could |
| **FR-17** | Sales Manager dapat mengatur S&K default, masa berlaku link, mode of payment, dan max attempt di **Sales E-Sign Settings**. | Sales Manager | Should |
| **FR-18** | Dashboard / report sederhana: jumlah order per status agreement & payment. | Sales Manager | Could |

---

## 8. Business Rules & Validasi

### 8.1 Sales Order

| ID | Rule | Kapan dicek | Pesan error |
|---|---|---|---|
| BR-SO-01 | Customer wajib punya email (dari `contact_email` di SO, atau primary contact customer). | `before_submit` | "Customer tidak memiliki email. Tambahkan email agar link tanda tangan dapat dikirim." |
| BR-SO-02 | `grand_total` harus > 0. | `before_submit` | "Total pesanan harus lebih dari 0." |
| BR-SO-03 | Hanya satu agreement **aktif** (Pending/Viewed/Signed) per SO. | Saat membuat agreement | "Sales Order ini sudah memiliki agreement aktif." |
| BR-SO-04 | SO yang `payment_status = Paid` tidak boleh di-cancel lewat aplikasi; Payment Entry harus dibatalkan dulu (proses refund manual). | `before_cancel` | "Pesanan sudah dibayar. Batalkan Payment Entry terlebih dahulu." |
| BR-SO-05 | SO yang `payment_status = Paid` tidak boleh di-Update Items. | `before_update_after_submit` | "Pesanan sudah dibayar dan tidak dapat diubah." |
| BR-SO-06 | Field custom status bersifat **read-only** dan hanya diubah oleh sistem. | DocType config | — |

### 8.2 Sales Agreement / Tanda Tangan

| ID | Rule | Pesan error (ke customer) |
|---|---|---|
| BR-AG-01 | Token harus valid (dicari via `sha256(token)`). | "Link tidak valid." (HTTP 404) |
| BR-AG-02 | `now < expires_at`. | "Link sudah kedaluwarsa. Silakan hubungi sales Anda." (HTTP 410) |
| BR-AG-03 | Status harus `Pending` atau `Viewed`. | "Perjanjian ini sudah {status}." (HTTP 409) |
| BR-AG-04 | SO terkait harus `docstatus = 1` (submitted) dan bukan `Closed`/`Cancelled`. | "Pesanan ini sudah tidak aktif." (HTTP 409) |
| BR-AG-05 | `signer_name` wajib, 3–140 karakter. | "Nama lengkap wajib diisi." |
| BR-AG-06 | `signature` wajib, berupa data URL `image/png` base64, ukuran ≤ 500 KB, bukan kanvas kosong. | "Tanda tangan wajib diisi." |
| BR-AG-07 | `agree_terms` harus `1`. | "Anda harus menyetujui syarat & ketentuan." |
| BR-AG-08 | Alasan penolakan wajib (min. 5 karakter). | "Alasan penolakan wajib diisi." |
| BR-AG-09 | Proses tanda tangan memakai **row lock** (`SELECT ... FOR UPDATE`) agar double-submit tidak menghasilkan dua tanda tangan. | — |
| BR-AG-10 | `document_hash` dihitung dari data SO saat tanda tangan; disimpan permanen sebagai bukti isi yang disetujui. | — |

**Isi yang di-hash (canonical JSON, key terurut):**

```json
{
  "sales_order": "SAL-ORD-2026-00001",
  "customer": "CUST-0001",
  "currency": "IDR",
  "items": [
    {"item_code": "WP-ICON", "qty": 1, "rate": 5000000, "amount": 5000000}
  ],
  "total_taxes_and_charges": 550000,
  "grand_total": 5550000,
  "terms": "<isi syarat & ketentuan>"
}
```

### 8.3 Payment

| ID | Rule | Pesan error |
|---|---|---|
| BR-PY-01 | Payment Link hanya dibuat jika agreement `Signed`. | (internal) "Agreement belum ditandatangani." |
| BR-PY-02 | Maksimal satu Payment Link `Unpaid` per SO. | (internal) |
| BR-PY-03 | `amount` = `grand_total` SO dikurangi `advance_paid` (sisa tagihan). Harus > 0. | "Tidak ada tagihan yang harus dibayar." |
| BR-PY-04 | Sebelum bayar, `document_hash` dihitung ulang dari SO; jika berbeda dari hash saat tanda tangan → pembayaran diblokir. | "Pesanan telah berubah sejak ditandatangani. Silakan hubungi sales Anda." (HTTP 409) |
| BR-PY-05 | Link harus `Unpaid` dan belum expired. | "Link pembayaran tidak aktif." |
| BR-PY-06 | Jumlah attempt gagal < `max_payment_attempts` (default 5). Jika tercapai, link `Cancelled` dan Sales Rep dinotifikasi. | "Batas percobaan pembayaran tercapai." |
| BR-PY-07 | Webhook wajib lolos verifikasi **HMAC-SHA256**. | HTTP 401 |
| BR-PY-08 | Webhook **idempotent**: `gateway_reference` unik; attempt yang sudah `Success`/`Failed` tidak diproses ulang. | HTTP 200 (tanpa efek) |
| BR-PY-09 | `amount` dari webhook harus sama dengan `Payment Link.amount`. Jika tidak → attempt `Failed` dengan alasan "Amount mismatch" dan dicatat di log untuk investigasi. | — |
| BR-PY-10 | Pembuatan Payment Entry + update status dijalankan dalam **satu transaksi DB**; jika gagal, semua di-rollback dan webhook mengembalikan HTTP 500 supaya gateway mengirim ulang. | HTTP 500 |
| BR-PY-11 | Hanya satu attempt `Pending` per link pada satu waktu. Attempt `Pending` lebih dari 30 menit dianggap `Failed` (timeout). | — |

---

## 9. Exception Handling & Edge Cases

| # | Skenario | Penanganan |
|---|---|---|
| 1 | Customer klik tombol tanda tangan dua kali (double submit) | Row lock + cek status → request kedua mendapat 409 "sudah ditandatangani". Tombol juga di-disable di frontend. |
| 2 | Customer membuka link lama setelah agreement diganti | Agreement lama `Cancelled` → halaman "Link ini sudah tidak berlaku". |
| 3 | Sales Rep mengubah harga lewat **Update Items** setelah customer tanda tangan | Hook `on_update_after_submit` mendeteksi perubahan hash → agreement & link dibatalkan → agreement baru dikirim. |
| 4 | Gateway mengirim webhook dua kali | Idempotent: attempt sudah final → tidak diproses ulang, tidak ada Payment Entry ganda. |
| 5 | Webhook datang tetapi pembuatan Payment Entry gagal (mis. akun belum disetel) | Rollback; webhook HTTP 500; error dicatat di Error Log; status tetap `Pending` sehingga bisa di-retry. |
| 6 | Customer bayar tepat saat link kedaluwarsa | Validasi expiry hanya saat **initiate**; jika attempt sudah dibuat sebelum expiry, webhook sukses tetap diterima (uang sudah ditarik). |
| 7 | SO dicancel saat customer sedang di halaman bayar | `initiate_payment` dan webhook mengecek status link & SO; jika `Cancelled` → attempt `Failed`, dicatat untuk refund manual. |
| 8 | Customer tidak punya email | Submit SO diblokir (BR-SO-01). |
| 9 | Email gagal terkirim | Email masuk Email Queue dengan retry otomatis Frappe; Sales Rep tetap bisa menyalin link dari tombol "Copy Signing Link" di SO. |
| 10 | Token ditebak / brute force | Token 256-bit acak, disimpan sebagai hash, endpoint guest diberi rate limit. |
| 11 | Amount webhook dimanipulasi | Verifikasi HMAC + bandingkan amount dengan data di DB. |
| 12 | Customer menolak agreement | SO tetap Submitted; Sales Rep bisa Cancel & Amend lalu submit ulang → agreement baru. |
| 13 | Payment Entry dibatalkan manual oleh Accounts | Hook `on_cancel` Payment Entry → Payment Link kembali `Cancelled`, SO `payment_status` kembali sesuai, log dicatat. |

---

## 10. Integrasi dengan ERPNext

### 10.1 Pemetaan

| Kebutuhan | DocType ERPNext | Cara integrasi |
|---|---|---|
| Data pelanggan | `Customer`, `Contact` | Dipakai langsung (Link). Email diambil dari `Sales Order.contact_email` / primary contact. |
| Produk & harga | `Item`, `Price List` | Standar ERPNext. |
| Pesanan | `Sales Order` | **Custom Field** + `doc_events` hook. |
| Pembayaran | `Payment Entry` | Dibuat otomatis via `erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry("Sales Order", so_name)`, lalu `reference_no` = gateway reference, `mode_of_payment` dari settings, kemudian submit. |
| Akuntansi | `GL Entry` | Otomatis dari Payment Entry (Debit Bank, Credit Debtors sebagai advance). |
| Email | `Email Queue`, `Email Template` | `frappe.sendmail()` dengan template. |
| Timeline | `Comment` / `Communication` | Log juga ditambahkan sebagai comment di timeline SO. |
| Lanjutan | `Sales Invoice`, `Delivery Note` | Proses standar; advance dari Payment Entry otomatis bisa dialokasikan ke invoice. |

### 10.2 Hooks (`hooks.py`)

```python
doc_events = {
    "Sales Order": {
        "before_submit": "sales_esign.overrides.sales_order.validate_before_submit",
        "on_submit": "sales_esign.overrides.sales_order.create_agreement",
        "before_update_after_submit": "sales_esign.overrides.sales_order.block_if_paid",
        "on_update_after_submit": "sales_esign.overrides.sales_order.handle_order_change",
        "before_cancel": "sales_esign.overrides.sales_order.block_if_paid",
        "on_cancel": "sales_esign.overrides.sales_order.cancel_agreement_and_links",
    },
    "Payment Entry": {
        "on_cancel": "sales_esign.overrides.payment_entry.revert_payment_link",
    },
}

scheduler_events = {
    "hourly": [
        "sales_esign.tasks.expire_agreements",
        "sales_esign.tasks.expire_payment_links",
        "sales_esign.tasks.timeout_pending_attempts",
    ],
}

doctype_js = {"Sales Order": "public/js/sales_order.js"}

fixtures = [
    {"dt": "Custom Field", "filters": [["module", "=", "Sales Esign"]]},
    {"dt": "Email Template", "filters": [["name", "like", "E-Sign%"]]},
]
```

### 10.3 Custom Field di Sales Order

| Fieldname | Label | Tipe | Opsi | Catatan |
|---|---|---|---|---|
| `esign_section` | E-Signature & Payment | Section Break | | collapsible |
| `agreement_status` | Agreement Status | Select | lihat §6.4 | read-only, allow on submit, in list view, in standard filter |
| `sales_agreement` | Sales Agreement | Link | Sales Agreement | read-only, allow on submit |
| `payment_status` | Payment Status | Select | lihat §6.4 | read-only, allow on submit, in list view, in standard filter |
| `payment_link` | Payment Link | Link | Payment Link | read-only, allow on submit |

### 10.4 Akuntansi Payment Entry

| Field | Nilai |
|---|---|
| `payment_type` | Receive |
| `party_type` / `party` | Customer / customer SO |
| `paid_amount` / `received_amount` | `Payment Link.amount` |
| `paid_to` | Akun dari `Mode of Payment Account` (mis. "Bank - Company") |
| `mode_of_payment` | Dari Settings (default: "Online Payment") |
| `reference_no` | `Payment Attempt.gateway_reference` |
| `reference_date` | Tanggal webhook |
| `references` | Sales Order, `allocated_amount` = amount |

Jurnal yang terbentuk:

```
Dr  Bank - COMPANY                 5.550.000
    Cr  Debtors - COMPANY (advance)          5.550.000
```

---

## 11. Database Schema

> Di Frappe setiap DocType = satu tabel `tab<DocType>`. Setiap tabel otomatis punya kolom standar: `name` (PK), `creation`, `modified`, `modified_by`, `owner`, `docstatus`, `idx`. Kolom standar ini tidak diulang di bawah.

### 11.1 `tabSales Agreement`

Naming: `AGR-.YYYY.-.#####` (contoh `AGR-2026-00001`). Tidak submittable (status dikelola via field `status`).

| Kolom | Tipe Frappe | Tipe DB | Wajib | Index | Keterangan |
|---|---|---|---|---|---|
| `sales_order` | Link → Sales Order | varchar(140) | Ya | Ya | SO yang disepakati |
| `customer` | Link → Customer | varchar(140) | Ya | Ya | Snapshot dari SO |
| `customer_name` | Data | varchar(140) | | | |
| `customer_email` | Data (Email) | varchar(140) | Ya | | Tujuan email |
| `sales_person` | Link → User | varchar(140) | | | Owner SO (Sales Rep) |
| `currency` | Link → Currency | varchar(140) | Ya | | |
| `grand_total` | Currency | decimal(21,9) | Ya | | Snapshot |
| `terms` | Text Editor | longtext | Ya | | S&K saat agreement dibuat |
| `status` | Select | varchar(140) | Ya | Ya | Pending / Viewed / Signed / Rejected / Expired / Cancelled |
| `token_hash` | Data | varchar(140) | Ya | **Unique** | `sha256(token)`; token asli tidak disimpan |
| `expires_at` | Datetime | datetime(6) | Ya | Ya | Default now + 72 jam |
| `sent_at` | Datetime | datetime(6) | | | |
| `viewed_at` | Datetime | datetime(6) | | | Pertama kali dibuka |
| `signer_name` | Data | varchar(140) | | | Diisi saat Signed |
| `signature` | Attach Image / Long Text | longtext | | | PNG base64 tanda tangan |
| `signed_at` | Datetime | datetime(6) | | | |
| `signer_ip` | Data | varchar(140) | | | |
| `signer_user_agent` | Small Text | text | | | |
| `document_hash` | Data | varchar(140) | | | SHA-256 isi order saat tanda tangan |
| `rejection_reason` | Small Text | text | | | Diisi saat Rejected |
| `rejected_at` | Datetime | datetime(6) | | | |
| `cancel_reason` | Small Text | text | | | Diisi saat Cancelled |
| `amended_from_agreement` | Link → Sales Agreement | varchar(140) | | | Agreement sebelumnya (jika diganti) |

### 11.2 `tabPayment Link`

Naming: `PL-.YYYY.-.#####`.

| Kolom | Tipe Frappe | Tipe DB | Wajib | Index | Keterangan |
|---|---|---|---|---|---|
| `sales_order` | Link → Sales Order | varchar(140) | Ya | Ya | |
| `sales_agreement` | Link → Sales Agreement | varchar(140) | Ya | Ya | Agreement yang Signed |
| `customer` | Link → Customer | varchar(140) | Ya | Ya | |
| `customer_email` | Data (Email) | varchar(140) | Ya | | |
| `currency` | Link → Currency | varchar(140) | Ya | | |
| `amount` | Currency | decimal(21,9) | Ya | | Sisa tagihan saat link dibuat |
| `status` | Select | varchar(140) | Ya | Ya | Unpaid / Paid / Expired / Cancelled |
| `token_hash` | Data | varchar(140) | Ya | **Unique** | |
| `expires_at` | Datetime | datetime(6) | Ya | Ya | Default now + 24 jam |
| `gateway` | Select | varchar(140) | Ya | | `Simulated` (siap untuk Midtrans / Xendit) |
| `attempt_count` | Int | int(11) | | | Jumlah attempt |
| `failed_attempt_count` | Int | int(11) | | | |
| `paid_at` | Datetime | datetime(6) | | | |
| `payment_entry` | Link → Payment Entry | varchar(140) | | Ya | Diisi saat Paid |
| `cancel_reason` | Small Text | text | | | |

### 11.3 `tabPayment Attempt`

Naming: `PA-.YYYY.-.######`. Dibuat terpisah (bukan child table) supaya bisa di-lock dan di-index per `gateway_reference`.

| Kolom | Tipe Frappe | Tipe DB | Wajib | Index | Keterangan |
|---|---|---|---|---|---|
| `payment_link` | Link → Payment Link | varchar(140) | Ya | Ya | |
| `sales_order` | Link → Sales Order | varchar(140) | Ya | Ya | Denormalisasi untuk laporan |
| `gateway` | Data | varchar(140) | Ya | | |
| `gateway_reference` | Data | varchar(140) | Ya | **Unique** | ID transaksi; kunci idempotency |
| `amount` | Currency | decimal(21,9) | Ya | | Amount yang ditagihkan |
| `status` | Select | varchar(140) | Ya | Ya | Pending / Success / Failed |
| `paid_amount` | Currency | decimal(21,9) | | | Dari webhook |
| `failure_reason` | Small Text | text | | | |
| `webhook_received_at` | Datetime | datetime(6) | | | |
| `webhook_payload` | Code (JSON) | longtext | | | Payload mentah untuk audit |
| `client_ip` | Data | varchar(140) | | | |

### 11.4 `tabOrder Activity Log`

Naming: hash (autoname). Read-only, tidak bisa dihapus selain oleh System Manager.

| Kolom | Tipe Frappe | Tipe DB | Index | Keterangan |
|---|---|---|---|---|
| `sales_order` | Link → Sales Order | varchar(140) | Ya | |
| `reference_doctype` | Link → DocType | varchar(140) | Ya | Sales Agreement / Payment Link / Payment Attempt |
| `reference_name` | Dynamic Link | varchar(140) | Ya | |
| `event` | Select | varchar(140) | Ya | lihat daftar di bawah |
| `from_status` | Data | varchar(140) | | |
| `to_status` | Data | varchar(140) | | |
| `actor_type` | Select | varchar(140) | | User / Customer / Gateway / System |
| `actor` | Data | varchar(140) | | User ID / email customer / nama gateway |
| `ip_address` | Data | varchar(140) | | |
| `message` | Small Text | text | | |
| `data` | Code (JSON) | longtext | | Detail tambahan |

Nilai `event`: `Agreement Created`, `Signing Link Sent`, `Agreement Viewed`, `Agreement Signed`, `Agreement Rejected`, `Agreement Expired`, `Agreement Cancelled`, `Signing Link Resent`, `Payment Link Created`, `Payment Link Sent`, `Payment Initiated`, `Payment Succeeded`, `Payment Failed`, `Payment Link Expired`, `Payment Link Cancelled`, `Payment Entry Created`, `Payment Entry Cancelled`, `Order Changed`.

### 11.5 `tabSingles` → `Sales E-Sign Settings` (Single DocType)

| Field | Tipe | Default | Keterangan |
|---|---|---|---|
| `default_terms` | Text Editor | (teks S&K) | Disalin ke agreement saat dibuat |
| `signing_link_validity_hours` | Int | 72 | |
| `payment_link_validity_hours` | Int | 24 | |
| `max_payment_attempts` | Int | 5 | |
| `mode_of_payment` | Link → Mode of Payment | | Wajib untuk membuat Payment Entry |
| `payment_gateway` | Select | Simulated | Simulated / Midtrans / Xendit |
| `webhook_secret` | Password | (random) | Kunci HMAC |
| `public_base_url` | Data | | Opsional; default `frappe.utils.get_url()` |

### 11.6 Contoh DDL (yang dihasilkan Frappe, disederhanakan)

```sql
CREATE TABLE `tabSales Agreement` (
  `name`              varchar(140) NOT NULL PRIMARY KEY,
  `creation`          datetime(6),
  `modified`          datetime(6),
  `modified_by`       varchar(140),
  `owner`             varchar(140),
  `docstatus`         int(1) NOT NULL DEFAULT 0,
  `sales_order`       varchar(140),
  `customer`          varchar(140),
  `customer_name`     varchar(140),
  `customer_email`    varchar(140),
  `sales_person`      varchar(140),
  `currency`          varchar(140),
  `grand_total`       decimal(21,9) NOT NULL DEFAULT 0,
  `terms`             longtext,
  `status`            varchar(140) DEFAULT 'Pending',
  `token_hash`        varchar(140) UNIQUE,
  `expires_at`        datetime(6),
  `sent_at`           datetime(6),
  `viewed_at`         datetime(6),
  `signer_name`       varchar(140),
  `signature`         longtext,
  `signed_at`         datetime(6),
  `signer_ip`         varchar(140),
  `signer_user_agent` text,
  `document_hash`     varchar(140),
  `rejection_reason`  text,
  `rejected_at`       datetime(6),
  `cancel_reason`     text,
  `amended_from_agreement` varchar(140),
  KEY `sales_order` (`sales_order`),
  KEY `customer` (`customer`),
  KEY `status` (`status`),
  KEY `expires_at` (`expires_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `tabPayment Attempt` (
  `name`              varchar(140) NOT NULL PRIMARY KEY,
  -- kolom standar ...
  `payment_link`      varchar(140),
  `sales_order`       varchar(140),
  `gateway`           varchar(140),
  `gateway_reference` varchar(140) UNIQUE,
  `amount`            decimal(21,9) NOT NULL DEFAULT 0,
  `status`            varchar(140) DEFAULT 'Pending',
  `paid_amount`       decimal(21,9) NOT NULL DEFAULT 0,
  `failure_reason`    text,
  `webhook_received_at` datetime(6),
  `webhook_payload`   longtext,
  `client_ip`         varchar(140),
  KEY `payment_link` (`payment_link`),
  KEY `sales_order` (`sales_order`),
  KEY `status` (`status`)
) ENGINE=InnoDB;
```

> Tabel dibuat otomatis oleh `bench migrate` dari file JSON DocType; DDL di atas hanya sebagai gambaran.

---

## 12. Relasi Database (ERD)

```mermaid
erDiagram
    CUSTOMER ||--o{ SALES_ORDER : "memesan"
    CUSTOMER ||--o{ CONTACT : "punya"
    SALES_ORDER ||--|{ SALES_ORDER_ITEM : "berisi"
    ITEM ||--o{ SALES_ORDER_ITEM : "dipesan di"
    USER ||--o{ SALES_ORDER : "dibuat oleh (Sales Rep)"

    SALES_ORDER ||--o{ SALES_AGREEMENT : "punya (maks 1 aktif)"
    SALES_AGREEMENT |o--o| SALES_AGREEMENT : "menggantikan"
    SALES_AGREEMENT ||--o{ PAYMENT_LINK : "menghasilkan (setelah Signed)"
    SALES_ORDER ||--o{ PAYMENT_LINK : "ditagih lewat"
    PAYMENT_LINK ||--o{ PAYMENT_ATTEMPT : "dicoba"
    PAYMENT_LINK |o--o| PAYMENT_ENTRY : "lunas oleh"
    PAYMENT_ENTRY ||--|{ PAYMENT_ENTRY_REFERENCE : "mengalokasikan ke"
    SALES_ORDER ||--o{ PAYMENT_ENTRY_REFERENCE : "dialokasikan"
    PAYMENT_ENTRY ||--|{ GL_ENTRY : "membentuk jurnal"
    SALES_ORDER ||--o{ ORDER_ACTIVITY_LOG : "dicatat di"

    SALES_ORDER {
        varchar name PK
        varchar customer FK
        date transaction_date
        decimal grand_total
        decimal advance_paid
        int docstatus
        varchar agreement_status "custom"
        varchar sales_agreement FK "custom"
        varchar payment_status "custom"
        varchar payment_link FK "custom"
    }
    SALES_AGREEMENT {
        varchar name PK
        varchar sales_order FK
        varchar customer FK
        decimal grand_total
        varchar status
        varchar token_hash UK
        datetime expires_at
        varchar signer_name
        longtext signature
        datetime signed_at
        varchar document_hash
        varchar amended_from_agreement FK
    }
    PAYMENT_LINK {
        varchar name PK
        varchar sales_order FK
        varchar sales_agreement FK
        varchar customer FK
        decimal amount
        varchar status
        varchar token_hash UK
        datetime expires_at
        varchar payment_entry FK
    }
    PAYMENT_ATTEMPT {
        varchar name PK
        varchar payment_link FK
        varchar sales_order FK
        varchar gateway_reference UK
        decimal amount
        varchar status
        longtext webhook_payload
    }
    ORDER_ACTIVITY_LOG {
        varchar name PK
        varchar sales_order FK
        varchar reference_doctype
        varchar reference_name
        varchar event
        varchar from_status
        varchar to_status
        varchar actor_type
    }
    PAYMENT_ENTRY {
        varchar name PK
        varchar party FK
        decimal paid_amount
        varchar reference_no
        int docstatus
    }
```

### 12.1 Kardinalitas & Alasan

| Relasi | Kardinalitas | Alasan |
|---|---|---|
| Sales Order → Sales Agreement | 1 : N (maks **1 aktif**) | Riwayat agreement disimpan (expired / rejected / cancelled), tetapi hanya satu yang berlaku. |
| Sales Agreement → Payment Link | 1 : N (maks **1 Unpaid**) | Link bisa expired lalu dibuat ulang; tetap terikat ke agreement yang sama. |
| Payment Link → Payment Attempt | 1 : N | Customer bisa gagal lalu mencoba lagi. |
| Payment Link → Payment Entry | 1 : 0..1 | Satu link lunas tepat oleh satu Payment Entry. |
| Sales Order → Order Activity Log | 1 : N | Jejak audit lengkap per order. |

---

## 13. API Specification

Semua endpoint adalah **Frappe whitelisted method** dengan format:

```
POST /api/method/<dotted.path>
Content-Type: application/json
```

### 13.1 Format Respons

**Sukses** (standar Frappe):

```json
{ "message": { "...": "..." } }
```

**Error** — aplikasi melempar exception khusus yang dipetakan ke HTTP status:

| Exception | HTTP | Kapan |
|---|---|---|
| `InvalidTokenError` | 404 | Token tidak ditemukan |
| `LinkExpiredError` | 410 | Link kedaluwarsa |
| `InvalidStateError` | 409 | Status tidak mengizinkan aksi |
| `frappe.ValidationError` | 417 | Input tidak valid |
| `frappe.PermissionError` | 403 | User tidak berhak |
| `InvalidSignatureError` | 401 | HMAC webhook salah |
| `frappe.RateLimitExceededError` | 429 | Terlalu banyak request |

```json
{
  "exc_type": "LinkExpiredError",
  "_server_messages": "[\"{\\\"message\\\": \\\"Link sudah kedaluwarsa.\\\"}\"]"
}
```

### 13.2 Ringkasan Endpoint

> **Revisi (keputusan implementasi):** untuk menghindari API yang tidak perlu, hanya **7 custom API** yang dibuat: `sign_agreement`, `reject_agreement`, `initiate_payment`, `simulate_result`, `webhook`, `resend_signing_link`, `resend_payment_link` (parameter `send_email=0` untuk *Copy Link*).
> - `get_agreement` & `get_payment` **diganti** render server-side di `www/sign.py` & `www/pay/index.py` (`get_context`).
> - `get_order_status` **diganti** REST standar `/api/resource/Sales Order/<name>` + `/api/resource/Order Activity Log`.
> - `cancel_agreement` **diganti** alur Cancel Sales Order (hook `on_cancel`).
>
> Tabel di bawah adalah rancangan awal; detail final ada di `SETUP-GUIDE.md` §10.


| # | Method | Endpoint | Auth | Deskripsi |
|---|---|---|---|---|
| 1 | GET | `/sign?token=` | Guest + token | Halaman tanda tangan |
| 2 | POST | `sales_esign.api.public.get_agreement` | Guest + token | Detail agreement |
| 3 | POST | `sales_esign.api.public.sign_agreement` | Guest + token | Tanda tangan |
| 4 | POST | `sales_esign.api.public.reject_agreement` | Guest + token | Tolak |
| 5 | GET | `/pay?token=` | Guest + token | Halaman pembayaran |
| 6 | POST | `sales_esign.api.public.get_payment` | Guest + token | Detail tagihan |
| 7 | POST | `sales_esign.api.public.initiate_payment` | Guest + token | Mulai pembayaran |
| 8 | GET | `/pay/gateway?ref=` | Guest | Halaman gateway simulasi |
| 9 | POST | `sales_esign.api.gateway.simulate_result` | Guest + ref | Tombol sukses/gagal di gateway simulasi |
| 10 | POST | `sales_esign.api.gateway.webhook` | HMAC | Notifikasi hasil pembayaran |
| 11 | POST | `sales_esign.api.internal.get_order_status` | Login | Status lengkap order |
| 12 | POST | `sales_esign.api.internal.resend_signing_link` | Login (Sales User) | Kirim ulang link tanda tangan |
| 13 | POST | `sales_esign.api.internal.resend_payment_link` | Login (Sales User) | Kirim ulang link bayar |
| 14 | POST | `sales_esign.api.internal.cancel_agreement` | Login (Sales Manager) | Batalkan agreement |
| — | GET/POST | `/api/resource/Sales Agreement` dll. | Login | REST CRUD standar Frappe (read-only untuk user) |

Endpoint guest diberi `@rate_limit(limit=20, seconds=60)`.

---

### 13.3 Detail Endpoint

#### (2) `get_agreement`

**Request**

```json
{ "token": "Qm9fX2V4YW1wbGVfdG9rZW5fMzJfYnl0ZXM..." }
```

**Response 200**

```json
{
  "message": {
    "agreement": "AGR-2026-00001",
    "status": "Viewed",
    "expires_at": "2026-12-10 10:00:00",
    "sales_order": "SAL-ORD-2026-00001",
    "transaction_date": "2026-12-07",
    "customer_name": "PT Contoh Sejahtera",
    "currency": "IDR",
    "items": [
      { "item_name": "Water Purifier Icon", "qty": 1, "rate": 5000000, "amount": 5000000 }
    ],
    "total_taxes_and_charges": 550000,
    "grand_total": 5550000,
    "terms": "<p>Syarat dan ketentuan ...</p>"
  }
}
```

**Efek samping**: jika status `Pending` → `Viewed`, `viewed_at` diisi, log `Agreement Viewed`.

**Error**: 404 token tidak valid, 410 expired, 409 status final (respons tetap menyertakan `status` agar halaman bisa menampilkan pesan yang sesuai).

---

#### (3) `sign_agreement`

**Request**

```json
{
  "token": "Qm9fX2V4YW1wbGVfdG9rZW5fMzJfYnl0ZXM...",
  "signer_name": "Budi Santoso",
  "signature": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
  "agree_terms": 1
}
```

**Response 200**

```json
{
  "message": {
    "agreement": "AGR-2026-00001",
    "status": "Signed",
    "signed_at": "2026-12-07 14:21:05",
    "document_hash": "9f2c1e...ab41",
    "payment_url": "https://site.localhost/pay?token=Zk9fX3BheW1lbnRfdG9rZW4..."
  }
}
```

**Logika server**

```python
@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def sign_agreement(token, signer_name, signature, agree_terms):
    agreement = get_agreement_by_token(token, for_update=True)   # 404 / lock baris
    agreement.assert_signable()                                   # 410 / 409
    validate_signer_name(signer_name)                             # 417
    validate_signature_image(signature)                           # 417
    if not cint(agree_terms):
        frappe.throw(_("Anda harus menyetujui syarat & ketentuan."))
    agreement.mark_signed(signer_name, signature, ip=frappe.local.request_ip,
                          user_agent=frappe.get_request_header("User-Agent"))
    payment_link = create_payment_link(agreement)                 # status SO ikut di-update
    return {..., "payment_url": payment_link.get_url(raw_token)}
```

---

#### (4) `reject_agreement`

**Request**

```json
{ "token": "...", "reason": "Harga tidak sesuai penawaran" }
```

**Response 200**

```json
{ "message": { "agreement": "AGR-2026-00001", "status": "Rejected" } }
```

---

#### (6) `get_payment`

**Request**

```json
{ "token": "Zk9fX3BheW1lbnRfdG9rZW4..." }
```

**Response 200**

```json
{
  "message": {
    "payment_link": "PL-2026-00001",
    "status": "Unpaid",
    "sales_order": "SAL-ORD-2026-00001",
    "customer_name": "PT Contoh Sejahtera",
    "currency": "IDR",
    "amount": 5550000,
    "expires_at": "2026-12-08 14:21:05",
    "attempts_left": 5,
    "last_attempt": null
  }
}
```

---

#### (7) `initiate_payment`

**Request**

```json
{ "token": "Zk9fX3BheW1lbnRfdG9rZW4..." }
```

**Response 200**

```json
{
  "message": {
    "payment_attempt": "PA-2026-000001",
    "gateway_reference": "SIM-20261207-8F3A2C",
    "redirect_url": "https://site.localhost/pay/gateway?ref=SIM-20261207-8F3A2C"
  }
}
```

**Validasi**: BR-PY-03 s/d BR-PY-06, BR-PY-11 (hash dicek ulang).

---

#### (9) `simulate_result` (khusus gateway simulasi)

Dipanggil dari tombol di halaman `/pay/gateway`. Endpoint ini **meniru server gateway**: membentuk payload, menandatanganinya dengan HMAC, lalu memanggil logika webhook yang sama.

**Request**

```json
{ "gateway_reference": "SIM-20261207-8F3A2C", "result": "success" }
```

`result`: `success` | `failed`.

**Response 200**

```json
{ "message": { "status": "Success", "return_url": "https://site.localhost/pay?token=..." } }
```

---

#### (10) `webhook`

**Header**

```
X-Signature: <hex hmac_sha256(webhook_secret, raw_body)>
```

**Request**

```json
{
  "gateway_reference": "SIM-20261207-8F3A2C",
  "status": "success",
  "amount": 5550000,
  "currency": "IDR",
  "paid_at": "2026-12-07T14:25:11+07:00",
  "failure_reason": null
}
```

**Response**

| Kondisi | HTTP | Body |
|---|---|---|
| Diproses | 200 | `{"message": {"result": "processed", "payment_entry": "ACC-PAY-2026-00001"}}` |
| Sudah pernah diproses | 200 | `{"message": {"result": "already_processed"}}` |
| HMAC salah | 401 | error |
| Reference tidak dikenal | 404 | error |
| Error internal (PE gagal) | 500 | error → gateway retry |

**Logika server**

```python
@frappe.whitelist(allow_guest=True, methods=["POST"])
def webhook():
    raw = frappe.request.get_data()
    verify_hmac(raw, frappe.get_request_header("X-Signature"))        # 401
    payload = json.loads(raw)
    attempt = get_attempt_for_update(payload["gateway_reference"])    # 404 + lock
    if attempt.status != "Pending":
        return {"result": "already_processed"}                       # idempotent
    link = frappe.get_doc("Payment Link", attempt.payment_link, for_update=True)
    if payload["status"] == "success":
        if flt(payload["amount"]) != flt(link.amount):
            return attempt.mark_failed("Amount mismatch", payload)
        pe = create_payment_entry(link, attempt, payload)             # submit PE
        attempt.mark_success(payload)
        link.mark_paid(pe.name)                                       # update SO + email
        return {"result": "processed", "payment_entry": pe.name}
    attempt.mark_failed(payload.get("failure_reason"), payload)
    link.register_failure()                                           # cek max attempt
    return {"result": "processed"}
```

Frappe menjalankan seluruh request dalam satu transaksi; exception apa pun → rollback otomatis.

---

#### (11) `get_order_status`

**Request**

```json
{ "sales_order": "SAL-ORD-2026-00001" }
```

**Response 200**

```json
{
  "message": {
    "sales_order": "SAL-ORD-2026-00001",
    "agreement_status": "Signed",
    "payment_status": "Paid",
    "agreement": { "name": "AGR-2026-00001", "signed_at": "2026-12-07 14:21:05", "signer_name": "Budi Santoso" },
    "payment_link": { "name": "PL-2026-00001", "amount": 5550000, "paid_at": "2026-12-07 14:25:11" },
    "payment_entry": "ACC-PAY-2026-00001",
    "timeline": [
      { "event": "Agreement Created", "at": "2026-12-07 14:00:00", "actor": "sales@company.com" },
      { "event": "Agreement Signed",  "at": "2026-12-07 14:21:05", "actor": "budi@contoh.co.id" },
      { "event": "Payment Succeeded", "at": "2026-12-07 14:25:11", "actor": "Simulated" }
    ]
  }
}
```

Permission: user harus punya hak read pada Sales Order tersebut.

#### (12) `resend_signing_link` / (13) `resend_payment_link`

**Request**

```json
{ "sales_order": "SAL-ORD-2026-00001" }
```

**Perilaku**
- Signing: jika agreement `Pending`/`Viewed`/`Expired` → token baru (token lama otomatis tidak berlaku karena `token_hash` berganti), `expires_at` baru, status `Pending`, email dikirim.
- Payment: jika link `Expired`/`Cancelled` (karena max attempt) → Payment Link baru; jika masih `Unpaid` → token baru.
- Ditolak (409) jika agreement sudah `Signed` (untuk signing) atau link sudah `Paid`.

**Response 200**

```json
{ "message": { "sent_to": "budi@contoh.co.id", "expires_at": "2026-12-10 15:00:00" } }
```

---

## 14. Halaman / UI

### 14.1 Desk (internal — Sales Rep)

**Sales Order form**
- Section "E-Signature & Payment" berisi status + link ke agreement & payment link.
- Indikator warna di header:

| Status | Warna |
|---|---|
| Agreement Pending / Viewed | Orange |
| Agreement Signed, Payment Link Sent | Blue |
| Paid | Green |
| Rejected / Expired / Cancelled | Red / Grey |

- Tombol (custom button, grup "E-Sign"): **Resend Signing Link**, **Copy Signing Link**, **Resend Payment Link**, **View Activity Log**.

**Sales Order list view**
- Kolom `agreement_status` & `payment_status` + filter.

**Workspace "Sales E-Sign"**
- Shortcut: Sales Order, Sales Agreement, Payment Link, Settings.
- Number card: *Menunggu Tanda Tangan*, *Menunggu Pembayaran*, *Lunas Bulan Ini*.

### 14.2 Portal (publik — Customer)

**`/sign?token=`**

```
┌──────────────────────────────────────────────┐
│  Perjanjian Pesanan  SAL-ORD-2026-00001      │
│  PT Contoh Sejahtera · 7 Des 2026            │
├──────────────────────────────────────────────┤
│  Item                  Qty   Harga    Total  │
│  Water Purifier Icon    1   5.000.000 5.000.000│
│                         PPN 11%      550.000 │
│                         TOTAL      5.550.000 │
├──────────────────────────────────────────────┤
│  Syarat & Ketentuan  (scroll)                │
├──────────────────────────────────────────────┤
│  Nama lengkap: [____________________]        │
│  Tanda tangan: ┌───────────────────┐ [Hapus] │
│                │                   │         │
│                └───────────────────┘         │
│  [✓] Saya telah membaca dan menyetujui S&K   │
│                                              │
│  [ Tolak ]                [ Tanda Tangani ]  │
└──────────────────────────────────────────────┘
```

Halaman hasil: *Berhasil ditandatangani* (+ tombol lanjut bayar), *Ditolak*, *Kedaluwarsa*, *Tidak valid*, *Sudah ditandatangani*.

**`/pay?token=`** — ringkasan tagihan, tombol **Bayar Sekarang**, status attempt terakhir, sisa percobaan.

**`/pay/gateway?ref=`** — halaman gateway tiruan berlabel jelas "SIMULATED PAYMENT GATEWAY", dengan tombol **Simulasikan Pembayaran Berhasil** dan **Simulasikan Pembayaran Gagal**.

---

## 15. Notifikasi Email

| Template | Trigger | Penerima | Isi |
|---|---|---|---|
| E-Sign: Signing Request | Agreement dibuat / resend | Customer | Nomor order, total, link `/sign`, masa berlaku |
| E-Sign: Payment Request | Agreement Signed / resend | Customer | Total, link `/pay`, masa berlaku |
| E-Sign: Payment Receipt | Payment sukses | Customer | Nomor order, jumlah, tanggal, nomor Payment Entry |
| E-Sign: Agreement Rejected | Customer menolak | Sales Rep | Alasan penolakan |
| E-Sign: Order Paid | Payment sukses | Sales Rep | Order siap diproses |
| E-Sign: Link Expired | Scheduler | Sales Rep | Order mana yang perlu ditindaklanjuti |

Di lingkungan development, email dapat dilihat di **Email Queue** (Desk) atau ditangkap dengan **Mailpit** (lihat §17).

---

## 16. Tech Stack

| Layer | Teknologi | Versi | Alasan |
|---|---|---|---|
| Framework | **Frappe Framework** | 15.92.0 | Framework bawaan ERPNext: ORM, REST API otomatis, permission, scheduler, email queue. |
| ERP | **ERPNext** | 15.92.2 | Sales Order, Customer, Payment Entry, akuntansi. |
| Bahasa backend | **Python** | 3.12.3 | Bahasa Frappe. |
| Database | **MariaDB** | 10.6.27 | Database default & yang paling didukung ERPNext. |
| Cache & queue | **Redis** | (Homebrew) | Cache, background job (RQ), realtime. |
| Background job | **RQ** (via Frappe) | bawaan | Kirim email, proses berat. |
| Web server (dev) | Werkzeug via `bench start` | bawaan | |
| Template halaman | **Jinja2** (Frappe `www/`) | bawaan | Halaman portal customer. |
| Frontend Desk | Frappe Desk (JS) | bawaan | Form, list view, tombol custom. |
| Frontend portal | HTML + **Bootstrap** (bawaan Frappe web) + vanilla JS | bawaan | UI sederhana sesuai arahan soal. |
| Tanda tangan (canvas) | **jSignature** (bawaan Frappe) | bawaan | Library yang sudah dipakai fieldtype Signature Frappe (`/assets/frappe/js/lib/jSignature.min.js`); tidak perlu dependensi tambahan. |
| Hashing / token | Python `hashlib`, `hmac`, `secrets` | stdlib | SHA-256, HMAC, token acak. |
| PDF agreement | Frappe `get_pdf` (wkhtmltopdf) | bawaan | Unduh PDF agreement yang sudah ditandatangani. |
| Testing | `FrappeTestCase` + `bench run-tests` | bawaan | Unit & integration test. |
| Tooling | **bench CLI** | 5.31.0 | Manajemen app, site, migrate. |
| Version control | **Git** + GitHub | | Repo app `sales_esign`. |
| OS dev | macOS (Apple Silicon) | | |

---

## 17. Third Party & Simulasi

Sesuai soal, integrasi pihak ketiga **tidak wajib** dan boleh disimulasikan. Aplikasi ini **tidak memanggil layanan berbayar apa pun**. Namun arsitekturnya dibuat dengan **adapter pattern** sehingga penyedia nyata bisa dipasang tanpa mengubah business logic.

### 17.1 E-Signature

| | Implementasi saat ini | Opsi produksi |
|---|---|---|
| Penyedia | **Internal (built-in)** | Privy, VIDA, Peruri Sign (penyedia tanda tangan tersertifikasi di Indonesia), atau DocuSign (global) |
| Metode | Nama + gambar tanda tangan + persetujuan eksplisit + audit trail (IP, waktu, user agent) + SHA-256 hash isi order | Sertifikat elektronik, verifikasi identitas (e-KYC), OTP |
| Kategori hukum | Tanda tangan elektronik **tidak tersertifikasi** (dikenal dalam UU ITE & PP 71/2019) | Tanda tangan elektronik **tersertifikasi** |
| Library | jSignature bawaan Frappe (client-side, tanpa server pihak ketiga) | SDK / REST API penyedia |

Interface yang disiapkan:

```python
class SignatureProvider:
    def create_request(self, agreement) -> dict: ...      # return signing URL
    def verify_callback(self, request) -> dict: ...       # hasil tanda tangan
```

### 17.2 Payment Gateway

| | Implementasi saat ini | Opsi produksi |
|---|---|---|
| Penyedia | **Simulated Gateway** (internal) | **Midtrans** (Snap / Payment Link) atau **Xendit** (Invoice) — umum di Indonesia, mendukung VA, QRIS, e-wallet, kartu |
| Alur | Halaman tiruan → `simulate_result` → webhook ber-HMAC | Redirect ke halaman gateway → webhook / notification URL dari gateway |
| Keamanan webhook | HMAC-SHA256 dengan `webhook_secret` | Midtrans: verifikasi `signature_key` (SHA-512); Xendit: header `x-callback-token` |
| Idempotency | `gateway_reference` unik | `order_id` / `external_id` unik |

Simulasi dibuat **semirip mungkin dengan gateway asli**: ada redirect, ada webhook terpisah yang ditandatangani, dan bisa gagal. Dengan begitu logika idempotency, verifikasi, dan retry benar-benar teruji.

```python
class PaymentGateway:
    name: str
    def create_charge(self, payment_link, attempt) -> str: ...      # return redirect_url
    def verify_webhook(self, raw_body: bytes, headers: dict) -> dict: ...
    def parse_webhook(self, payload: dict) -> "WebhookResult": ...

GATEWAYS = {"Simulated": SimulatedGateway}   # nanti: {"Midtrans": MidtransGateway, "Xendit": XenditGateway}
```

### 17.3 Email

| | Development | Produksi |
|---|---|---|
| Pengiriman | Frappe **Email Queue** (lihat di Desk). Opsional **Mailpit** (open-source, SMTP lokal + inbox web) untuk melihat email yang benar-benar terkirim | Email Account Frappe dengan SMTP (Google Workspace, SendGrid, Amazon SES, dll.) |

### 17.4 Library Pihak Ketiga yang Dipakai

| Library | Lisensi | Dipakai untuk | Cara dimuat |
|---|---|---|---|
| jSignature | MIT | Canvas tanda tangan | Sudah dibundel Frappe: `/assets/frappe/js/lib/jSignature.min.js` |

Semua dependensi lain adalah bawaan Frappe/ERPNext.

---

## 18. Keamanan

| Aspek | Penerapan |
|---|---|
| Akses customer | Tanpa login, via **token acak 256-bit** (`secrets.token_urlsafe(32)`), dikirim hanya lewat email. |
| Penyimpanan token | Hanya `sha256(token)` yang disimpan di DB; kebocoran DB tidak membocorkan link aktif. |
| Masa berlaku | Signing 72 jam, payment 24 jam (bisa diatur). Resend membuat token baru dan mematikan token lama. |
| Data yang terekspos | Endpoint publik hanya mengembalikan field yang diperlukan (whitelist field), bukan dokumen utuh. |
| Brute force | `@rate_limit` pada endpoint guest. |
| Webhook | Verifikasi HMAC-SHA256 dengan perbandingan *constant-time* (`hmac.compare_digest`). |
| Race condition | `SELECT ... FOR UPDATE` pada agreement, payment link, dan attempt. |
| Integritas dokumen | `document_hash` SHA-256 isi order saat tanda tangan; dicek ulang sebelum pembayaran. |
| Permission internal | Role-based (Sales User / Sales Manager / Accounts User) + `has_permission` per owner. |
| Audit | Order Activity Log tidak bisa diubah user biasa; payload webhook disimpan mentah. |
| Input | Validasi panjang & format; gambar tanda tangan dibatasi tipe `image/png` dan ukuran. |
| Transport | Produksi wajib HTTPS (link berisi token). |

---

## 19. Struktur Kode Aplikasi

```
apps/sales_esign/                       ← repo GitHub
├── README.md                            ← ringkasan + cara instalasi + demo
├── docs/
│   ├── FSD.md
│   ├── SETUP-GUIDE.md
│   └── TECHNICAL-DESIGN.md              ← dokumen ini
├── pyproject.toml
├── license.txt
└── sales_esign/
    ├── hooks.py                         ← doc_events, scheduler, fixtures
    ├── install.py                       ← after_install: default settings, Mode of Payment, email template
    ├── exceptions.py                    ← InvalidTokenError, LinkExpiredError, InvalidStateError, ...
    ├── utils/
    │   ├── tokens.py                    ← generate_token, hash_token
    │   ├── hashing.py                   ← compute_document_hash (canonical JSON)
    │   └── activity.py                  ← log_event()
    ├── overrides/
    │   ├── sales_order.py               ← handler doc_events Sales Order
    │   └── payment_entry.py             ← handler on_cancel Payment Entry
    ├── services/
    │   ├── agreement_service.py         ← create / sign / reject / cancel / resend
    │   ├── payment_service.py           ← create link / initiate / process webhook / create PE
    │   └── notification_service.py      ← kirim email
    ├── gateways/
    │   ├── base.py                      ← PaymentGateway interface
    │   └── simulated.py                 ← SimulatedGateway
    ├── api/
    │   ├── public.py                    ← endpoint guest (token)
    │   ├── gateway.py                   ← webhook + simulate_result
    │   └── internal.py                  ← endpoint untuk user login
    ├── tasks.py                         ← job scheduler (expiry, timeout)
    ├── sales_esign/                     ← module (Sales Esign)
    │   ├── doctype/
    │   │   ├── sales_agreement/
    │   │   ├── payment_link/
    │   │   ├── payment_attempt/
    │   │   ├── order_activity_log/
    │   │   └── sales_e_sign_settings/
    │   └── workspace/sales_e_sign/
    ├── fixtures/
    │   ├── custom_field.json
    │   └── email_template.json
    ├── www/
    │   ├── sign.html / sign.py
    │   └── pay/
    │       ├── index.html / index.py
    │       └── gateway.html / gateway.py
    ├── templates/emails/                ← isi email (Jinja)
    ├── public/js/
    │   ├── sales_order.js               ← tombol & indikator di form SO
    │   ├── sign.js / pay.js
    └── tests/
        ├── test_agreement_flow.py
        ├── test_payment_flow.py
        └── test_order_changes.py
```

**Prinsip pembagian kode**
- `api/` hanya menangani input/output HTTP & permission.
- `services/` berisi business logic, bisa dipanggil dari API, hook, scheduler, maupun test.
- `doctype/*/*.py` berisi validasi tingkat dokumen dan transisi status (`assert_signable()`, `mark_signed()`, dsb.).
- `gateways/` memisahkan detail penyedia pembayaran dari business logic.

---

## 20. Testing & Skenario Uji

### 20.1 Automated Test

Dijalankan dengan:

```bash
bench --site site.localhost set-config allow_tests true
bench --site site.localhost run-tests --app sales_esign
```

| ID | Skenario | Hasil yang diharapkan |
|---|---|---|
| T-01 | Submit SO dengan customer ber-email | Agreement `Pending`, SO `agreement_status = Pending`, email masuk queue |
| T-02 | Submit SO tanpa email customer | Submit gagal (BR-SO-01) |
| T-03 | Buka agreement dengan token valid | Status `Viewed`, log tercatat |
| T-04 | Token salah | `InvalidTokenError` |
| T-05 | Token expired | `LinkExpiredError` |
| T-06 | Tanda tangan valid | Agreement `Signed`, hash terisi, Payment Link `Unpaid` dibuat |
| T-07 | Tanda tangan tanpa centang S&K / tanpa gambar | `ValidationError` |
| T-08 | Tanda tangan dua kali | Kedua kali `InvalidStateError` |
| T-09 | Tolak agreement | `Rejected`, tidak ada Payment Link |
| T-10 | Initiate payment sebelum agreement Signed | Tidak mungkin (tidak ada link) / `InvalidStateError` |
| T-11 | Webhook sukses | Payment Entry submitted, `advance_paid` SO = grand total, link `Paid`, SO `payment_status = Paid` |
| T-12 | Webhook sukses dikirim dua kali | Hanya **satu** Payment Entry |
| T-13 | Webhook HMAC salah | `InvalidSignatureError`, tidak ada perubahan |
| T-14 | Webhook amount berbeda | Attempt `Failed` "Amount mismatch", link tetap `Unpaid` |
| T-15 | Webhook gagal 5× | Link `Cancelled`, Sales Rep dinotifikasi |
| T-16 | Update Items setelah Signed | Agreement lama `Cancelled`, link `Cancelled`, agreement baru `Pending` |
| T-17 | Cancel SO sebelum bayar | Agreement & link `Cancelled` |
| T-18 | Cancel SO setelah bayar | Ditolak |
| T-19 | Scheduler expiry | Agreement / link lewat waktu → `Expired` |
| T-20 | Resend signing link | Token lama tidak valid, token baru valid |

### 20.2 Skenario Demo Manual (UAT)

1. Login sebagai Sales Rep → buat Customer (dengan email) → buat Sales Order → Submit.
2. Lihat section *E-Signature & Payment* → status **Pending**. Klik **Copy Signing Link** (atau lihat Email Queue).
3. Buka link di jendela incognito → review → tanda tangan → **Tanda Tangani**.
4. Kembali ke SO → status **Signed**, **Link Sent**.
5. Buka link pembayaran → **Bayar Sekarang** → gateway simulasi → **Simulasikan Gagal** → lihat attempt gagal.
6. Coba lagi → **Simulasikan Berhasil**.
7. SO → **Paid**; buka Payment Entry yang terbentuk; cek General Ledger.
8. Buat SO kedua → Update Items setelah tanda tangan → lihat agreement diganti otomatis.
9. Buka **Order Activity Log** untuk melihat seluruh jejak.

---

## 21. Instalasi & Demo

### 21.1 Prasyarat
- Frappe Bench dengan Frappe v15 + ERPNext v15 terpasang.
- Site dengan ERPNext yang sudah menyelesaikan Setup Wizard (Company, Fiscal Year, Chart of Accounts).

### 21.2 Instalasi

```bash
cd frappe-bench
bench get-app https://github.com/<username>/sales_esign
bench --site <site> install-app sales_esign
bench --site <site> migrate
bench start
```

`after_install` otomatis:
- Membuat **Mode of Payment** "Online Payment" (jika belum ada) dan menghubungkannya ke akun Bank default Company.
- Mengisi **Sales E-Sign Settings** default + `webhook_secret` acak.
- Memasang custom field Sales Order & email template (fixtures).

### 21.3 Data Demo (opsional)

```bash
bench --site <site> execute sales_esign.demo.create_demo_data
```

Membuat 1 customer ber-email, 2 item, dan 1 Sales Order draft.

### 21.4 Akses

| | URL |
|---|---|
| Desk | `http://<site>:8000/app/sales-order` |
| Signing | `http://<site>:8000/sign?token=...` |
| Payment | `http://<site>:8000/pay?token=...` |

---

## 22. Asumsi

1. Pelanggan **tidak** memiliki akun ERP; akses hanya via link email ber-token.
2. Satu Sales Order = satu agreement aktif = satu pembayaran **lunas** (tanpa cicilan / DP).
3. Mata uang tunggal **IDR**; pajak mengikuti template pajak ERPNext.
4. Sales Representative = user dengan role `Sales User`; pemilik (owner) SO dianggap Sales Rep yang bertanggung jawab.
5. Syarat & ketentuan berasal dari Settings (bisa juga dari `Terms and Conditions` ERPNext di SO jika diisi — prioritas SO).
6. Pembayaran dicatat sebagai **advance** terhadap Sales Order; Sales Invoice dibuat kemudian lewat proses ERPNext normal dan advance dialokasikan ke invoice.
7. Refund berada di luar cakupan; pembatalan order yang sudah dibayar harus melalui pembatalan Payment Entry oleh Accounts.
8. E-signature yang dibuat adalah tanda tangan elektronik sederhana (tidak tersertifikasi) — memadai untuk tujuan tes dan dapat ditingkatkan ke penyedia tersertifikasi.
9. Gateway pembayaran disimulasikan; nominal yang "dibayar" dianggap masuk ke akun Bank yang dipetakan pada Mode of Payment.
10. Zona waktu sistem mengikuti System Settings (Asia/Jakarta).

---

## 23. Pengembangan Selanjutnya

- Integrasi **Midtrans / Xendit** (adapter sudah disiapkan).
- Integrasi penyedia **tanda tangan tersertifikasi** (Privy / VIDA / Peruri) + OTP verifikasi.
- Pembayaran **DP / cicilan** (Payment Schedule ERPNext).
- Notifikasi **WhatsApp**.
- Auto-create **Sales Invoice** setelah lunas.
- Dashboard chart konversi: Submitted → Signed → Paid, rata-rata waktu tanda tangan & bayar.
- Pengingat otomatis (reminder) H-1 sebelum link kedaluwarsa.
- Refund flow.

---

## 24. Glosarium

| Istilah | Arti |
|---|---|
| **DocType** | Definisi tipe dokumen di Frappe (setara model + tabel + form). |
| **Sales Order (SO)** | Dokumen pesanan penjualan ERPNext. |
| **Submit** | Mengunci dokumen di Frappe (`docstatus = 1`). |
| **Update Items** | Fitur ERPNext untuk mengubah item SO yang sudah submitted. |
| **Payment Entry (PE)** | Dokumen pencatatan pembayaran di ERPNext yang membentuk jurnal akuntansi. |
| **Advance** | Pembayaran diterima sebelum invoice dibuat. |
| **Token** | String acak rahasia di URL sebagai pengganti login. |
| **HMAC** | Tanda tangan kriptografis pesan untuk memastikan webhook berasal dari gateway yang sah. |
| **Idempotent** | Request yang sama diproses berkali-kali tetap menghasilkan efek yang sama (tidak ganda). |
| **Webhook** | Panggilan HTTP dari sistem eksternal (gateway) untuk memberi tahu hasil suatu proses. |
| **Document hash** | Sidik jari SHA-256 dari isi order; berubah sedikit saja maka hash berubah. |
