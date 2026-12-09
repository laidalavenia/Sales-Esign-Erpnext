# Test Scenarios — Sales Order E-Signature & Payment (`sales_esign`)

| | |
|---|---|
| Aplikasi | `sales_esign` (Frappe 15.92 / ERPNext 15.92) |
| Site | `http://site.localhost:8000` |
| Jenis test | Manual functional / UAT (end-to-end) |
| Referensi | `FSD.md`, `TECHNICAL-DESIGN.md`, `SETUP-GUIDE.md` |

---

## Daftar Isi

1. [Aktor & Akun](#1-aktor--akun)
2. [Persiapan (Pre-condition)](#2-persiapan-pre-condition)
3. [Ringkasan Test Case](#3-ringkasan-test-case)
4. [Test Case Detail](#4-test-case-detail)
5. [Rekap Hasil](#5-rekap-hasil)
6. [Catatan](#6-catatan)

---

## 1. Aktor & Akun

| Kode | Aktor | Nama | Akun / Cara akses | Role |
|---|---|---|---|---|
| **ADM** | Administrator | Administrator | `Administrator` | System Manager |
| **SR** | Sales Rep | **Rina** | `rina.sales@example.com` / `Test@12345` | Sales User |
| **SM** | Sales Manager | **Dedi Manager** | `dedi.manager@example.com` / `Test@12345` | Sales Manager, Sales User |
| **ACC** | Accounting | **Sari Finance** | `sari.finance@example.com` / `Test@12345` | Accounts User, Accounts Manager |
| **CUST** | Customer (tidak login) | **Andi Wijaya** (PT Graha Sehat Sentosa) | Browser **Incognito / Private Window** | Guest |

> Customer selalu diuji di **jendela Incognito** agar benar-benar sebagai Guest (tidak memakai sesi login Desk).

---

## 2. Persiapan (Pre-condition)

**Pre-condition** = data dan kondisi yang **harus sudah ada sebelum** test case dijalankan. Bagian ini dikerjakan **sekali** di awal, berurutan PRE-01 → PRE-05. Setiap langkah menyebut DocType, URL, tab/section, field, dan nilai yang diisi.

### Ringkasan Data Uji

| Jenis | Data | Nilai |
|---|---|---|
| Company | Company | `PT. Personal Project` (IDR) — sudah ada |
| User | Sales Rep | Rina — `rina.sales@example.com` |
| User | Sales Manager | Dedi Manager — `dedi.manager@example.com` |
| User | Accounting | Sari Finance — `sari.finance@example.com` |
| Customer | Customer utama | `PT Graha Sehat Sentosa` — contact Andi Wijaya, `081287654321` |
| Customer | **`<email customer>`** | `andi.wijaya@example.com` (default `demo.py`) **atau** `laidalavenia123+customer@gmail.com` jika memakai PRE-01b |
| Customer | Customer tanpa email | `CV Maju Bersama` |
| Item | Water Purifier | `WP-STD-01` Water Purifier Standard — Rp 5.000.000 |
| Item | Air Purifier | `AP-ROOM-01` Air Purifier Room — Rp 3.500.000 |
| Pajak | Template | `Indonesia Tax - PPP` (VAT 10%) — sudah ada |
| Sales Order | SO standar | 1 × WP-STD-01 + 1 × AP-ROOM-01 → Net 8.500.000 + VAT 850.000 = **Rp 9.350.000** |
| Penanda tangan | Nama di `/sign` | `Andi Wijaya` |
| Alasan tolak | TC-10 | `Harga belum sesuai penawaran` |
| Pembayaran | Akun bank | `1121.001 - Bank Online Payment - PPP` (Mode of Payment `Online Payment`) — sudah ada |

> Domain `example.com` dipakai agar tidak ada email terkirim ke alamat sungguhan.

---

### Cara cepat: data uji otomatis

PRE-02 s/d PRE-04 (User, Customer + Contact, Item) dapat dibuat sekaligus dengan script — aman dijalankan berulang (data yang sudah ada dilewati):

```bash
bench --site site.com execute sales_esign.demo.create_demo_data
```

Jika memakai script, cukup kerjakan **PRE-01** lalu lanjut ke test case. Langkah manual PRE-02 s/d PRE-04 di bawah tetap berlaku sebagai alternatif / acuan pengecekan.

---

### PRE-01 — Sinkronisasi kode ↔ database & cek konfigurasi

**Aktor:** ADM (terminal + browser login `Administrator`).

| Step | Lokasi | Action | Expected |
|---|---|---|---|
| 1 | Terminal, folder `frappe-bench` | `bench --site site.com migrate` | Selesai tanpa error |
| 2 | Terminal | `bench --site site.com clear-cache` | — |
| 3 | Terminal | `bench start` (jika belum berjalan) | `http://site.localhost:8000` bisa dibuka |
| 4 | Browser | Hard refresh (Cmd/Ctrl + Shift + R) | — |
| 5 | `/app/sales-e-sign-settings` | Periksa nilai (tidak perlu diubah) | Default Terms and Conditions: 5 poin; Signing Link Validity (Hours) `72`; Payment Link Validity (Hours) `24`; Max Payment Attempts `5`; Mode of Payment `Online Payment`; Payment Gateway `Simulated`; Webhook Secret terisi (`*****`) |
| 6 | `/app/mode-of-payment/Online Payment` | Periksa | Type `Bank`; tabel Accounts: Company `PT. Personal Project` → Default Account `1121.001 - Bank Online Payment - PPP` |
| 7 | `/app/system-settings` → section *Scheduler* | Periksa | **Enable Scheduler** ✅ |

---

### PRE-01b — (Opsional) Uji email sungguhan

Lewati bagian ini jika cukup memeriksa **Email Queue**. Jika ingin email benar-benar diterima:

| Step | Lokasi | Field / Action | Isi |
|---|---|---|---|
| 1 | Akun Google **`laida.vanida@gmail.com`** (Sender) | Security → aktifkan 2-Step Verification → **App passwords** | Buat App Password (16 karakter) |
| 2 | `/app/email-account/new` | **Email Address** | `laida.vanida@gmail.com` (Sender) |
| 3 | | **Email Account Name** | `Sales E-Sign Outgoing` |
| 3a | | **Company** | `PT. Personal Project` |
| 4 | | **Service** | `GMail` |
| 5 | | **Password** | App Password step 1 |
| 6 | | **Enable Outgoing** / **Default Outgoing** | ✅ / ✅ |
| 7 | | **Enable Incoming** | ❌ → **Save** |
| 8 | `/app/contact/Andi Wijaya-PT Graha Sehat Sentosa` → tabel **Email IDs** | Email ID (Is Primary ✅) → Save; lalu buka Customer `PT Graha Sehat Sentosa` → Save (memperbarui Email Id customer) | `laidalavenia123+customer@gmail.com` |
| 9 | Terminal (opsional, kirim segera) | `bench --site site.com send-pending-emails` | Email Queue berstatus **Sent** |

> Email **penerima** tidak diatur di Email Account, melainkan di **Contact** customer (step 8). Sales Order mengambilnya ke field *Contact Email*.
>
> **Sender** = Email Account outgoing yang dibuat di step 2–7; semua email aplikasi (link tanda tangan, link bayar, notifikasi, bukti bayar) dikirim **dari** alamat ini. Disarankan memakai Gmail aktif **lain** (berperan sebagai email perusahaan). Jika hanya punya satu, `laidalavenia123@gmail.com` boleh menjadi pengirim sekaligus penerima (`+customer`) — email tetap masuk inbox.
>
> *Plus addressing* (`+customer`) tetap masuk ke inbox `laidalavenia123@gmail.com`. Link di email mengarah ke `http://site.localhost:8000`, jadi dibuka di laptop yang menjalankan bench.

---

### PRE-02 — Membuat User (DocType **User**)

**Aktor:** ADM. Ulangi untuk ketiga user pada tabel nilai di bawah.

| Step | Lokasi | Action / Field | Isi |
|---|---|---|---|
| 1 | `/app/user/new` | Buka form User baru | — |
| 2 | Tab **User Details** | **Email** | lihat tabel nilai |
| 3 | Tab **User Details** | **First Name** | lihat tabel nilai |
| 4 | Tab **User Details** | **Last Name** | lihat tabel nilai |
| 5 | Tab **User Details** | **Send Welcome Email** | ❌ (hilangkan centang) |
| 6 | — | Klik **Save** | User tersimpan |
| 7 | Tab **Roles & Permissions** | **Role Profile** | *(kosong)* |
| 8 | Tab **Roles & Permissions** | Checkbox **Roles** | centang **hanya** role di tabel nilai |
| 9 | Tab **Roles & Permissions** | **Module Profile** / daftar module | *(kosong)* / biarkan semua module tercentang |
| 10 | Tab **Settings** | **Set New Password** | `Test@12345` |
| 11 | Tab **Settings** | **User Type** | pastikan `System User` |
| 12 | — | Klik **Save** | Tersimpan tanpa error |

**Tabel nilai**

| Email | First Name | Last Name | Roles (dicentang) |
|---|---|---|---|
| `rina.sales@example.com` | Rina | *(kosong)* | Sales User |
| `dedi.manager@example.com` | Dedi | Manager | Sales Manager, Sales User |
| `sari.finance@example.com` | Sari | Finance | Accounts User, Accounts Manager |

**Expected:** ketiga user bisa login di jendela browser lain dengan password `Test@12345`.

---

### PRE-03 — Membuat Customer (DocType **Customer**, otomatis membuat **Contact**)

**Aktor:** ADM.

**3a. PT Graha Sehat Sentosa (punya email)**

| Step | Lokasi | Action / Field | Isi |
|---|---|---|---|
| 1 | `/app/customer/new` | Muncul dialog **Quick Entry** (jangan klik *Edit Full Form*) | — |
| 2 | Dialog | **Customer Name** | `PT Graha Sehat Sentosa` |
| 3 | Dialog | **Customer Type** | `Company` |
| 4 | Dialog | **Customer Group** | `Commercial` |
| 5 | Dialog | **Territory** | `Indonesia` |
| 6 | Dialog → *Primary Contact Details* | **Email Id** | `andi.wijaya@example.com` |
| 7 | Dialog → *Primary Contact Details* | **Mobile Number** | `081287654321` |
| 8 | Dialog → *Primary Address Details* | semua field | *(kosong)* |
| 9 | — | Klik **Save** | Customer tersimpan |

**Expected:** buka Customer → tab **Address & Contact** → ada Contact dengan email `andi.wijaya@example.com` (Is Primary Contact). Field **Customer Primary Contact** terisi.

> Nama contact otomatis mengikuti nama customer. Untuk menamai **Andi Wijaya**, buka Contact tersebut → First Name `Andi`, Last Name `Wijaya` → Save (opsional, tidak memengaruhi test).

**3b. CV Maju Bersama (tanpa email)**

| Step | Lokasi | Field | Isi |
|---|---|---|---|
| 1 | `/app/customer/new` (Quick Entry) | **Customer Name** | `CV Maju Bersama` |
| 2 | Dialog | **Customer Type** | `Company` |
| 3 | Dialog | **Customer Group** | `Commercial` |
| 4 | Dialog | **Territory** | `Indonesia` |
| 5 | Dialog | **Email Id**, **Mobile Number**, alamat | *(semua kosong)* |
| 6 | — | **Save** | Customer tersimpan **tanpa** Contact |

---

### PRE-04 — Membuat Item (DocType **Item**)

**Aktor:** ADM. Ulangi untuk kedua item.

| Step | Lokasi | Field | Isi |
|---|---|---|---|
| 1 | `/app/item/new` | Jika muncul dialog Quick Entry → klik **Edit Full Form** | — |
| 2 | Tab **Details** | **Item Code** | lihat tabel nilai |
| 3 | Tab **Details** | **Item Name** | lihat tabel nilai |
| 4 | Tab **Details** | **Item Group** | `Products` |
| 5 | Tab **Details** | **Default Unit of Measure** | `Nos` |
| 6 | Tab **Details** | **Maintain Stock** | ❌ (hilangkan centang) |
| 7 | Tab **Details** | **Standard Selling Rate** | lihat tabel nilai |
| 8 | — | **Save** | Item tersimpan |

**Tabel nilai**

| Item Code | Item Name | Standard Selling Rate |
|---|---|---|
| `WP-STD-01` | Water Purifier Standard | `5000000` |
| `AP-ROOM-01` | Air Purifier Room | `3500000` |

**Expected:** `/app/item-price?item_code=WP-STD-01` → ada Item Price `Standard Selling` Rp 5.000.000 (dibuat otomatis dari Standard Selling Rate). *Maintain Stock* dimatikan agar Sales Order tidak membutuhkan stok / warehouse.

---

### PRE-05 — Cara membuat "SO standar" (DocType **Sales Order**)

Bagian ini **bukan** dikerjakan sekarang, tetapi resep yang dipakai berulang oleh test case yang menyebut "**buat SO standar**".

**Aktor:** SR (Rina) — login sebagai `rina.sales@example.com` (agar Rina menjadi pemilik SO dan penerima notifikasi).

| Step | Lokasi | Field / Action | Isi |
|---|---|---|---|
| 1 | `/app/sales-order/new` | Form Sales Order baru | — |
| 2 | Tab **Details** | **Customer** | `PT Graha Sehat Sentosa` |
| 3 | Tab **Details** | **Date** | hari ini (default) |
| 4 | Tab **Details** | **Delivery Date** | hari ini + 7 hari — **tidak terisi otomatis**; isi sebelum menambah item agar tersalin ke setiap baris Items (Delivery Date per baris wajib) |
| 5 | Tab **Details** → tabel **Items**, baris 1 | **Item Code** / **Quantity** / **Rate** | `WP-STD-01` / `1` / `5.000.000` (terisi otomatis dari price list) |
| 6 | Tabel **Items**, baris 2 (klik *Add Row*) | **Item Code** / **Quantity** / **Rate** | `AP-ROOM-01` / `1` / `3.500.000` |
| 7 | Tab **Details** → section *Taxes and Charges* | **Sales Taxes and Charges Template** | `Indonesia Tax - PPP` |
| 8 | Tab **Address & Contact** | **Contact Email** | terisi otomatis `andi.wijaya@example.com` (cek saja) |
| 9 | — | Klik **Save** | Tersimpan sebagai Draft; Workflow State `Draft` |
| 10 | Tab **Details** → section *Totals* | Periksa | Total `8.500.000`; Total Taxes and Charges `850.000`; **Grand Total `9.350.000`** |
| 11 | Tab **Terms** → section **E-Signature & Payment** (di bawah *Terms and Conditions Details*) | Periksa | Agreement Status `Not Sent`; Payment Status `Not Applicable` |

> Field custom **E-Signature & Payment** berada di tab **Terms** karena disisipkan setelah field `terms`.
>
> **Approval workflow:** Sales Order memakai workflow **Sales Order Approval**. Tombol *Submit* diganti menu **Actions**: Rina → *Submit for Approval*, lalu Dedi (Sales Manager) → *Approve* (SO ter-submit dan Sales Agreement otomatis dibuat). Setiap TC yang menyebut "Submit / Approve" mengikuti alur ini.

---

## 3. Ringkasan Test Case

| ID | Skenario | Aktor | Prioritas |
|---|---|---|---|
| TC-01 | SO disetujui (workflow) → Sales Agreement dibuat & link tanda tangan dikirim | SR (Rina), SM (Dedi) | High |
| TC-02 | Submit for Approval ditolak jika customer tidak punya email | SR (Rina) | High |
| TC-03 | Customer membuka link tanda tangan → status Viewed | CUST (Andi) | High |
| TC-04 | Validasi form tanda tangan | CUST (Andi) | Medium |
| TC-05 | Customer menandatangani → Signed, PDF, Payment Link dibuat | CUST (Andi) | High |
| TC-06 | Print Format Sales Agreement di Desk | SR (Rina) | Medium |
| TC-07 | Pembayaran gagal → bisa dicoba ulang | CUST (Andi) | High |
| TC-08 | Pembayaran berhasil → Payment Entry otomatis | CUST (Andi), ACC (Sari) | High |
| TC-09 | Link pembayaran setelah lunas / gateway diklik ulang (idempotent) | CUST (Andi) | High |
| TC-10 | Customer menolak perjanjian | CUST (Andi), SR (Rina) | High |
| TC-11 | Update Items setelah ditandatangani (belum bayar) → agreement baru | SM (Dedi), CUST (Andi) | High |
| TC-12 | Update Items / Cancel SO setelah lunas → ditolak | SM (Dedi) | High |
| TC-13 | Cancel Payment Entry → status kembali & Resend Payment Link | ACC (Sari), SR (Rina) | Medium |
| TC-14 | Cancel SO sebelum bayar → agreement & link dibatalkan | SR (Rina), CUST (Andi) | High |
| TC-15 | Resend / Copy Signing Link → link lama tidak berlaku | SR (Rina), CUST (Andi) | Medium |
| TC-16 | Link tanda tangan kedaluwarsa (scheduler) | ADM (Administrator), SR (Rina) | Medium |
| TC-17 | Batas maksimal percobaan bayar | CUST (Andi), SR (Rina) | Medium |
| TC-18 | Link / token tidak valid | CUST (Andi) | Medium |
| TC-19 | Hak akses (permission) | SR (Rina), Guest | High |
| TC-20 | Keamanan webhook (HMAC) | ADM (Administrator) | High |
| TC-21 | Workspace & Number Card | SM (Dedi) | Low |
| TC-22 | Approval workflow: Reject, Revise, self-approval | SR (Rina), SM (Dedi) | High |

---

## 4. Test Case Detail

Format kolom: **Step** · **Aktor** · **Action** · **Test Data** · **Expected Result** · **Actual** · **Status (Pass/Fail)**.

---

### TC-01 — SO disetujui (workflow) → Sales Agreement dibuat & link tanda tangan dikirim

**Pre-condition:** PRE-01 s/d PRE-04 selesai. Login sebagai **SR (Rina)** (`rina.sales@example.com`).

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | `/app/sales-order/new` → isi SO standar → **Save** | PRE-05 | SO tersimpan Draft, mis. `SAL-ORD-2026-00001`. Tab **Terms** → section **E-Signature & Payment** menampilkan Agreement Status `Not Sent`, Payment Status `Not Applicable` | | |
| 2 | SR (Rina) | Klik **Actions → Submit for Approval** | — | Workflow State `Pending Approval`; SO masih Draft (belum submit); belum ada Sales Agreement | | |
| 2a | SR (Rina) | Coba buka menu **Actions** lagi | — | Tidak ada aksi **Approve** untuk Rina (hanya Sales Manager) | | |
| 2b | SM (Dedi) | Login **SM (Dedi)** (`dedi.manager@example.com`) → buka SO → **Actions → Approve** → konfirmasi | — | Workflow State `Approved`; SO **Submitted** (status *To Deliver and Bill*) tanpa error | | |
| 3 | SR (Rina) | Reload SO, buka tab **Terms** → section **E-Signature & Payment** | — | Agreement Status = `Pending`; Sales Agreement = `AGR-2026-00001`; Payment Status = `Not Applicable`; headline oranye **"Waiting for customer signature"** *(artinya: Menunggu tanda tangan customer)* | | |
| 4 | SR (Rina) | Klik link `AGR-2026-00001` | — | Sales Agreement: Status `Pending`, Customer `PT Graha Sehat Sentosa`, Customer Email `<email customer>`, Sales Person `rina.sales@example.com`, Grand Total `Rp 9.350.000`, Expires At = submit + 72 jam, Document Hash terisi (64 karakter), Terms terisi, Sent At terisi. Section Signature **tidak tampil** | | |
| 5 | SR (Rina) | Di SO klik **E-Sign → View Activity Log** | — | Order Activity Log berisi `Agreement Created` (to_status Pending) dan `Signing Link Sent` (message = email customer) | | |
| 6 | SR (Rina) | Lihat timeline (bawah form SO) | — | Ada comment info `Agreement Created — Sales Agreement AGR-2026-00001` dan `Signing Link Sent …` | | |
| 7 | ADM (Administrator) | `/app/email-queue` | — | Ada email ke `<email customer>`, subject **"Order Agreement SAL-ORD-2026-00001 Awaits Your Signature"** *(artinya: Perjanjian Pesanan SAL-ORD-2026-00001 Menunggu Tanda Tangan Anda)*, reference `Sales Agreement AGR-2026-00001` | | |
| 8 | SR (Rina) | Cek list `/app/sales-order` | — | Kolom **Agreement Status** & **Payment Status** tampil; filter Agreement Status tersedia di bar atas | | |

> SO ini (`SAL-ORD-2026-00001`) dipakai lagi di TC-03 s/d TC-09, TC-12, TC-13.

---

### TC-02 — Submit for Approval ditolak jika customer tidak punya email

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | Buat SO seperti SO standar tetapi Customer = `CV Maju Bersama` → Save | Customer `CV Maju Bersama` | Draft tersimpan; Contact Email kosong | | |
| 2 | SR (Rina) | **Actions → Submit for Approval** | — | Ditolak dengan pesan ****"The customer has no email address. Add one so the signing link can be sent."** *(artinya: Customer tidak memiliki email. Tambahkan email agar link tanda tangan dapat dikirim.)***; Workflow State tetap `Draft`; tidak ada Sales Agreement baru | | |

---

### TC-03 — Customer membuka link tanda tangan → Viewed

**Pre-condition:** TC-01 selesai. Link asli ada di email (Email Queue) dalam bentuk terenkode, sehingga untuk pengujian link diambil lewat tombol **Copy Signing Link** (membuat token baru, link lama otomatis tidak berlaku — lihat TC-15).

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | Di `SAL-ORD-2026-00001` klik **E-Sign → Copy Signing Link** → **Yes** | — | Alert "copied"; link format `http://site.localhost:8000/sign?token=<43 karakter>` | | |
| 2 | CUST (Andi) | Buka link di **Incognito** | link step 1 | Halaman **"Order Agreement"** *(artinya: Perjanjian Pesanan)* tanpa login. Menampilkan: Agreement No. `AGR-2026-00001`, Order No., Customer `PT Graha Sehat Sentosa`, Order Date, tabel item (2 baris: Water Purifier Standard, Air Purifier Room), Total 8.500.000, VAT 850.000, **Grand Total Rp 9.350.000**, Terms and Conditions, kotak tanda tangan kosong **"(Not signed yet)"** *(artinya: (Belum ditandatangani))*, form **Full Name** + kotak **Signature** + checkbox *"I have read and agree to the terms and conditions"* + tombol **Reject** *(Tolak)*, **Sign** *(Tanda Tangani)*, **Print / Save as PDF** *(Cetak / Simpan PDF)* | | |
| 3 | SR (Rina) | Reload `AGR-2026-00001` di Desk | — | Status `Viewed`, Viewed At terisi | | |
| 4 | SR (Rina) | Reload SO | — | Agreement Status `Viewed`; headline **"Customer has opened the agreement, waiting for signature"** *(artinya: Customer sudah membuka perjanjian…)* | | |
| 5 | SR (Rina) | View Activity Log | — | Ada `Agreement Viewed` (Pending → Viewed, actor type Customer) | | |
| 6 | CUST (Andi) | Refresh halaman `/sign` | — | Halaman tetap tampil; tidak ada log `Agreement Viewed` kedua | | |

---

### TC-04 — Validasi form tanda tangan

**Pre-condition:** halaman `/sign` dari TC-03 masih terbuka (CUST).

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Isi nama, centang S&K, **tanpa** menggambar tanda tangan → **Sign** *(Tanda Tangani)* | Nama `Andi Wijaya` | Pesan **"Signature is required."** *(artinya: Tanda tangan wajib diisi.)*; tidak ada request tersimpan | | |
| 2 | CUST (Andi) | Gambar tanda tangan, **jangan** centang S&K → **Sign** *(Tanda Tangani)* | — | Pesan **"You must agree to the terms and conditions."** *(artinya: Anda harus menyetujui syarat & ketentuan.)* | | |
| 3 | CUST (Andi) | Nama diisi 2 huruf, gambar tanda tangan, centang S&K → **Sign** *(Tanda Tangani)* | Nama `Bu` | Pesan **"Full name is required (3–140 characters)."** *(artinya: Nama lengkap wajib diisi (3–140 karakter).)*; status agreement tetap `Viewed` | | |
| 4 | CUST (Andi) | Klik **Clear** *(Hapus)* di kotak tanda tangan | — | Kotak tanda tangan kosong kembali | | |

---

### TC-05 — Customer menandatangani → Signed, PDF, Payment Link

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Isi Nama, gambar tanda tangan, centang S&K → **Sign** *(Tanda Tangani)* | Nama `Andi Wijaya` | Diarahkan otomatis ke halaman **Order Payment** *(Pembayaran Pesanan)* (`/pay?token=…`) | | |
| 2 | CUST (Andi) | Periksa halaman `/pay` | — | Halaman **Order Payment** *(Pembayaran Pesanan)*: Order No., Customer, **Amount Due** *(Total Tagihan)* **Rp 9.350.000**, Status `Unpaid`, **Valid Until** *(Berlaku s/d, +24 jam)*, **Attempts Left** *(Sisa Percobaan)* `5`, tombol **Pay Now** *(Bayar Sekarang)* | | |
| 3 | SR (Rina) | Buka `AGR-2026-00001` | — | Status `Signed`; section **Signature** tampil: Signer Name `Andi Wijaya`, Signed At, Signer IP, gambar tanda tangan, **Signed PDF** terisi (`AGR-2026-00001-signed.pdf`), Signer Device terisi | | |
| 4 | SR (Rina) | Klik file Signed PDF | — | PDF terbuka: isi perjanjian + gambar tanda tangan + stempel **SIGNED** *(ditandatangani)* + IP & hash | | |
| 5 | SR (Rina) | Buka SO → sidebar **Attachments** | — | `AGR-2026-00001-signed.pdf` ikut ter-attach di SO | | |
| 6 | SR (Rina) | Lihat section E-Signature & Payment di SO | — | Agreement Status `Signed`; Payment Status `Link Sent`; Payment Link `PL-2026-00001`; headline biru **"Agreement signed, waiting for payment"** *(artinya: Perjanjian ditandatangani, menunggu pembayaran)* | | |
| 7 | SR (Rina) | Buka `PL-2026-00001` | — | Status `Unpaid`, Amount 9.350.000, Customer Email, Sales Person `rina.sales@example.com` (fetch), Gateway `Simulated`, Attempt Count 0 | | |
| 8 | SR (Rina) | View Activity Log | — | Bertambah: `Agreement Signed`, `Payment Link Created`, `Payment Link Sent` | | |
| 9 | ADM (Administrator) | `/app/email-queue` | — | Email **"Payment for Order SAL-ORD-2026-00001"** *(artinya: Pembayaran Pesanan SAL-ORD-2026-00001)* ke customer **dengan lampiran** `AGR-2026-00001.pdf` | | |
| 10 | CUST (Andi) | Tekan **Back** ke halaman `/sign` lalu refresh | — | Pesan **"This agreement has been signed. The payment link has been sent to your email."** *(artinya: Perjanjian ini sudah ditandatangani…)*; form tanda tangan tidak tampil; dokumen menampilkan tanda tangan | | |

---

### TC-06 — Print Format di Desk

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | Buka `AGR-2026-00001` → ikon **Print** | — | Print Format default = **Print Format Sales Agreement** | | |
| 2 | SR (Rina) | Periksa preview | — | Tampilan sama dengan halaman `/sign` (header, item, total, S&K, tanda tangan, stempel DITANDATANGANI) | | |
| 3 | SR (Rina) | Klik **PDF** | — | PDF ter-download / terbuka tanpa error | | |

---

### TC-07 — Pembayaran gagal → bisa dicoba ulang

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Di `/pay` klik **Pay Now** *(Bayar Sekarang)* | — | Diarahkan ke `/pay/gateway?ref=SIM-…` berlabel **SIMULATED PAYMENT GATEWAY**; Reference, Amount 9.350.000, Status `Pending` | | |
| 2 | SR (Rina) | Buka `PL-2026-00001` → `/app/payment-attempt` | — | Payment Attempt `PA-2026-000001` status `Pending`, Gateway Reference `SIM-YYYYMMDD-XXXXXXXX`; Payment Link Attempt Count `1` | | |
| 3 | CUST (Andi) | Klik **Simulate Failed Payment** *(Simulasikan Pembayaran Gagal)* | — | Kembali ke `/pay`; alert merah **"The last payment failed: Payment declined by the bank (simulated). Please try again."** *(artinya: Pembayaran terakhir gagal: Pembayaran ditolak oleh bank (simulasi))*; Sisa Percobaan `4`; tombol Bayar tetap ada | | |
| 4 | SR (Rina) | Cek Payment Attempt & Payment Link | — | Attempt `Failed`, Failure Reason terisi, Webhook Payload terisi (JSON); Payment Link tetap `Unpaid`, Failed Attempt Count `1`; SO Payment Status tetap `Link Sent` | | |
| 5 | SR (Rina) | View Activity Log | — | `Payment Initiated`, `Payment Failed` | | |

---

### TC-08 — Pembayaran berhasil → Payment Entry otomatis

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Di `/pay` klik **Pay Now** *(Bayar Sekarang)* → di gateway klik **Simulate Successful Payment** *(Simulasikan Pembayaran Berhasil)* | — | Kembali ke `/pay` dengan alert hijau **"Payment received. Thank you!"** *(artinya: Pembayaran sudah diterima. Terima kasih!)*; Status `Paid`; tombol Bayar hilang | | |
| 2 | SR (Rina) | Buka `PL-2026-00001` | — | Status `Paid`, Paid At terisi, **Payment Entry** `ACC-PAY-2026-00001` | | |
| 3 | SR (Rina) | Buka SO | — | Payment Status `Paid`; headline hijau **"Paid"** *(artinya: Lunas)*; **Advance Paid** = 9.350.000 | | |
| 4 | ACC (Sari) | Login Sari → buka `ACC-PAY-2026-00001` | — | Submitted; Payment Type `Receive`; Party `PT Graha Sehat Sentosa`; Mode of Payment `Online Payment`; Paid To `1121.001 - Bank Online Payment - PPP`; Paid Amount 9.350.000; Reference No = Gateway Reference `SIM-…`; tabel References: Sales Order `SAL-ORD-2026-00001` allocated 9.350.000 | | |
| 5 | ACC (Sari) | Di PE klik **View → Accounting Ledger** | — | Debit `Bank Online Payment` 9.350.000; Credit akun piutang customer 9.350.000 | | |
| 6 | SR (Rina) | View Activity Log | — | `Payment Succeeded`, `Payment Entry Created` | | |
| 7 | SR (Rina) | Login Rina → ikon lonceng (Notification) | — | Notifikasi **"Sales Order SAL-ORD-2026-00001 has been paid"** *(artinya: Sales Order SAL-ORD-2026-00001 sudah dibayar)* | | |
| 8 | ADM (Administrator) | `/app/email-queue` | — | Email ke SR (Order Paid) dan email **"Payment Receipt for Order …"** *(Bukti Pembayaran)* ke `<email customer>` | | |

---

### TC-09 — Idempotency setelah lunas

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Buka lagi URL `/pay/gateway?ref=…` dari TC-08 (history browser) | — | Status `Success`; tombol simulasi **tidak tampil** | | |
| 2 | ADM (Administrator) | Jalankan curl berikut dua kali (ganti `<REF>`):<br>`curl -s -X POST http://site.localhost:8000/api/method/sales_esign.api.gateway.simulate_result -H "Content-Type: application/json" -d '{"gateway_reference":"<REF>","result":"success"}'` | ref TC-08 | Respons `{"message": {"result": "already_processed", "status": "Success"}}`; **tidak** ada Payment Entry kedua | | |
| 3 | CUST (Andi) | Refresh `/pay` | — | Tetap `Paid`, tombol Bayar tidak ada | | |

---

### TC-10 — Customer menolak perjanjian

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina), SM (Dedi) | Buat **SO standar** baru → Submit for Approval (Rina) → Approve (Dedi) | — | `SAL-ORD-2026-00002`, agreement `AGR-2026-00002` Pending | | |
| 2 | SR (Rina) | E-Sign → **Copy Signing Link** | — | Link tersalin | | |
| 3 | CUST (Andi) | Buka link (Incognito) → klik **Reject** *(Tolak)* | — | Muncul dialog **"Reject Agreement"** *(artinya: Tolak Perjanjian)* berisi kolom **"Reason for rejection"** *(Alasan penolakan)* serta tombol **Cancel** *(Batal)* dan **Reject Agreement** (merah). Bukan popup bawaan browser | | |
| 4 | CUST (Andi) | Isi alasan pendek → **Reject Agreement** | Alasan `abc` | Kolom alasan bertanda merah dengan pesan **"Please enter at least 5 characters."** *(artinya: Isi minimal 5 karakter.)*; dialog tetap terbuka; status tidak berubah | | |
| 5 | CUST (Andi) | Klik **Cancel** | — | Dialog tertutup; halaman & status agreement tidak berubah | | |
| 6 | CUST (Andi) | Klik **Reject** lagi → isi alasan → **Reject Agreement** | Alasan `Harga belum sesuai penawaran` | Halaman reload: dokumen menampilkan stempel **REJECTED** dan **"Rejected … : Harga belum sesuai penawaran"** *(artinya: Ditolak … : Harga belum sesuai penawaran)*; form tanda tangan hilang | | |
| 7 | SR (Rina) | Buka `AGR-2026-00002` | — | Status `Rejected`; section Rejection tampil: Rejection Reason, Rejected At | | |
| 8 | SR (Rina) | Buka SO | — | Agreement Status `Rejected`; headline merah | | |
| 9 | SR (Rina) | Lonceng notifikasi & Email Queue | — | Notifikasi **"Agreement AGR-2026-00002 rejected by customer"** *(artinya: Perjanjian AGR-2026-00002 ditolak customer)* berisi alasan | | |

---

### TC-11 — Update Items setelah ditandatangani (belum bayar)

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina), SM (Dedi) | Buat **SO standar** (`SAL-ORD-2026-00003`) → Submit for Approval (Rina) → Approve (Dedi) → Copy Signing Link (Rina) | — | `AGR-2026-00003` Pending | | |
| 2 | CUST (Andi) | Buka link → tanda tangani (**jangan bayar**) | Nama `Andi Wijaya` | Agreement Signed; `PL-2026-0000X` Unpaid; simpan URL `/pay` | | |
| 3 | SM (Dedi) | Login Dedi → di SO klik tombol **Update Items** (kanan atas, **bukan** tabel Items di form — tabel itu read-only setelah submit) → di dialog ubah Qty `WP-STD-01` 1 → 2 → **Update** | Qty 2 | Update berhasil; Grand Total baru **Rp 14.850.000** (Net 13.500.000 + VAT 1.350.000) | | |
| 4 | SR (Rina) | Reload SO | — | Agreement Status `Pending`; Sales Agreement = **agreement baru** (`AGR-2026-0000Y`); Payment Status `Not Applicable`; Payment Link kosong | | |
| 5 | SR (Rina) | Buka agreement lama `AGR-2026-00003` | — | Status `Cancelled`, Cancel Reason **"Sales Order changed"** *(artinya: Sales Order diubah)* | | |
| 6 | SR (Rina) | Buka agreement baru | — | Status `Pending`; **Replaces Agreement** = `AGR-2026-00003`; Grand Total 14.850.000 | | |
| 7 | SR (Rina) | Buka Payment Link lama | — | Status `Cancelled` | | |
| 8 | CUST (Andi) | Buka URL `/pay` lama dari step 2 | — | **"This payment link is no longer valid. Please contact your sales representative."** *(artinya: Link pembayaran sudah tidak berlaku. Silakan hubungi sales Anda.)*; tidak ada tombol Bayar | | |
| 9 | SR (Rina) | View Activity Log | — | `Agreement Cancelled`, `Payment Link Cancelled`, `Order Changed`, `Agreement Created`, `Signing Link Sent` | | |

---

### TC-12 — Update Items / Cancel SO setelah lunas ditolak

**Pre-condition:** `SAL-ORD-2026-00001` sudah Paid (TC-08).

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SM (Dedi) | Klik tombol **Update Items** → di dialog ubah Qty `WP-STD-01` 1 → 2 → **Update** | Qty 2 | Ditolak: **"This order has been paid and can no longer be changed."** *(artinya: Pesanan sudah dibayar dan tidak dapat diubah.)* | | |
| 2 | SM (Dedi) | Login Dedi → **Actions → Cancel** | — | Ditolak: **"This order has been paid. Cancel the Payment Entry first."** *(artinya: Pesanan sudah dibayar. Batalkan Payment Entry terlebih dahulu.)*; Workflow State tetap `Approved` | | |

---

### TC-13 — Cancel Payment Entry & Resend Payment Link

**Pre-condition:** TC-12 selesai.

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | ACC (Sari) | Buka `ACC-PAY-2026-00001` → **Cancel** | — | PE `Cancelled` | | |
| 2 | SR (Rina) | Buka `PL-2026-00001` | — | Status `Cancelled`, Cancel Reason **"Payment Entry ACC-PAY-2026-00001 cancelled"** *(artinya: Payment Entry ACC-PAY-2026-00001 dibatalkan)* | | |
| 3 | SR (Rina) | Buka SO | — | Payment Status `Cancelled`; Advance Paid 0; tombol **E-Sign → Resend Payment Link** tersedia | | |
| 4 | SR (Rina) | Klik **E-Sign → Resend Payment Link** | — | Alert **"Link sent to <email customer>"** *(artinya: Link dikirim ke <email customer>)*; Payment Status `Link Sent`; Payment Link = link **baru** `Unpaid` | | |
| 5 | SR (Rina) | View Activity Log | — | `Payment Entry Cancelled`, `Payment Link Created`, `Payment Link Resent` | | |

---

### TC-14 — Cancel SO sebelum bayar

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina), SM (Dedi) | Buat **SO standar** (`SAL-ORD-2026-0000Z`) → Submit for Approval (Rina) → Approve (Dedi) → Copy Signing Link (Rina) | — | Agreement Pending | | |
| 2 | SM (Dedi) | Login Dedi → **Actions → Cancel** | — | SO `Cancelled`; Workflow State `Cancelled` | | |
| 3 | SM (Dedi) | Cek agreement SO tsb | — | Status `Cancelled`, Cancel Reason **"Sales Order cancelled"** *(artinya: Sales Order dibatalkan)*; SO Agreement Status `Cancelled` | | |
| 4 | CUST (Andi) | Buka link dari step 1 | — | **"This link is no longer valid. Please contact your sales representative."** *(artinya: Link ini sudah tidak berlaku. Silakan hubungi sales Anda.)* | | |
| 5 | SM (Dedi) | **Amend** SO yang dicancel → Save | — | SO amendment: Workflow State `Draft`, Agreement Status `Not Sent`, Sales Agreement kosong, Payment Status `Not Applicable` (No Copy) | | |

---

### TC-15 — Resend / Copy Signing Link

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | Pada SO dengan agreement `Pending`/`Viewed` (mis. agreement baru dari TC-11) → **Copy Signing Link** → simpan sebagai *Link A* | — | Link A tersalin | | |
| 2 | SR (Rina) | **Copy Signing Link** lagi → *Link B* | — | Link B berbeda dari Link A | | |
| 3 | CUST (Andi) | Buka Link A | — | **"This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."** *(artinya: Link tidak valid atau sudah diganti. Gunakan link terbaru yang dikirim ke email Anda, atau hubungi sales Anda.)* | | |
| 4 | CUST (Andi) | Buka Link B | — | Halaman perjanjian tampil normal | | |
| 5 | SR (Rina) | **Resend Signing Link** | — | Alert **"Link sent to <email customer>"** *(artinya: Link dikirim ke <email customer>)*; email baru di Email Queue; log `Signing Link Resent` | | |
| 6 | SR (Rina) | Pada SO yang agreement-nya `Signed`/`Rejected` | — | Tombol Resend/Copy Signing Link **tidak tampil** | | |

---

### TC-16 — Link tanda tangan kedaluwarsa (scheduler)

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina), SM (Dedi) | Buat SO standar → Submit for Approval (Rina) → Approve (Dedi) → Copy Signing Link (Rina) | — | Agreement `AGR-…` Pending | | |
| 2 | ADM (Administrator) | Mundurkan masa berlaku (simulasi waktu):<br>`bench --site site.com execute frappe.db.set_value --args "['Sales Agreement', '<AGR>', 'expires_at', '2026-01-01 00:00:00']"` | `<AGR>` = nama agreement | — | | |
| 3 | ADM (Administrator) | Jalankan job scheduler:<br>`bench --site site.com execute sales_esign.tasks.expire_agreements` | — | Selesai tanpa error | | |
| 4 | SR (Rina) | Buka agreement & SO | — | Agreement `Expired`; SO Agreement Status `Expired`; tombol Resend/Copy Signing Link tersedia | | |
| 5 | SR (Rina) | Notifikasi lonceng | — | **"Signing link for … has expired"** *(artinya: Link tanda tangan … kedaluwarsa)* | | |
| 6 | CUST (Andi) | Buka link step 1 | — | **"This link has expired. Please contact your sales representative."** *(artinya: Link sudah kedaluwarsa. Silakan hubungi sales Anda.)* | | |
| 7 | SR (Rina) | **Resend Signing Link** | — | Agreement kembali `Pending`, Expires At baru (+72 jam); link baru bisa dibuka | | |

---

### TC-17 — Batas maksimal percobaan bayar

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SM (Dedi) | `/app/sales-e-sign-settings` → Max Payment Attempts = `2` → Save | 2 | Tersimpan | | |
| 2 | SR (Rina) / CUST (Andi) | Buat SO standar → Submit for Approval (Rina) → Approve (Dedi) → tanda tangani → di `/pay` lakukan **Pay Now → Simulate Failed Payment** *(Bayar → Gagal)* sebanyak 2× | — | Setelah gagal ke-2: `/pay` menampilkan **"This payment link is no longer valid. Please contact your sales representative."** *(artinya: Link pembayaran sudah tidak berlaku…)*; tombol Bayar hilang | | |
| 3 | SR (Rina) | Cek Payment Link & SO | — | Payment Link `Cancelled`, Cancel Reason **"Maximum payment attempts reached"** *(artinya: Batas percobaan pembayaran tercapai)*, Failed Attempt Count 2; SO Payment Status `Cancelled` | | |
| 4 | SR (Rina) | Notifikasi | — | **"Payment link … is Cancelled"** *(artinya: Link pembayaran … Cancelled)* | | |
| 5 | SR (Rina) | **Resend Payment Link** | — | Payment Link baru `Unpaid` dengan Failed Attempt Count 0 | | |
| 6 | SM (Dedi) | Kembalikan Max Payment Attempts = `5` | 5 | Tersimpan | | |

---

### TC-18 — Link / token tidak valid

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | CUST (Andi) | Buka `http://site.localhost:8000/sign?token=salah` | token `salah` | **"This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."** *(artinya: Link tidak valid atau sudah diganti. Gunakan link terbaru yang dikirim ke email Anda, atau hubungi sales Anda.)* | | |
| 2 | CUST (Andi) | Buka `http://site.localhost:8000/sign` (tanpa token) | — | **"This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."** *(artinya: Link tidak valid atau sudah diganti. Gunakan link terbaru yang dikirim ke email Anda, atau hubungi sales Anda.)* | | |
| 3 | CUST (Andi) | Buka `http://site.localhost:8000/pay?token=salah` | — | **"This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."** *(artinya: Link tidak valid atau sudah diganti. Gunakan link terbaru yang dikirim ke email Anda, atau hubungi sales Anda.)* | | |
| 4 | CUST (Andi) | Buka `http://site.localhost:8000/pay/gateway?ref=SIM-SALAH` | — | **"Transaction not found."** *(artinya: Transaksi tidak ditemukan.)* | | |

---

### TC-19 — Hak akses (permission)

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | `/app/sales-agreement` | — | List tampil (Read); **tidak ada** tombol *+ Add Sales Agreement* | | |
| 2 | SR (Rina) | Buka Sales Agreement | — | Semua field read-only; tidak ada tombol Save / Delete | | |
| 3 | SR (Rina) | `/app/sales-e-sign-settings` | — | Ditolak (Not Permitted) | | |
| 4 | SM (Dedi) | `/app/sales-e-sign-settings` | — | Bisa dibuka & diubah | | |
| 5 | ACC (Sari) | `/app/payment-attempt` | — | List tampil (Read, Report, Export) | | |
| 6 | Guest | `curl -s http://site.localhost:8000/api/resource/Sales%20Agreement` | — | HTTP 403 / `PermissionError` (data tidak bocor) | | |
| 7 | Guest | `curl -s -X POST http://site.localhost:8000/api/method/sales_esign.api.internal.resend_signing_link -d "sales_order=SAL-ORD-2026-00001"` | — | Ditolak (403 / login required) | | |
| 8 | SR (Rina) | `/app/permission-manager` (login ADM) → Document Type Sales Agreement | — | Sesuai tabel permission di SETUP-GUIDE §6.1 | | |

---

### TC-20 — Keamanan webhook (HMAC)

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | ADM (Administrator) | `curl -s -o /dev/null -w "%{http_code}\n" -X POST http://site.localhost:8000/api/method/sales_esign.api.gateway.webhook -H "Content-Type: application/json" -H "X-Signature: salah" -d '{"gateway_reference":"SIM-X","status":"success","amount":1}'` | signature salah | `401`; tidak ada perubahan data | | |
| 2 | ADM (Administrator) | Ulangi tanpa header `X-Signature` | — | `401` | | |
| 3 | ADM (Administrator) | `curl -s -X POST http://site.localhost:8000/api/method/sales_esign.api.gateway.simulate_result -H "Content-Type: application/json" -d '{"gateway_reference":"SIM-SALAH","result":"success"}'` | ref tidak dikenal | `404` **"Unknown gateway reference."** *(artinya: Gateway reference tidak dikenal.)* | | |

---

### TC-21 — Workspace & Number Card

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SM (Dedi) | Sidebar → **Sales E-Sign** | — | Workspace tampil: 4 Number Card (Awaiting Signature, Awaiting Payment, Paid This Month, Rejected or Expired), Shortcut (Sales Order, Sales Agreement, Payment Link), Card Transactions / Monitoring / Settings | | |
| 2 | SM (Dedi) | Bandingkan angka Number Card dengan list | — | Angka sesuai jumlah dokumen per status dari test sebelumnya | | |
| 3 | SM (Dedi) | Klik Number Card **Awaiting Signature** | — | Membuka list Sales Agreement terfilter status Pending/Viewed | | |

---

### TC-22 — Approval workflow: Reject, Revise, self-approval

**Workflow:** `Sales Order Approval` — Draft →(*Submit for Approval*, Sales User)→ Pending Approval →(*Approve*, Sales Manager)→ Approved (submit) / →(*Reject*, Sales Manager)→ Rejected →(*Revise*, Sales User)→ Draft; Approved →(*Cancel*, Sales Manager)→ Cancelled.

| Step | Aktor | Action | Test Data | Expected Result | Actual | Status |
|---|---|---|---|---|---|---|
| 1 | SR (Rina) | Buat **SO standar** → **Actions → Submit for Approval** | — | Workflow State `Pending Approval`; field SO read-only bagi Rina | | |
| 2 | SM (Dedi) | **Actions → Reject** | — | Workflow State `Rejected`; SO tetap Draft; **tidak ada** Sales Agreement / email ke customer | | |
| 3 | SR (Rina) | **Actions → Revise** | — | Workflow State `Draft`; SO bisa diedit lagi | | |
| 4 | SR (Rina) | Ubah Qty `AP-ROOM-01` → `2` → Save → **Submit for Approval** | Qty 2 | `Pending Approval` | | |
| 5 | SM (Dedi) | **Actions → Approve** | — | `Approved`; Sales Agreement dibuat dengan Grand Total baru (Net 12.000.000 + VAT 1.200.000 = **Rp 13.200.000**) | | |
| 6 | SM (Dedi) | Buat SO standar **atas nama Dedi sendiri** → Submit for Approval → buka **Actions** | — | Aksi **Approve** tidak tersedia untuk Dedi (self-approval dinonaktifkan); harus di-approve Sales Manager lain atau Administrator | | |
| 7 | SR (Rina) | Pada SO berstatus `Approved`, klik **Update Items** → ubah Qty → Update | — | Ditolak: "You are not allowed to update as per the conditions set in Sales Order Approval Workflow." — perubahan setelah approval hanya oleh Sales Manager | | |

---

## 5. Rekap Hasil

| ID | Skenario | Tester | Tanggal | Status | Bug / Catatan |
|---|---|---|---|---|---|
| TC-01 | Approval → agreement | | | | |
| TC-02 | Customer tanpa email | | | | |
| TC-03 | Buka link → Viewed | | | | |
| TC-04 | Validasi tanda tangan | | | | |
| TC-05 | Tanda tangan → Signed | | | | |
| TC-06 | Print Format | | | | |
| TC-07 | Bayar gagal | | | | |
| TC-08 | Bayar berhasil → PE | | | | |
| TC-09 | Idempotency | | | | |
| TC-10 | Reject | | | | |
| TC-11 | Update Items setelah sign | | | | |
| TC-12 | Ubah / cancel setelah lunas | | | | |
| TC-13 | Cancel PE & resend | | | | |
| TC-14 | Cancel SO sebelum bayar | | | | |
| TC-15 | Resend / copy link | | | | |
| TC-16 | Expired | | | | |
| TC-17 | Max attempt | | | | |
| TC-18 | Token tidak valid | | | | |
| TC-19 | Permission | | | | |
| TC-20 | Webhook HMAC | | | | |
| TC-21 | Workspace | | | | |
| TC-22 | Approval workflow | | | | |

---

## 6. Catatan

- **Bahasa**: seluruh teks aplikasi (pesan error, halaman customer, email, notifikasi, print format) berbahasa **Inggris**. Di test case, teks aplikasi ditulis **tebal dalam tanda kutip** diikuti *(artinya: …)* sebagai terjemahan.

- **Email**: site belum memiliki Email Account outgoing, sehingga email hanya masuk **Email Queue** (`/app/email-queue`) dan tidak benar-benar terkirim. Isi email dapat dilihat di dokumen Email Queue.
- **Pengiriman email**: email baru berstatus **Not Sent** di Email Queue sampai job `frappe.email.queue.flush` berjalan (± tiap 4 menit). Untuk mengirim segera: `bench --site site.com execute frappe.email.queue.flush` atau buka Email Queue → **Send Now**.
- **Link customer**: tombol *Copy Signing Link* / *Copy Payment Link* selalu membuat token baru; link sebelumnya (termasuk di email) menjadi tidak berlaku.
- **Penomoran** (`SAL-ORD-2026-00001`, `AGR-2026-00001`, `PL-2026-00001`, `ACC-PAY-2026-00001`) adalah contoh pada database bersih; sesuaikan dengan nomor yang muncul.
- **Notifikasi lonceng** hanya tampil bagi user penerima (Sales Rep = pembuat SO). Login sebagai SR untuk mengecek.
- **Scheduler** berjalan tiap jam; untuk pengujian, job dipanggil langsung dengan `bench execute` (TC-16).
- Jika ada langkah gagal, catat di kolom **Actual**, isi Status `Fail`, dan lampirkan pesan error / screenshot (Error Log: `/app/error-log`).
