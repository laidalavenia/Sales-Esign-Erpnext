| Dokumen Spesifikasi Fungsional<br/>Sales Order, Electronic Signature & Payment Management System |
| :---: |

**VERSI DOKUMEN 1.0**

**09.12.2026**

**SEJARAH DOKUMEN**

| Tanggal | Versi | Deskripsi Revisi Dokumen | Penulis Dokumen |
| :---: | :---: | ----- | ----- |
| 09.12.2026 | V1.0 | Dokumen FSD Final | [Nama Penulis] |

---

**Daftar Isi**

**[1. Pendahuluan](#1-pendahuluan)**

[1.1 Tujuan Dokumen](#11-tujuan-dokumen)<br/>
[1.2 Latar Belakang](#12-latar-belakang)<br/>
[1.3 Lingkup Proyek](#13-lingkup-proyek)<br/>
[1.4 Di Luar Lingkup](#14-di-luar-lingkup)<br/>
[1.5 Related Documents](#15-related-documents)<br/>
[1.6 Risiko dan Asumsi](#16-risiko-dan-asumsi)

**[2. Gambaran Umum Sistem/Solusi](#2-gambaran-umum-sistemsolusi)**

[2.1 Ringkasan Solusi](#21-ringkasan-solusi)<br/>
[2.2 Aktor Sistem](#22-aktor-sistem)<br/>
[2.3 Alur Proses Bisnis](#23-alur-proses-bisnis)<br/>
[2.4 Status Dokumen](#24-status-dokumen)<br/>
[2.5 Ketergantungan dan Dampak Perubahan](#25-ketergantungan-dan-dampak-perubahan)

**[3. Spesifikasi Fungsional](#3-spesifikasi-fungsional)**

[3.1 Pengembangan Doctype Sales Order](#31-pengembangan-doctype-sales-order)<br/>
[3.2 Pembuatan Doctype Sales Agreement (E-Signature)](#32-pembuatan-doctype-sales-agreement-e-signature)<br/>
[3.3 Pembuatan Doctype Payment Link & Payment Attempt](#33-pembuatan-doctype-payment-link--payment-attempt)<br/>
[3.4 Integrasi Doctype Payment Entry (ERPNext)](#34-integrasi-doctype-payment-entry-erpnext)<br/>
[3.5 Pembuatan Halaman Customer (Portal)](#35-pembuatan-halaman-customer-portal)<br/>
[3.6 Notifikasi](#36-notifikasi)<br/>
[3.7 Pembuatan Doctype Order Activity Log & Monitoring](#37-pembuatan-doctype-order-activity-log--monitoring)<br/>
[3.8 Pembuatan Doctype Sales E-Sign Settings](#38-pembuatan-doctype-sales-e-sign-settings)

**[4. Aturan Bisnis & Validasi](#4-aturan-bisnis--validasi)**

**[5. Penanganan Kondisi Khusus](#5-penanganan-kondisi-khusus)**

**[6. Lampiran Teknis (Ringkas)](#6-lampiran-teknis-ringkas)**

---

# 1. Pendahuluan

## 1.1 Tujuan Dokumen

Dokumen Spesifikasi Fungsional (FSD) ini menjelaskan secara rinci bagaimana sistem akan berfungsi dan perilaku yang diharapkan untuk proses **pemesanan, penandatanganan perjanjian secara elektronik, dan pembayaran** pelanggan. Dokumen ini berisi alur proses, use case, persyaratan fungsional, aturan bisnis, elemen form, dan mock-up halaman, sehingga dapat dipahami oleh tim bisnis maupun tim developer.

## 1.2 Latar Belakang

Perusahaan membutuhkan aplikasi terpusat yang terintegrasi dengan ERPNext untuk mengelola proses pesanan pelanggan, mulai dari:

1. **Pembuatan pesanan** oleh Sales Representative atas nama pelanggan,
2. **Penandatanganan perjanjian secara elektronik** oleh pelanggan, dan
3. **Pembayaran** pesanan oleh pelanggan melalui link pembayaran.

Saat ini ketiga proses tersebut belum terhubung, sehingga sulit memastikan bahwa setiap pesanan sudah disetujui pelanggan sebelum ditagih, dan sulit memantau status setiap pesanan. Aplikasi ini memastikan seluruh transaksi **tercatat, terpantau, dan konsisten** dalam satu sistem.

## 1.3 Lingkup Proyek

Untuk memenuhi kebutuhan tersebut, developer membuat aplikasi Frappe baru bernama **`sales_esign`** yang terdiri dari:

1. Pengembangan Doctype **Sales Order** (ERPNext) — penambahan status tanda tangan & pembayaran
2. Pembuatan Doctype **Sales Agreement** — perjanjian & tanda tangan elektronik
3. Pembuatan Doctype **Payment Link** & **Payment Attempt** — link pembayaran & riwayat percobaan bayar
4. Integrasi Doctype **Payment Entry** (ERPNext) — pencatatan pembayaran ke akuntansi
5. Pembuatan **Halaman Customer** — halaman tanda tangan & halaman pembayaran (tanpa login)
6. **Notifikasi Email** ke Customer dan Sales Representative
7. Pembuatan Doctype **Order Activity Log** & **Workspace Monitoring**
8. Pembuatan Doctype **Sales E-Sign Settings** — pengaturan sistem

## 1.4 Di Luar Lingkup

| Item | Keterangan |
| :---- | :---- |
| Integrasi e-signature tersertifikasi (Privy, VIDA, Peruri, DocuSign) | Disimulasikan dengan tanda tangan elektronik internal. Sistem disiapkan agar bisa diintegrasikan kemudian. |
| Integrasi payment gateway riil (Midtrans, Xendit) | Disimulasikan dengan halaman gateway tiruan. Sistem disiapkan agar bisa diintegrasikan kemudian. |
| Pembayaran sebagian / DP / cicilan | Satu pesanan dibayar lunas sekali bayar. |
| Refund otomatis | Dilakukan manual oleh tim Accounts. |
| Multi-currency | Hanya IDR. |
| Aplikasi mobile | Halaman customer dibuat responsif (bisa dibuka di HP). |

## 1.5 Related Documents

| Komponen | Nama | Deskripsi |
| :---- | :---- | :---- |
| Requirement | Technical Test – Full Stack Programmer (PDF, tidak disertakan di repo) | Dokumen kebutuhan dari perusahaan |
| Requirement | Email undangan technical test (tidak disertakan di repo) | Ringkasan kebutuhan & ketentuan pengumpulan |
| Technical Design | TECHNICAL-DESIGN.md | Rincian teknis: API, database schema, keamanan, struktur kode |

## 1.6 Risiko dan Asumsi

**Risiko**

| Risiko | Mitigation Strategy |
| :---- | :---- |
| Pelanggan menandatangani perjanjian, lalu isi pesanan diubah oleh sales | Sistem menyimpan "sidik jari" (hash) isi pesanan saat ditandatangani. Jika pesanan berubah, perjanjian lama otomatis dibatalkan dan pelanggan harus tanda tangan ulang. |
| Pembayaran tercatat dua kali (pelanggan klik dua kali / gateway kirim notifikasi dua kali) | Setiap transaksi punya nomor referensi unik. Notifikasi yang sama hanya diproses satu kali. |
| Link tanda tangan / pembayaran jatuh ke orang lain | Link berisi kode acak yang sangat panjang, punya masa berlaku, dan hanya menampilkan data pesanan terkait. |
| Pelanggan tidak menerima email | Sales Rep dapat menyalin link dari Sales Order dan mengirimkannya lewat kanal lain, atau mengirim ulang email. |
| Link kedaluwarsa sebelum pelanggan bertindak | Sistem menandai link kedaluwarsa dan memberi notifikasi ke Sales Rep untuk mengirim ulang. |
| Proses pembuatan Payment Entry gagal (mis. akun belum disetel) | Seluruh proses dibatalkan (rollback) dan dicatat di Error Log; pembayaran dapat diproses ulang. |

**Asumsi**

| No | Asumsi |
| :---: | :---- |
| 1 | Pelanggan tidak memiliki akun di ERPNext. Pelanggan mengakses perjanjian dan pembayaran hanya melalui link yang dikirim ke email. |
| 2 | Setiap Customer memiliki alamat email yang valid. |
| 3 | Satu Sales Order memiliki satu perjanjian yang berlaku dan dibayar lunas satu kali. |
| 4 | Mata uang yang digunakan adalah IDR. |
| 5 | Sales Representative adalah user dengan role **Sales User**; pembuat Sales Order dianggap sebagai Sales Rep yang bertanggung jawab. |
| 6 | Pembayaran dicatat sebagai **uang muka (advance)** terhadap Sales Order. Sales Invoice dan pengiriman barang mengikuti proses standar ERPNext setelahnya. |
| 7 | Tanda tangan elektronik yang digunakan adalah tanda tangan elektronik sederhana (nama + coretan tanda tangan + persetujuan + jejak audit). |
| 8 | Masa berlaku link tanda tangan **72 jam** dan link pembayaran **24 jam** (dapat diubah di Settings). |
| 9 | Maksimal **5 kali** percobaan pembayaran gagal per link (dapat diubah di Settings). |

---

# 2. Gambaran Umum Sistem/Solusi

## 2.1 Ringkasan Solusi

Aplikasi dibangun di atas **ERPNext**, sehingga data pelanggan, produk, pesanan, dan akuntansi tetap menggunakan fitur standar ERPNext. Aplikasi hanya menambahkan bagian yang belum ada, yaitu **perjanjian + tanda tangan elektronik**, **link pembayaran**, dan **jejak aktivitas**.

```mermaid
flowchart LR
    A["1. Sales Order<br/>(dibuat Sales Rep)"] --> B["2. Sales Agreement<br/>(ditandatangani Customer)"]
    B --> C["3. Payment Link<br/>(dibayar Customer)"]
    C --> D["4. Payment Entry<br/>(tercatat di akuntansi ERPNext)"]
```

**Aturan utama:** pesanan **tidak dapat dibayar sebelum perjanjian ditandatangani**, dan perjanjian yang ditandatangani **harus sama persis** dengan pesanan yang dibayar.

## 2.2 Aktor Sistem

### 2.2.1 Peran dan Tanggung Jawab Pengguna / Persyaratan Otoritas

| Pengguna/Peran | Contoh | Frekuensi Penggunaan | Fitur Keamanan/Akses yang Digunakan | Catatan Tambahan |
| ----- | ----- | ----- | ----- | ----- |
| Sales Representative | Staf sales | Sering | Login ERPNext, role **Sales User** | Membuat & submit Sales Order, memantau status, mengirim ulang link |
| Sales Manager | Kepala tim sales | Sedang | Login ERPNext, role **Sales Manager** | Melihat semua pesanan, membatalkan perjanjian, mengatur Settings |
| Accounts | Staf keuangan | Sedang | Login ERPNext, role **Accounts User** | Melihat pembayaran & Payment Entry, menangani refund manual |
| Customer | Pelanggan | Per pesanan | **Tanpa login**, akses melalui link unik di email | Meninjau, menandatangani / menolak perjanjian, dan membayar |
| Payment Gateway | Sistem pembayaran (simulasi) | Per pembayaran | Notifikasi terverifikasi (kode rahasia/HMAC) | Mengirim hasil pembayaran ke sistem |
| Sistem (Scheduler) | Proses otomatis | Tiap jam | — | Menandai link yang kedaluwarsa |

## 2.3 Alur Proses Bisnis

### 2.3.1 Alur Utama

```mermaid
flowchart TD
    A([Mulai]) --> B["Sales Rep membuat Sales Order"]
    B --> C["Sales Rep submit Sales Order"]
    C --> D["Sistem membuat Sales Agreement<br/>dan mengirim link tanda tangan ke email Customer"]
    D --> E["Customer membuka link<br/>dan meninjau pesanan + syarat & ketentuan"]
    E --> F{"Customer setuju?"}
    F -- Tidak --> G["Customer menolak + mengisi alasan"]
    G --> H["Sales Rep menerima notifikasi<br/>dan merevisi pesanan"]
    H --> C
    F -- Ya --> I["Customer menandatangani"]
    I --> J["Sistem membuat Payment Link<br/>dan mengirim link pembayaran ke email Customer"]
    J --> K["Customer membuka link dan membayar"]
    K --> L{"Pembayaran berhasil?"}
    L -- Tidak --> M["Customer dapat mencoba lagi<br/>(maks. 5 kali)"]
    M --> K
    L -- Ya --> N["Sistem mencatat Payment Entry di ERPNext<br/>status pesanan = Paid"]
    N --> O["Email bukti bayar ke Customer<br/>+ notifikasi ke Sales Rep"]
    O --> P["Proses lanjutan standar ERPNext:<br/>Delivery Note & Sales Invoice"]
    P --> Q([Selesai])
```

### 2.3.2 Alur per Aktor (Swimlane)

```mermaid
flowchart LR
    subgraph SR["Sales Representative"]
        s1["Buat Sales Order"] --> s2["Submit"]
        s3["Pantau status /<br/>kirim ulang link"]
    end
    subgraph SYS["Sistem"]
        y1["Buat perjanjian<br/>+ kirim link tanda tangan"]
        y2["Simpan tanda tangan<br/>+ kirim link bayar"]
        y3["Catat Payment Entry<br/>+ kirim bukti bayar"]
    end
    subgraph CU["Customer"]
        c1["Tinjau &<br/>tanda tangan"]
        c2["Bayar"]
    end
    s2 --> y1 --> c1 --> y2 --> c2 --> y3 -.-> s3
```

### 2.3.3 Alur Perubahan & Pembatalan Pesanan

```mermaid
flowchart TD
    A["Sales Order sudah di-submit"] --> B{"Apa yang dilakukan Sales Rep?"}
    B -- "Mengubah item / qty / harga" --> C{"Sudah dibayar?"}
    C -- Ya --> C1["DITOLAK<br/>pesanan yang sudah dibayar tidak boleh diubah"]
    C -- Belum --> C2["Perjanjian & link bayar lama dibatalkan<br/>perjanjian baru dikirim ke Customer"]
    B -- "Membatalkan pesanan" --> D{"Sudah dibayar?"}
    D -- Ya --> D1["DITOLAK<br/>Accounts harus membatalkan Payment Entry dulu (refund)"]
    D -- Belum --> D2["Perjanjian & link bayar ikut dibatalkan<br/>link lama tidak bisa dipakai lagi"]
```

### 2.3.4 Alur Link Kedaluwarsa

```mermaid
flowchart TD
    A["Sistem mengecek setiap jam"] --> B{"Ada link yang<br/>lewat masa berlaku?"}
    B -- Tidak --> Z([Selesai])
    B -- Ya --> C["Status link = Expired<br/>Sales Rep mendapat notifikasi"]
    C --> D["Sales Rep klik Resend"]
    D --> E["Link baru dikirim ke Customer<br/>link lama tidak berlaku"]
```

## 2.4 Status Dokumen

### 2.4.1 Status Sales Agreement (Perjanjian)

```mermaid
stateDiagram-v2
    [*] --> Pending: Sales Order di-submit
    Pending --> Viewed: Customer membuka link
    Viewed --> Signed: Customer tanda tangan
    Viewed --> Rejected: Customer menolak
    Pending --> Expired: Lewat masa berlaku
    Viewed --> Expired: Lewat masa berlaku
    Expired --> Pending: Sales Rep kirim ulang
    Pending --> Cancelled: Pesanan diubah / dibatalkan
    Viewed --> Cancelled: Pesanan diubah / dibatalkan
    Signed --> Cancelled: Pesanan diubah / dibatalkan sebelum dibayar
```

| Status | Arti |
| :---- | :---- |
| Pending | Perjanjian sudah dikirim, belum dibuka Customer |
| Viewed | Customer sudah membuka link |
| Signed | Customer sudah menandatangani |
| Rejected | Customer menolak (disertai alasan) |
| Expired | Link sudah lewat masa berlaku |
| Cancelled | Dibatalkan karena pesanan diubah atau dibatalkan |

### 2.4.2 Status Payment Link (Pembayaran)

```mermaid
stateDiagram-v2
    [*] --> Unpaid: Perjanjian ditandatangani
    Unpaid --> Paid: Pembayaran berhasil
    Unpaid --> Unpaid: Pembayaran gagal (boleh coba lagi)
    Unpaid --> Expired: Lewat masa berlaku
    Unpaid --> Cancelled: Pesanan diubah / dibatalkan / gagal 5x
```

| Status | Arti |
| :---- | :---- |
| Unpaid | Link sudah dikirim, menunggu pembayaran |
| Paid | Sudah dibayar lunas |
| Expired | Link sudah lewat masa berlaku |
| Cancelled | Dibatalkan karena pesanan diubah / dibatalkan / batas percobaan tercapai |

### 2.4.3 Status yang Tampil di Sales Order

| Agreement Status | Payment Status | Arti bagi Sales Rep |
| :---- | :---- | :---- |
| Pending / Viewed | Not Applicable | Menunggu Customer tanda tangan |
| Rejected | Not Applicable | Customer menolak — perlu revisi pesanan |
| Expired | Not Applicable | Link tanda tangan kedaluwarsa — perlu kirim ulang |
| Signed | Link Sent | Menunggu Customer membayar |
| Signed | Expired | Link bayar kedaluwarsa — perlu kirim ulang |
| Signed | Paid | Lunas — pesanan siap diproses |
| Cancelled | Cancelled | Pesanan dibatalkan / diganti |

## 2.5 Ketergantungan dan Dampak Perubahan

### 2.5.1 Dampak Perubahan

| Doctype / Halaman | Status | Description |
| ----- | ----- | ----- |
| Sales Order | Enhance (ERPNext) | Penambahan field status perjanjian & pembayaran, tombol Resend / Copy Link, serta logic otomatis saat submit, ubah, dan cancel |
| Sales Agreement | New | Menyimpan perjanjian, isi pesanan yang disetujui, dan bukti tanda tangan |
| Payment Link | New | Menyimpan link pembayaran, nominal, dan status pembayaran |
| Payment Attempt | New | Menyimpan setiap percobaan pembayaran (berhasil / gagal) |
| Payment Entry | Integrasi (ERPNext) | Dibuat otomatis saat pembayaran berhasil; pembatalan Payment Entry mengembalikan status pembayaran |
| Order Activity Log | New | Jejak seluruh aktivitas per pesanan |
| Sales E-Sign Settings | New | Pengaturan S&K default, masa berlaku link, metode pembayaran, batas percobaan |
| Print Format "Print Format Sales Agreement" | New | Dokumen perjanjian yang terisi otomatis; dipakai di Desk, halaman `/sign`, dan PDF |
| Halaman `/sign` | New (Web Page) | Halaman Customer untuk meninjau & menandatangani |
| Halaman `/pay` | New (Web Page) | Halaman Customer untuk membayar |
| Halaman `/pay/gateway` | New (Web Page) | Halaman simulasi payment gateway |
| Workspace Sales E-Sign | New | Menu & ringkasan monitoring |
| Notification | New (fixtures) | Notifikasi bukti bayar ke Customer dan notifikasi ke Sales Rep (Email + System Notification) |

### 2.5.2 Ketergantungan

| Ketergantungan | Keterangan |
| ----- | ----- |
| ERPNext Setup Wizard | Company, Fiscal Year, dan Chart of Accounts sudah dibuat |
| Customer & Contact | Customer memiliki email (di Contact atau di Sales Order) |
| Item & Price List | Data produk & harga sudah tersedia |
| Mode of Payment | Mode of Payment untuk pembayaran online sudah terhubung ke akun Bank |
| Email Account | Email keluar sudah disetel (development: cukup Email Queue) |

---

# 3. Spesifikasi Fungsional

## 3.1 Pengembangan Doctype Sales Order

### 3.1.1 Tujuan/Deskripsi

Menambahkan informasi status perjanjian dan pembayaran pada Sales Order, serta menjalankan proses otomatis pembuatan perjanjian ketika Sales Order di-submit, sehingga Sales Rep dapat memantau seluruh proses dari satu layar.

### 3.1.2 Use Case

| UC-1-A | Create & Submit Sales Order |
| :---: | ----- |
| **Aktor Utama** | Sales Representative |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Sales Rep submit Sales Order |
| **Pra-kondisi** | User memiliki akses Create & Submit doctype Sales Order; Customer memiliki email |
| **Pasca-kondisi** | Sales Agreement terbuat dengan status Pending, link tanda tangan terkirim ke email Customer, Agreement Status pada Sales Order = Pending |
| **Skenario Sukses Utama** | 1. Masuk Sales Order List<br/>2. Klik Add Sales Order<br/>3. Isi Customer, Delivery Date, dan Items<br/>4. Klik Save<br/>5. Klik Submit<br/>6. Sales Agreement terbuat & email terkirim<br/>7. Section *E-Signature & Payment* menampilkan Agreement Status = Pending |
| **Ekstensi** | 3a. Customer tidak memiliki email → muncul pesan error saat submit, Sales Rep melengkapi email Customer<br/>5a. Grand total = 0 → muncul pesan error saat submit |
| **Prioritas** | High |
| **Persyaratan Khusus** | Email dikirim melalui Email Queue (background) agar submit tidak lambat |
| **Pertanyaan Terbuka** | — |

| UC-1-B | Kirim Ulang / Salin Link Tanda Tangan |
| :---: | ----- |
| **Aktor Utama** | Sales Representative |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Customer belum menerima email atau link sudah kedaluwarsa |
| **Pra-kondisi** | Agreement Status = Pending, Viewed, atau Expired |
| **Pasca-kondisi** | Link baru terkirim, link lama tidak berlaku, masa berlaku diperpanjang |
| **Skenario Sukses Utama** | 1. Buka Sales Order<br/>2. Klik tombol **E-Sign → Resend Signing Link**<br/>3. Konfirmasi<br/>4. Link baru terkirim ke email Customer |
| **Ekstensi** | 2a. Klik **E-Sign → Copy Signing Link** → link baru dibuat dan disalin ke clipboard untuk dikirim lewat kanal lain (mis. WhatsApp) |
| **Prioritas** | Medium |
| **Persyaratan Khusus** | Tombol hanya muncul jika status mengizinkan |
| **Pertanyaan Terbuka** | — |

| UC-1-C | Ubah Item Sales Order Setelah Submit (Update Items) |
| :---: | ----- |
| **Aktor Utama** | Sales Representative |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Sales Rep mengubah item, qty, atau harga melalui tombol Update Items |
| **Pra-kondisi** | Sales Order sudah di-submit dan Payment Status ≠ Paid |
| **Pasca-kondisi** | Perjanjian lama (dan link bayar, jika ada) dibatalkan; perjanjian baru dibuat dan dikirim ke Customer |
| **Skenario Sukses Utama** | 1. Buka Sales Order<br/>2. Klik Update Items<br/>3. Ubah qty / harga<br/>4. Klik Update<br/>5. Perjanjian lama = Cancelled, perjanjian baru = Pending<br/>6. Customer menerima email perjanjian baru |
| **Ekstensi** | 2a. Payment Status = Paid → perubahan ditolak dengan pesan error |
| **Prioritas** | High |
| **Persyaratan Khusus** | Customer harus selalu menandatangani versi pesanan yang terakhir |
| **Pertanyaan Terbuka** | — |

| UC-1-D | Cancel Sales Order |
| :---: | ----- |
| **Aktor Utama** | Sales Representative / Sales Manager |
| **Pemangku Kepentingan** | Sales, Customer, Accounts |
| **Pemicu** | User cancel Sales Order |
| **Pra-kondisi** | Sales Order sudah di-submit dan Payment Status ≠ Paid |
| **Pasca-kondisi** | Sales Agreement dan Payment Link terkait = Cancelled; link lama tidak dapat dibuka |
| **Skenario Sukses Utama** | 1. Buka Sales Order<br/>2. Klik Cancel<br/>3. Konfirmasi<br/>4. Sales Order, Agreement, dan Payment Link berstatus Cancelled |
| **Ekstensi** | 2a. Payment Status = Paid → pembatalan ditolak; Accounts harus membatalkan Payment Entry terlebih dahulu<br/>4a. Sales Rep dapat Amend Sales Order → submit → perjanjian baru dikirim |
| **Prioritas** | High |
| **Persyaratan Khusus** | — |
| **Pertanyaan Terbuka** | — |

### 3.1.3 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-1-A-1 | Enhance Sales Order: add fields | Menambahkan field status perjanjian & pembayaran pada Sales Order [Form Elements](#314-form-elements) |
| SPEC-1-A-2 | Add validation: Before Submit | Before Submit:<br/>• Customer wajib memiliki email (dari field Contact Email, atau Primary Contact Customer)<br/>• Grand Total harus > 0 |
| SPEC-1-A-3 | Add logic: create Sales Agreement | On Submit:<br/>• Buat Sales Agreement dengan status Pending<br/>• Salin data Customer, Grand Total, dan Syarat & Ketentuan<br/>• Isi masa berlaku = sekarang + 72 jam<br/>• Kirim email link tanda tangan ke Customer<br/>• Isi field agreement_status = Pending dan sales_agreement pada Sales Order |
| SPEC-1-A-4 | Add rule: satu perjanjian aktif | Satu Sales Order hanya boleh memiliki satu Sales Agreement berstatus Pending / Viewed / Signed |
| SPEC-1-B-1 | Add button: Resend Signing Link | Muncul jika agreement_status = Pending, Viewed, atau Expired. Membuat link baru, memperpanjang masa berlaku, status kembali Pending, mengirim email |
| SPEC-1-B-2 | Add button: Copy Signing Link | Sama seperti Resend namun link disalin ke clipboard tanpa mengirim email |
| SPEC-1-B-3 | Add button: Resend Payment Link | Muncul jika payment_status = Link Sent atau Expired. Membuat link pembayaran baru dan mengirim email |
| SPEC-1-B-4 | Add button: View Activity Log | Membuka Order Activity Log dengan filter Sales Order terkait |
| SPEC-1-C-1 | Add logic: Before Update After Submit | Jika payment_status = Paid → tolak perubahan dengan pesan "Pesanan sudah dibayar dan tidak dapat diubah." |
| SPEC-1-C-2 | Add logic: On Update After Submit | Jika isi pesanan (item, qty, harga, total) berubah:<br/>• Sales Agreement aktif → Cancelled (alasan: "Pesanan diubah")<br/>• Payment Link Unpaid → Cancelled<br/>• Buat Sales Agreement baru (status Pending) dan kirim email |
| SPEC-1-D-1 | Add logic: Before Cancel | Jika payment_status = Paid → tolak dengan pesan "Pesanan sudah dibayar. Batalkan Payment Entry terlebih dahulu." |
| SPEC-1-D-2 | Add logic: On Cancel | Sales Agreement aktif → Cancelled, Payment Link Unpaid → Cancelled, agreement_status & payment_status = Cancelled |
| SPEC-1-E-1 | Add indicator & list view | List view Sales Order menampilkan kolom Agreement Status dan Payment Status beserta filter. Warna: Pending/Viewed = oranye, Signed/Link Sent = biru, Paid = hijau, Rejected/Expired/Cancelled = merah/abu-abu |

### 3.1.4 Form Elements

#### 3.1.4.1 Sales Order

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pengembangan Doctype Sales Order** | | | | | | | |
| SPEC-1-A-1 Enhance Sales Order: add fields | | | | | | | |
| 1 | E-Signature & Payment | esign_section | New field | Section Break | | | collapsible = 1; insert after: terms |
| 2 | Agreement Status | agreement_status | New field | Select | | No | options: Not Sent, Pending, Viewed, Signed, Rejected, Expired, Cancelled<br/>default: Not Sent; read only; allow on submit; in list view; in standard filter |
| 3 | Sales Agreement | sales_agreement | New field | Link | | No | options: Sales Agreement; read only; allow on submit |
| 4 | | esign_column_break | New field | Column Break | | | |
| 5 | Payment Status | payment_status | New field | Select | | No | options: Not Applicable, Link Sent, Paid, Expired, Cancelled<br/>default: Not Applicable; read only; allow on submit; in list view; in standard filter |
| 6 | Payment Link | payment_link | New field | Link | | No | options: Payment Link; read only; allow on submit |

---

## 3.2 Pembuatan Doctype Sales Agreement (E-Signature)

### 3.2.1 Tujuan/Deskripsi

Menyimpan perjanjian pesanan yang harus disetujui Customer, beserta bukti tanda tangan elektronik (nama, gambar tanda tangan, waktu, alamat IP, perangkat) dan "sidik jari" isi pesanan saat ditandatangani. Sales Agreement **dibuat otomatis oleh sistem** dan tidak dapat dibuat manual.

### 3.2.2 Use Case

| UC-2-A | Customer Meninjau & Menandatangani Perjanjian |
| :---: | ----- |
| **Aktor Utama** | Customer |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Customer membuka link tanda tangan dari email |
| **Pra-kondisi** | Sales Agreement berstatus Pending / Viewed dan belum kedaluwarsa |
| **Pasca-kondisi** | Sales Agreement = Signed; Payment Link terbuat dan terkirim; Sales Order: Agreement Status = Signed, Payment Status = Link Sent |
| **Skenario Sukses Utama** | 1. Customer membuka email dan klik **Tinjau & Tanda Tangani**<br/>2. Halaman menampilkan nomor pesanan, daftar item, pajak, total, dan syarat & ketentuan (status berubah menjadi Viewed)<br/>3. Customer mengisi nama lengkap<br/>4. Customer menggambar tanda tangan<br/>5. Customer mencentang "Saya telah membaca dan menyetujui syarat & ketentuan"<br/>6. Klik **Tanda Tangani**<br/>7. Halaman sukses tampil dengan tombol **Lanjut ke Pembayaran**<br/>8. Customer menerima email link pembayaran |
| **Ekstensi** | 2a. Link tidak valid → halaman "Link tidak valid"<br/>2b. Link kedaluwarsa → halaman "Link sudah kedaluwarsa, silakan hubungi sales Anda"<br/>2c. Sudah ditandatangani / ditolak / dibatalkan → halaman informasi status<br/>6a. Nama kosong, tanda tangan kosong, atau belum mencentang persetujuan → pesan error di form |
| **Prioritas** | High |
| **Persyaratan Khusus** | Tanpa login; halaman dapat dibuka di HP (tanda tangan dengan jari) |
| **Pertanyaan Terbuka** | — |

| UC-2-B | Customer Menolak Perjanjian |
| :---: | ----- |
| **Aktor Utama** | Customer |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Customer klik **Tolak** pada halaman perjanjian |
| **Pra-kondisi** | Sales Agreement berstatus Pending / Viewed dan belum kedaluwarsa |
| **Pasca-kondisi** | Sales Agreement = Rejected; Sales Order: Agreement Status = Rejected; Sales Rep menerima email berisi alasan |
| **Skenario Sukses Utama** | 1. Customer membuka link<br/>2. Klik **Tolak**<br/>3. Isi alasan penolakan<br/>4. Klik **Kirim**<br/>5. Halaman konfirmasi penolakan tampil |
| **Ekstensi** | 3a. Alasan kosong → pesan error "Alasan penolakan wajib diisi"<br/>5a. Sales Rep merevisi pesanan (Cancel → Amend → Submit) sehingga perjanjian baru dikirim |
| **Prioritas** | High |
| **Persyaratan Khusus** | — |
| **Pertanyaan Terbuka** | — |

| UC-2-C | Link Tanda Tangan Kedaluwarsa |
| :---: | ----- |
| **Aktor Utama** | Sistem (Scheduler) |
| **Pemangku Kepentingan** | Sales |
| **Pemicu** | Pengecekan otomatis setiap jam |
| **Pra-kondisi** | Sales Agreement berstatus Pending / Viewed dan sudah lewat masa berlaku |
| **Pasca-kondisi** | Sales Agreement = Expired; Sales Order: Agreement Status = Expired; Sales Rep menerima notifikasi |
| **Skenario Sukses Utama** | 1. Sistem mencari perjanjian yang lewat masa berlaku<br/>2. Status diubah menjadi Expired<br/>3. Notifikasi dikirim ke Sales Rep<br/>4. Sales Rep melakukan Resend (UC-1-B) |
| **Ekstensi** | — |
| **Prioritas** | Medium |
| **Persyaratan Khusus** | — |
| **Pertanyaan Terbuka** | — |

### 3.2.3 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-2-A-1 | Create doctype: Sales Agreement | module: Sales Esign<br/>naming: AGR-.YYYY.-.#####<br/>Tidak dapat dibuat manual (hanya oleh sistem)<br/>[Form Elements](#324-form-elements) |
| SPEC-2-A-2 | Add logic: generate secure link | Setiap perjanjian memiliki kode link acak yang panjang dan unik. Sistem hanya menyimpan versi terenkripsi (hash) dari kode tersebut, sehingga link tidak dapat ditebak maupun dibaca dari database |
| SPEC-2-A-3 | Create web page: /sign | Halaman tanda tangan Customer (lihat [3.5](#35-pembuatan-halaman-customer-portal)) |
| SPEC-2-A-4 | Add logic: mark as Viewed | Saat link pertama kali dibuka dan status Pending → status Viewed, isi viewed_at, catat di Activity Log |
| SPEC-2-A-5 | Add validation: sign agreement | • Link valid, belum kedaluwarsa, status Pending/Viewed<br/>• Sales Order masih aktif (submitted, bukan Closed/Cancelled)<br/>• Nama lengkap wajib (3–140 karakter)<br/>• Tanda tangan wajib (tidak kosong)<br/>• Persetujuan S&K wajib dicentang |
| SPEC-2-A-6 | Add logic: save signature | Simpan signer_name, signature, signed_at, signer_ip, signer_user_agent, document_hash. Status = Signed. Lanjutkan ke pembuatan Payment Link (SPEC-3-A-2) |
| SPEC-2-A-7 | Add logic: document hash | Saat tanda tangan, sistem menghitung "sidik jari" (SHA-256) dari isi pesanan: nomor SO, customer, item, qty, harga, pajak, grand total, dan S&K. Disimpan sebagai bukti isi yang disetujui |
| SPEC-2-A-8 | Add logic: prevent double sign | Jika tombol Tanda Tangani diklik dua kali, hanya proses pertama yang berhasil; proses kedua mendapat pesan "Perjanjian ini sudah ditandatangani" |
| SPEC-2-B-1 | Add logic: reject agreement | Alasan wajib (min. 5 karakter). Status = Rejected, simpan rejection_reason & rejected_at, update Sales Order, kirim email ke Sales Rep |
| SPEC-2-C-1 | Add scheduler: expire agreements | Setiap jam: perjanjian Pending/Viewed yang lewat expires_at → Expired, update Sales Order, notifikasi Sales Rep |
| SPEC-2-C-2 | Create print format: Print Format Sales Agreement | Print Format **"Print Format Sales Agreement"** (Jinja, Standard, default untuk DocType Sales Agreement) berisi nomor perjanjian & pesanan, data Customer, tabel item, pajak, grand total, S&K, serta blok tanda tangan (gambar, nama, waktu, IP, hash) yang **terisi otomatis** dari data Sales Agreement. Template yang sama di-embed di halaman `/sign`, sehingga yang dibaca Customer sama persis dengan dokumen resmi |
| SPEC-2-C-3 | Add logic: freeze signed PDF | Saat status menjadi Signed, sistem membuat PDF dari Print Format tersebut, meng-attach-nya ke Sales Agreement (field `signed_pdf`) dan Sales Order, serta melampirkannya pada email link pembayaran. PDF menjadi salinan permanen isi yang disetujui |

### 3.2.4 Form Elements

#### 3.2.4.1 Sales Agreement

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pembuatan Doctype Sales Agreement** | | | | | | | |
| SPEC-2-A-1 Create doctype: Sales Agreement | | | | | | | |
| 1 | Sales Order | sales_order | New field | Link | Yes | No | options: Sales Order; in list view; in standard filter |
| 2 | Customer | customer | New field | Link | Yes | No | options: Customer; fetch from sales_order.customer |
| 3 | Customer Name | customer_name | New field | Data | | No | fetch from customer.customer_name |
| 4 | Customer Email | customer_email | New field | Data | Yes | No | options: Email |
| 5 | | column_break_1 | New field | Column Break | | | |
| 6 | Status | status | New field | Select | Yes | No | options: Pending, Viewed, Signed, Rejected, Expired, Cancelled; in list view; in standard filter |
| 7 | Sales Person | sales_person | New field | Link | | No | options: User; diisi owner Sales Order; penerima Notification |
| 8 | Expires At | expires_at | New field | Datetime | Yes | No | default: now + 72 jam |
| 9 | Order Summary | order_section | New field | Section Break | | | |
| 10 | Currency | currency | New field | Link | Yes | No | options: Currency |
| 11 | Grand Total | grand_total | New field | Currency | Yes | No | snapshot dari Sales Order |
| 12 | Terms and Conditions | terms | New field | Text Editor | Yes | No | disalin dari Sales Order / Settings |
| 13 | Signature | signature_section | New field | Section Break | | | depends on: status = Signed |
| 14 | Signer Name | signer_name | New field | Data | | No | |
| 15 | Signature | signature | New field | Signature | | No | gambar tanda tangan |
| 15a | Signed PDF | signed_pdf | New field | Attach | | No | PDF perjanjian yang dibekukan saat Signed |
| 16 | Signed At | signed_at | New field | Datetime | | No | |
| 17 | Signer IP | signer_ip | New field | Data | | No | |
| 18 | Signer Device | signer_user_agent | New field | Small Text | | No | |
| 19 | Document Hash | document_hash | New field | Data | | No | sidik jari isi pesanan |
| 20 | Rejection / Cancellation | rejection_section | New field | Section Break | | | depends on: status in (Rejected, Cancelled) |
| 21 | Rejection Reason | rejection_reason | New field | Small Text | | No | |
| 22 | Rejected At | rejected_at | New field | Datetime | | No | |
| 23 | Cancel Reason | cancel_reason | New field | Small Text | | No | |
| 24 | Replaces Agreement | amended_from_agreement | New field | Link | | No | options: Sales Agreement; perjanjian sebelumnya yang digantikan |
| 25 | Token Hash | token_hash | New field | Data | Yes | No | hidden; unique |
| 26 | Viewed At | viewed_at | New field | Datetime | | No | |
| 27 | Sent At | sent_at | New field | Datetime | | No | |

---

## 3.3 Pembuatan Doctype Payment Link & Payment Attempt

### 3.3.1 Tujuan/Deskripsi

Menyediakan link pembayaran untuk Customer **setelah** perjanjian ditandatangani, serta mencatat setiap percobaan pembayaran (berhasil maupun gagal). Payment Link dan Payment Attempt **dibuat otomatis oleh sistem**.

### 3.3.2 Use Case

| UC-3-A | Customer Membayar Pesanan (Berhasil) |
| :---: | ----- |
| **Aktor Utama** | Customer |
| **Pemangku Kepentingan** | Sales, Accounts, Customer |
| **Pemicu** | Customer membuka link pembayaran dari email / dari halaman sukses tanda tangan |
| **Pra-kondisi** | Sales Agreement = Signed; Payment Link = Unpaid dan belum kedaluwarsa |
| **Pasca-kondisi** | Payment Attempt = Success; Payment Link = Paid; Payment Entry terbuat & ter-submit; Sales Order: Payment Status = Paid; Customer menerima bukti bayar; Sales Rep menerima notifikasi |
| **Skenario Sukses Utama** | 1. Customer membuka link pembayaran<br/>2. Halaman menampilkan nomor pesanan dan total tagihan<br/>3. Klik **Bayar Sekarang**<br/>4. Customer diarahkan ke halaman payment gateway (simulasi)<br/>5. Klik **Simulasikan Pembayaran Berhasil**<br/>6. Customer kembali ke halaman pembayaran dengan status **Lunas**<br/>7. Customer menerima email bukti bayar |
| **Ekstensi** | 1a. Link tidak valid / kedaluwarsa / sudah dibayar / dibatalkan → halaman informasi status<br/>3a. Isi pesanan berubah sejak ditandatangani → pembayaran diblokir dengan pesan "Pesanan telah berubah sejak ditandatangani. Silakan hubungi sales Anda." |
| **Prioritas** | High |
| **Persyaratan Khusus** | Pembayaran yang sama tidak boleh tercatat dua kali |
| **Pertanyaan Terbuka** | — |

| UC-3-B | Pembayaran Gagal & Coba Lagi |
| :---: | ----- |
| **Aktor Utama** | Customer |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Pembayaran di payment gateway gagal |
| **Pra-kondisi** | Payment Link = Unpaid |
| **Pasca-kondisi** | Payment Attempt = Failed (dengan alasan); Payment Link tetap Unpaid; Customer dapat mencoba lagi |
| **Skenario Sukses Utama** | 1. Customer klik **Bayar Sekarang**<br/>2. Di halaman gateway klik **Simulasikan Pembayaran Gagal**<br/>3. Customer kembali ke halaman pembayaran dengan pesan "Pembayaran gagal" dan sisa percobaan<br/>4. Customer klik **Bayar Sekarang** lagi |
| **Ekstensi** | 3a. Gagal 5 kali → Payment Link = Cancelled, Sales Rep menerima notifikasi untuk menghubungi Customer dan mengirim link baru |
| **Prioritas** | High |
| **Persyaratan Khusus** | — |
| **Pertanyaan Terbuka** | — |

| UC-3-C | Link Pembayaran Kedaluwarsa & Kirim Ulang |
| :---: | ----- |
| **Aktor Utama** | Sistem (Scheduler), Sales Representative |
| **Pemangku Kepentingan** | Sales, Customer |
| **Pemicu** | Link pembayaran lewat masa berlaku |
| **Pra-kondisi** | Payment Link = Unpaid dan lewat masa berlaku |
| **Pasca-kondisi** | Payment Link lama = Expired; setelah Resend, Payment Link baru = Unpaid dan terkirim ke Customer |
| **Skenario Sukses Utama** | 1. Sistem menandai link = Expired dan memberi notifikasi Sales Rep<br/>2. Sales Rep membuka Sales Order<br/>3. Klik **E-Sign → Resend Payment Link**<br/>4. Customer menerima link pembayaran baru |
| **Ekstensi** | — |
| **Prioritas** | Medium |
| **Persyaratan Khusus** | Customer tidak perlu tanda tangan ulang selama isi pesanan tidak berubah |
| **Pertanyaan Terbuka** | — |

### 3.3.3 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-3-A-1 | Create doctype: Payment Link | module: Sales Esign<br/>naming: PL-.YYYY.-.#####<br/>Tidak dapat dibuat manual<br/>[Form Elements](#3341-payment-link) |
| SPEC-3-A-2 | Add logic: create Payment Link | Setelah Sales Agreement = Signed:<br/>• Nominal = Grand Total Sales Order dikurangi pembayaran yang sudah diterima<br/>• Masa berlaku = sekarang + 24 jam<br/>• Buat kode link acak (disimpan sebagai hash)<br/>• Kirim email link pembayaran<br/>• Sales Order: payment_status = Link Sent, payment_link terisi |
| SPEC-3-A-3 | Add rule: satu link aktif | Satu Sales Order hanya boleh memiliki satu Payment Link berstatus Unpaid |
| SPEC-3-A-4 | Create web page: /pay | Halaman pembayaran Customer (lihat [3.5](#35-pembuatan-halaman-customer-portal)) |
| SPEC-3-A-5 | Add validation: initiate payment | • Link valid, belum kedaluwarsa, status Unpaid<br/>• Sales Agreement = Signed<br/>• Isi pesanan saat ini sama dengan isi saat ditandatangani (document hash cocok)<br/>• Belum mencapai batas percobaan gagal<br/>• Tidak ada percobaan lain yang sedang berjalan |
| SPEC-3-A-6 | Create doctype: Payment Attempt | module: Sales Esign<br/>naming: PA-.YYYY.-.######<br/>Dibuat setiap Customer klik Bayar Sekarang, dengan nomor referensi transaksi unik<br/>[Form Elements](#3342-payment-attempt) |
| SPEC-3-A-7 | Create web page: /pay/gateway | Halaman simulasi payment gateway dengan tombol **Berhasil** dan **Gagal**, berlabel jelas "SIMULATED PAYMENT GATEWAY" |
| SPEC-3-A-8 | Add logic: process payment result | Hasil pembayaran diterima melalui notifikasi (webhook) yang diverifikasi dengan kode rahasia:<br/>• Notifikasi yang sudah pernah diproses → diabaikan (tidak tercatat dua kali)<br/>• Nominal tidak sama dengan tagihan → attempt Failed "Amount mismatch"<br/>• Berhasil → attempt Success, Payment Link Paid, buat Payment Entry (SPEC-4-A-1), update Sales Order, kirim email<br/>• Gagal → attempt Failed, simpan alasan |
| SPEC-3-B-1 | Add logic: max attempts | Jika jumlah attempt gagal = max_payment_attempts (default 5) → Payment Link Cancelled, notifikasi Sales Rep |
| SPEC-3-B-2 | Add scheduler: timeout attempt | Attempt berstatus Pending > 30 menit → Failed (alasan: Timeout) |
| SPEC-3-C-1 | Add scheduler: expire payment links | Setiap jam: Payment Link Unpaid yang lewat expires_at → Expired, Sales Order payment_status = Expired, notifikasi Sales Rep |
| SPEC-3-C-2 | Add logic: resend payment link | Jika link Expired/Cancelled → buat Payment Link baru. Jika masih Unpaid → buat kode link baru & perpanjang masa berlaku. Ditolak jika sudah Paid |

### 3.3.4 Form Elements

#### 3.3.4.1 Payment Link

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pembuatan Doctype Payment Link** | | | | | | | |
| SPEC-3-A-1 Create doctype: Payment Link | | | | | | | |
| 1 | Sales Order | sales_order | New field | Link | Yes | No | options: Sales Order; in list view; in standard filter |
| 2 | Sales Agreement | sales_agreement | New field | Link | Yes | No | options: Sales Agreement |
| 3 | Customer | customer | New field | Link | Yes | No | options: Customer |
| 4 | Customer Email | customer_email | New field | Data | Yes | No | options: Email |
| 4a | Sales Person | sales_person | New field | Link | | No | options: User; fetch from sales_agreement.sales_person; penerima Notification |
| 5 | | column_break_1 | New field | Column Break | | | |
| 6 | Status | status | New field | Select | Yes | No | options: Unpaid, Paid, Expired, Cancelled; in list view; in standard filter |
| 7 | Currency | currency | New field | Link | Yes | No | options: Currency |
| 8 | Amount | amount | New field | Currency | Yes | No | sisa tagihan |
| 9 | Expires At | expires_at | New field | Datetime | Yes | No | default: now + 24 jam |
| 10 | Gateway | gateway | New field | Select | Yes | No | options: Simulated (disiapkan: Midtrans, Xendit) |
| 11 | Payment Result | result_section | New field | Section Break | | | |
| 12 | Attempt Count | attempt_count | New field | Int | | No | |
| 13 | Failed Attempt Count | failed_attempt_count | New field | Int | | No | |
| 14 | Paid At | paid_at | New field | Datetime | | No | |
| 15 | Payment Entry | payment_entry | New field | Link | | No | options: Payment Entry |
| 16 | Cancel Reason | cancel_reason | New field | Small Text | | No | |
| 17 | Token Hash | token_hash | New field | Data | Yes | No | hidden; unique |

#### 3.3.4.2 Payment Attempt

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pembuatan Doctype Payment Attempt** | | | | | | | |
| SPEC-3-A-6 Create doctype: Payment Attempt | | | | | | | |
| 1 | Payment Link | payment_link | New field | Link | Yes | No | options: Payment Link; in list view |
| 2 | Sales Order | sales_order | New field | Link | Yes | No | options: Sales Order; in standard filter |
| 3 | Gateway | gateway | New field | Data | Yes | No | |
| 4 | Gateway Reference | gateway_reference | New field | Data | Yes | No | unique; nomor transaksi |
| 5 | | column_break_1 | New field | Column Break | | | |
| 6 | Status | status | New field | Select | Yes | No | options: Pending, Success, Failed; in list view |
| 7 | Amount | amount | New field | Currency | Yes | No | |
| 8 | Paid Amount | paid_amount | New field | Currency | | No | nominal dari gateway |
| 9 | Failure Reason | failure_reason | New field | Small Text | | No | |
| 10 | Webhook Received At | webhook_received_at | New field | Datetime | | No | |
| 11 | Webhook Payload | webhook_payload | New field | Code | | No | options: JSON; data mentah untuk audit |
| 12 | Client IP | client_ip | New field | Data | | No | |

---

## 3.4 Integrasi Doctype Payment Entry (ERPNext)

### 3.4.1 Tujuan/Deskripsi

Mencatat pembayaran yang berhasil ke modul akuntansi ERPNext secara otomatis, sehingga saldo piutang, kas/bank, dan laporan keuangan langsung sesuai tanpa input manual oleh tim Accounts.

### 3.4.2 Use Case

| UC-4-A | Sistem Mencatat Payment Entry |
| :---: | ----- |
| **Aktor Utama** | Sistem |
| **Pemangku Kepentingan** | Accounts |
| **Pemicu** | Pembayaran berhasil (UC-3-A) |
| **Pra-kondisi** | Mode of Payment di Settings sudah terhubung ke akun Bank Company |
| **Pasca-kondisi** | Payment Entry ter-submit dan terhubung ke Sales Order sebagai uang muka; field Advance Paid pada Sales Order terisi |
| **Skenario Sukses Utama** | 1. Sistem membuat Payment Entry dari Sales Order<br/>2. Isi Mode of Payment, Reference No (nomor transaksi gateway), dan Reference Date<br/>3. Submit Payment Entry<br/>4. Jurnal terbentuk: Debit Bank, Kredit Piutang (advance) |
| **Ekstensi** | 1a. Akun belum disetel → seluruh proses dibatalkan, dicatat di Error Log, pembayaran dapat diproses ulang |
| **Prioritas** | High |
| **Persyaratan Khusus** | Pembuatan Payment Entry dan perubahan status dilakukan dalam satu transaksi (berhasil semua atau batal semua) |
| **Pertanyaan Terbuka** | — |

| UC-4-B | Accounts Membatalkan Payment Entry (Refund) |
| :---: | ----- |
| **Aktor Utama** | Accounts |
| **Pemangku Kepentingan** | Accounts, Sales |
| **Pemicu** | Accounts cancel Payment Entry hasil pembayaran online |
| **Pra-kondisi** | User memiliki akses Cancel doctype Payment Entry |
| **Pasca-kondisi** | Payment Link = Cancelled; Sales Order: Payment Status = Cancelled; aktivitas tercatat di log |
| **Skenario Sukses Utama** | 1. Buka Payment Entry<br/>2. Klik Cancel<br/>3. Status pembayaran di Payment Link & Sales Order ikut diperbarui |
| **Ekstensi** | 3a. Sales Order kini dapat di-cancel atau diubah |
| **Prioritas** | Low |
| **Persyaratan Khusus** | Pengembalian dana ke Customer dilakukan manual di luar sistem |
| **Pertanyaan Terbuka** | — |

### 3.4.3 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-4-A-1 | Add logic: create Payment Entry | Saat pembayaran berhasil:<br/>• Payment Type: Receive<br/>• Party: Customer pada Sales Order<br/>• Paid Amount: nominal Payment Link<br/>• Mode of Payment: dari Settings<br/>• Reference No: nomor transaksi gateway<br/>• References: Sales Order (allocated amount = nominal)<br/>• Submit otomatis |
| SPEC-4-B-1 | Add logic: On Cancel Payment Entry | Jika Payment Entry terhubung ke Payment Link → Payment Link = Cancelled, Sales Order payment_status = Cancelled, catat di Activity Log |

---

## 3.5 Pembuatan Halaman Customer (Portal)

### 3.5.1 Tujuan/Deskripsi

Menyediakan halaman sederhana yang dapat dibuka Customer **tanpa login** melalui link di email, untuk menandatangani perjanjian dan membayar pesanan. Halaman responsif sehingga dapat dibuka di HP.

### 3.5.2 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-5-A-1 | Create web page: Halaman Tanda Tangan (`/sign`) | Menampilkan dokumen perjanjian dari Print Format "Print Format Sales Agreement" (nomor & tanggal pesanan, nama Customer, tabel item, pajak, grand total, S&K), tombol **Cetak / Simpan PDF**, input nama, kotak tanda tangan menggunakan jSignature bawaan Frappe (dengan tombol Hapus), checkbox persetujuan, tombol **Tolak** dan **Tanda Tangani** |
| SPEC-5-A-2 | Create web page: Halaman Pembayaran (`/pay`) | Menampilkan nomor pesanan, nama Customer, total tagihan, masa berlaku, status percobaan terakhir, sisa percobaan, tombol **Bayar Sekarang** |
| SPEC-5-A-3 | Create web page: Halaman Gateway Simulasi (`/pay/gateway`) | Menampilkan nominal dan nomor transaksi, tombol **Simulasikan Pembayaran Berhasil** dan **Simulasikan Pembayaran Gagal** |
| SPEC-5-A-4 | Add rule: data exposure | Halaman hanya menampilkan data pesanan yang terkait dengan link tersebut |
| SPEC-5-A-5 | Add rule: rate limit | Pembatasan jumlah request per menit untuk mencegah penyalahgunaan link |

### 3.5.3 Mock-up Halaman

**Halaman Tanda Tangan (`/sign`)**

```
┌────────────────────────────────────────────────────┐
│  Perjanjian Pesanan            SAL-ORD-2026-00001  │
│  PT Contoh Sejahtera           7 Desember 2026     │
├────────────────────────────────────────────────────┤
│  Item                    Qty     Harga      Total  │
│  Water Purifier Icon       1  5.000.000  5.000.000 │
│                                  PPN 11%   550.000 │
│                                  TOTAL   5.550.000 │
├────────────────────────────────────────────────────┤
│  Syarat & Ketentuan                                │
│  ┌──────────────────────────────────────────────┐  │
│  │ 1. Pembayaran dilakukan lunas ...            │  │
│  │ 2. Barang dikirim setelah ...          (scroll)│ │
│  └──────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────┤
│  Nama Lengkap  [______________________________]    │
│                                                    │
│  Tanda Tangan  ┌──────────────────────────┐        │
│                │                          │ [Hapus]│
│                └──────────────────────────┘        │
│                                                    │
│  [✓] Saya telah membaca dan menyetujui S&K         │
│                                                    │
│      [ Tolak ]                [ Tanda Tangani ]    │
└────────────────────────────────────────────────────┘
```

**Halaman Pembayaran (`/pay`)**

```
┌────────────────────────────────────────────────────┐
│  Pembayaran Pesanan            SAL-ORD-2026-00001  │
│  PT Contoh Sejahtera                               │
├────────────────────────────────────────────────────┤
│  Total Tagihan              Rp 5.550.000           │
│  Berlaku sampai             8 Des 2026, 14:21      │
│  Status                     Awaiting Payment    │
│                                                    │
│  ⚠ Percobaan terakhir gagal. Sisa percobaan: 4     │
│                                                    │
│                 [ Bayar Sekarang ]                 │
└────────────────────────────────────────────────────┘
```

**Halaman Gateway Simulasi (`/pay/gateway`)**

```
┌────────────────────────────────────────────────────┐
│         ⚙ SIMULATED PAYMENT GATEWAY ⚙              │
├────────────────────────────────────────────────────┤
│  No. Transaksi    SIM-20261207-8F3A2C              │
│  Nominal          Rp 5.550.000                     │
│                                                    │
│  [ Simulasikan Berhasil ]  [ Simulasikan Gagal ]   │
└────────────────────────────────────────────────────┘
```

### 3.5.4 Pesan yang Ditampilkan ke Customer

| Kondisi | Pesan |
| :---- | :---- |
| Link tidak ditemukan | "Link tidak valid." |
| Link kedaluwarsa | "Link sudah kedaluwarsa. Silakan hubungi sales Anda." |
| Perjanjian sudah ditandatangani | "Perjanjian ini sudah ditandatangani pada {tanggal}." + tombol ke pembayaran |
| Perjanjian ditolak | "Anda telah menolak perjanjian ini." |
| Perjanjian dibatalkan | "Perjanjian ini sudah tidak berlaku. Silakan hubungi sales Anda." |
| Tanda tangan berhasil | "Terima kasih, perjanjian berhasil ditandatangani." + tombol **Lanjut ke Pembayaran** |
| Pesanan sudah lunas | "Pesanan ini sudah lunas pada {tanggal}." |
| Pembayaran gagal | "Pembayaran gagal: {alasan}. Sisa percobaan: {n}." |
| Batas percobaan tercapai | "Batas percobaan pembayaran tercapai. Silakan hubungi sales Anda." |
| Pesanan berubah | "Pesanan telah berubah sejak ditandatangani. Silakan hubungi sales Anda." |

---

## 3.6 Notifikasi

### 3.6.1 Tujuan/Deskripsi

Memberi tahu Customer dan Sales Rep secara otomatis pada setiap tahap penting. Notifikasi menggunakan dua mekanisme bawaan Frappe:

| Mekanisme | Dipakai untuk | Alasan |
| :---- | :---- | :---- |
| **Email dari kode** (`frappe.sendmail` → Email Queue) | Email yang berisi **link tanda tangan / link pembayaran** ke Customer | Link berisi kode rahasia yang **tidak disimpan** di database (hanya versi hash-nya), sehingga hanya dapat disisipkan oleh sistem tepat saat link dibuat |
| **Notification** (Setup → Notification) | Bukti bayar ke Customer dan seluruh notifikasi ke Sales Rep | Isi, penerima, dan kondisi dapat diubah admin **tanpa mengubah kode**; mendukung Email dan **System Notification** (ikon lonceng di Desk); dikirim bersama aplikasi sebagai fixtures |

### 3.6.2 Persyaratan Fungsional

| ID Spesifikasi | Nama | Mekanisme | Pemicu | Penerima | Isi |
| ----- | ----- | ----- | ----- | ----- | ----- |
| SPEC-6-A-1 | E-Sign: Signing Request | Email dari kode | Perjanjian dibuat / Resend | Customer | Nomor pesanan, total, tombol **Tinjau & Tanda Tangani**, masa berlaku |
| SPEC-6-A-2 | E-Sign: Payment Request | Email dari kode | Perjanjian ditandatangani / Resend | Customer | Total tagihan, tombol **Bayar Sekarang**, masa berlaku, lampiran **PDF perjanjian yang sudah ditandatangani** |
| SPEC-6-A-3 | E-Sign Payment Receipt | Notification (Email) | Payment Link: status berubah menjadi Paid | Customer (field `customer_email`) | Nomor pesanan, nominal, tanggal bayar, nomor Payment Entry |
| SPEC-6-A-4 | E-Sign Agreement Rejected | Notification (Email + System Notification) | Sales Agreement: status berubah menjadi Rejected | Sales Rep (field `sales_person`) | Nomor pesanan, nama Customer, alasan penolakan |
| SPEC-6-A-5 | E-Sign Agreement Expired | Notification (Email + System Notification) | Sales Agreement: status berubah menjadi Expired | Sales Rep (field `sales_person`) | Pesanan yang perlu dikirim ulang link tanda tangannya |
| SPEC-6-A-6 | E-Sign Order Paid | Notification (Email + System Notification) | Payment Link: status berubah menjadi Paid | Sales Rep (field `sales_person`) | Pesanan lunas & siap diproses |
| SPEC-6-A-7 | E-Sign Payment Link Expired / Cancelled | Notification (Email + System Notification) | Payment Link: status berubah menjadi Expired atau Cancelled | Sales Rep (field `sales_person`) | Pesanan yang perlu dikirim ulang link pembayarannya, beserta alasan |

### 3.6.3 Pengaturan Notification

| Field Notification | Nilai |
| :---- | :---- |
| Channel | Email (+ System Notification untuk Sales Rep) |
| Send Alert On | Value Change |
| Value Changed | `status` |
| Condition | contoh: `doc.status == "Rejected"` |
| Recipients | Document Field: `sales_person` atau `customer_email` |
| Module | Sales Esign (agar ikut ter-export sebagai fixtures) |

---

## 3.7 Pembuatan Doctype Order Activity Log & Monitoring

### 3.7.1 Tujuan/Deskripsi

Mencatat seluruh aktivitas penting setiap pesanan (siapa, kapan, apa) sebagai jejak audit, serta menyediakan ringkasan monitoring untuk Sales Manager.

### 3.7.2 Use Case

| UC-7-A | Melihat Riwayat Aktivitas Pesanan |
| :---: | ----- |
| **Aktor Utama** | Sales Representative / Sales Manager |
| **Pemangku Kepentingan** | Sales, Accounts |
| **Pemicu** | User ingin mengetahui riwayat sebuah pesanan |
| **Pra-kondisi** | User memiliki akses Read doctype Order Activity Log |
| **Pasca-kondisi** | Riwayat aktivitas tampil berurutan |
| **Skenario Sukses Utama** | 1. Buka Sales Order<br/>2. Klik **E-Sign → View Activity Log**<br/>3. Daftar aktivitas tampil (mis. Agreement Created → Signing Link Sent → Agreement Viewed → Agreement Signed → Payment Succeeded) |
| **Ekstensi** | 2a. Aktivitas penting juga tampil di timeline (komentar) Sales Order |
| **Prioritas** | Medium |
| **Persyaratan Khusus** | Log tidak dapat diubah atau dihapus oleh user biasa |
| **Pertanyaan Terbuka** | — |

| UC-7-B | Monitoring Status Pesanan |
| :---: | ----- |
| **Aktor Utama** | Sales Manager |
| **Pemangku Kepentingan** | Sales |
| **Pemicu** | User membuka Workspace Sales E-Sign |
| **Pra-kondisi** | User memiliki role Sales Manager |
| **Pasca-kondisi** | Ringkasan status tampil |
| **Skenario Sukses Utama** | 1. Buka Workspace **Sales E-Sign**<br/>2. Lihat kartu angka: Awaiting Signature, Awaiting Payment, Paid This Month, Ditolak/Kedaluwarsa<br/>3. Klik kartu untuk melihat daftar pesanan terkait |
| **Ekstensi** | — |
| **Prioritas** | Low |
| **Persyaratan Khusus** | — |
| **Pertanyaan Terbuka** | — |

### 3.7.3 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-7-A-1 | Create doctype: Order Activity Log | module: Sales Esign<br/>naming: hash<br/>Read only; hanya System Manager yang dapat menghapus |
| SPEC-7-A-2 | Add logic: log events | Setiap perubahan status Sales Agreement, Payment Link, dan Payment Attempt dicatat. Event: Agreement Created, Signing Link Sent, Agreement Viewed, Agreement Signed, Agreement Rejected, Agreement Expired, Agreement Cancelled, Signing Link Resent, Payment Link Created, Payment Link Sent, Payment Initiated, Payment Succeeded, Payment Failed, Payment Link Expired, Payment Link Cancelled, Payment Entry Created, Payment Entry Cancelled, Order Changed |
| SPEC-7-B-1 | Create workspace: Sales E-Sign | Shortcut: Sales Order, Sales Agreement, Payment Link, Payment Attempt, Order Activity Log, Sales E-Sign Settings. Number card: Awaiting Signature, Awaiting Payment, Paid This Month, Ditolak/Kedaluwarsa |

### 3.7.4 Form Elements

#### 3.7.4.1 Order Activity Log

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pembuatan Doctype Order Activity Log** | | | | | | | |
| SPEC-7-A-1 Create doctype: Order Activity Log | | | | | | | |
| 1 | Sales Order | sales_order | New field | Link | Yes | No | options: Sales Order; in list view; in standard filter |
| 2 | Reference Type | reference_doctype | New field | Link | | No | options: DocType |
| 3 | Reference Name | reference_name | New field | Dynamic Link | | No | options: reference_doctype |
| 4 | Event | event | New field | Select | Yes | No | lihat SPEC-7-A-2; in list view |
| 5 | | column_break_1 | New field | Column Break | | | |
| 6 | From Status | from_status | New field | Data | | No | |
| 7 | To Status | to_status | New field | Data | | No | |
| 8 | Actor Type | actor_type | New field | Select | | No | options: User, Customer, Gateway, System |
| 9 | Actor | actor | New field | Data | | No | user / email Customer / nama gateway |
| 10 | IP Address | ip_address | New field | Data | | No | |
| 11 | Message | message | New field | Small Text | | No | |
| 12 | Data | data | New field | Code | | No | options: JSON |

---

## 3.8 Pembuatan Doctype Sales E-Sign Settings

### 3.8.1 Tujuan/Deskripsi

Menyediakan pengaturan sistem yang dapat diubah oleh Sales Manager tanpa perubahan kode.

### 3.8.2 Persyaratan Fungsional

| ID Spesifikasi | Deskripsi Spesifikasi | Aturan Bisnis/Ketergantungan Data |
| ----- | ----- | ----- |
| SPEC-8-A-1 | Create single doctype: Sales E-Sign Settings | module: Sales Esign; Single; akses: Sales Manager & System Manager |
| SPEC-8-A-2 | Add default data on install | Saat aplikasi di-install: isi nilai default, buat Mode of Payment "Online Payment" (jika belum ada) yang terhubung ke akun Bank default Company, dan buat kode rahasia webhook secara acak |

### 3.8.3 Form Elements

#### 3.8.3.1 Sales E-Sign Settings

| Index | Field Label | Field Name | Status | UI Control | Mand | Editable | Remarks |
| ----- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Pembuatan Doctype Sales E-Sign Settings** | | | | | | | |
| SPEC-8-A-1 Create single doctype: Sales E-Sign Settings | | | | | | | |
| 1 | Default Terms and Conditions | default_terms | New field | Text Editor | Yes | Yes | dipakai jika Sales Order tidak memiliki S&K |
| 2 | Signing Link Validity (Hours) | signing_link_validity_hours | New field | Int | Yes | Yes | default: 72 |
| 3 | Payment Link Validity (Hours) | payment_link_validity_hours | New field | Int | Yes | Yes | default: 24 |
| 4 | Max Payment Attempts | max_payment_attempts | New field | Int | Yes | Yes | default: 5 |
| 5 | Mode of Payment | mode_of_payment | New field | Link | Yes | Yes | options: Mode of Payment |
| 6 | Payment Gateway | payment_gateway | New field | Select | Yes | Yes | options: Simulated (disiapkan: Midtrans, Xendit) |
| 7 | Webhook Secret | webhook_secret | New field | Password | Yes | Yes | dibuat otomatis |

---

# 4. Aturan Bisnis & Validasi

Ringkasan seluruh aturan bisnis yang diterapkan sistem.

| No | Aturan | Kapan Dicek | Jika Dilanggar |
| :---: | :---- | :---- | :---- |
| 1 | Customer wajib memiliki email | Submit Sales Order | Submit ditolak |
| 2 | Grand Total harus lebih dari 0 | Submit Sales Order | Submit ditolak |
| 3 | Satu Sales Order hanya memiliki satu perjanjian aktif | Pembuatan perjanjian | Perjanjian tidak dibuat |
| 4 | Perjanjian hanya bisa ditandatangani jika status Pending/Viewed, belum kedaluwarsa, dan Sales Order masih aktif | Tanda tangan | Pesan status ke Customer |
| 5 | Nama, tanda tangan, dan persetujuan S&K wajib diisi | Tanda tangan | Pesan error di form |
| 6 | Alasan penolakan wajib diisi | Tolak perjanjian | Pesan error di form |
| 7 | **Pembayaran hanya bisa dilakukan setelah perjanjian ditandatangani** | Pembuatan link & pembayaran | Link tidak dibuat / pembayaran ditolak |
| 8 | Isi pesanan saat dibayar harus sama dengan saat ditandatangani | Mulai pembayaran | Pembayaran diblokir |
| 9 | Satu Sales Order hanya memiliki satu link pembayaran aktif | Pembuatan link | Link tidak dibuat |
| 10 | Nominal yang dibayar harus sama dengan tagihan | Hasil pembayaran | Percobaan dianggap gagal |
| 11 | Satu transaksi hanya boleh tercatat satu kali | Hasil pembayaran | Notifikasi duplikat diabaikan |
| 12 | Maksimal 5 percobaan gagal per link | Pembayaran gagal | Link dibatalkan, Sales Rep dinotifikasi |
| 13 | Pesanan yang sudah dibayar tidak boleh diubah atau dibatalkan | Update Items / Cancel Sales Order | Perubahan ditolak |
| 14 | Pesanan yang diubah wajib ditandatangani ulang | Update Items | Perjanjian lama dibatalkan, perjanjian baru dikirim |
| 15 | Link tanda tangan berlaku 72 jam, link pembayaran 24 jam | Setiap akses & scheduler | Status Expired |
| 16 | Perjanjian, link pembayaran, dan percobaan pembayaran hanya dapat dibuat oleh sistem | Create manual | Tidak tersedia untuk user |

---

# 5. Penanganan Kondisi Khusus

| No | Kondisi | Penanganan Sistem |
| :---: | :---- | :---- |
| 1 | Customer klik **Tanda Tangani** dua kali | Hanya klik pertama yang diproses; klik kedua mendapat pesan "sudah ditandatangani". Tombol juga dinonaktifkan setelah diklik. |
| 2 | Customer membuka link lama setelah dikirim ulang | Link lama tidak berlaku: "Link tidak valid." |
| 3 | Sales Rep mengubah harga setelah Customer tanda tangan | Perjanjian & link pembayaran lama dibatalkan otomatis, perjanjian baru dikirim. |
| 4 | Payment gateway mengirim notifikasi berhasil dua kali | Notifikasi kedua diabaikan; hanya ada satu Payment Entry. |
| 5 | Notifikasi pembayaran palsu (bukan dari gateway) | Ditolak karena kode verifikasi tidak cocok. |
| 6 | Nominal pembayaran berbeda dari tagihan | Percobaan dianggap gagal dan dicatat untuk diperiksa. |
| 7 | Payment Entry gagal dibuat (mis. akun belum disetel) | Semua perubahan dibatalkan, error dicatat, pembayaran bisa diproses ulang. |
| 8 | Customer sedang membayar saat link kedaluwarsa | Jika pembayaran sudah dimulai sebelum kedaluwarsa, hasil berhasil tetap diterima. |
| 9 | Sales Order dibatalkan saat Customer sedang di halaman bayar | Pembayaran ditolak; jika dana sudah terpotong, dicatat untuk refund manual. |
| 10 | Email gagal terkirim | Email dicoba ulang otomatis oleh sistem; Sales Rep dapat menyalin link secara manual. |
| 11 | Customer menolak perjanjian | Sales Rep merevisi pesanan (Cancel → Amend → Submit), perjanjian baru dikirim. |
| 12 | Accounts membatalkan Payment Entry | Status pembayaran di Payment Link & Sales Order ikut diperbarui. |

---

# 6. Lampiran Teknis (Ringkas)

> Rincian teknis lengkap (API request/response, database schema & DDL, keamanan, struktur kode) tersedia di dokumen **TECHNICAL-DESIGN.md** (Technical Design).

## 6.1 Tech Stack

| Komponen | Teknologi | Versi |
| :---- | :---- | :---- |
| Framework | Frappe Framework | 15.92.0 |
| ERP | ERPNext | 15.92.2 |
| Bahasa | Python | 3.12.3 |
| Database | MariaDB | 10.6.27 |
| Cache & Queue | Redis (+ RQ untuk background job) | — |
| Halaman Customer | Jinja + HTML + Bootstrap (bawaan Frappe) + JavaScript | — |
| Kotak tanda tangan | jSignature (bawaan Frappe, dipakai oleh fieldtype Signature) | bawaan |
| Scheduler | Frappe scheduler (`scheduler_events`, Redis + RQ) | bawaan |
| Notifikasi | Frappe Notification + Email Queue | bawaan |
| Tool | bench CLI, Git, GitHub | 5.31.0 |

## 6.2 Pihak Ketiga

| Kebutuhan | Yang Dipakai | Keterangan |
| :---- | :---- | :---- |
| Tanda tangan elektronik | **Internal** (jSignature bawaan Frappe + jejak audit + hash) | Tidak memakai layanan berbayar. Dapat diganti penyedia tersertifikasi (Privy / VIDA / Peruri / DocuSign). |
| Payment gateway | **Simulasi internal** | Meniru alur gateway asli (redirect + notifikasi terverifikasi). Dapat diganti Midtrans / Xendit. |
| Email & notifikasi | Email Queue + Notification bawaan Frappe | Produksi: SMTP (Google Workspace, SendGrid, dll.) |
| Scheduler | Scheduler bawaan Frappe | Tidak memakai cron OS / Celery |

> **Tidak ada library atau layanan pihak ketiga tambahan.** Seluruh komponen menggunakan fitur bawaan Frappe / ERPNext.

## 6.3 Relasi Data

```mermaid
erDiagram
    CUSTOMER ||--o{ SALES_ORDER : "memesan"
    SALES_ORDER ||--|{ SALES_ORDER_ITEM : "berisi"
    SALES_ORDER ||--o{ SALES_AGREEMENT : "punya (1 aktif)"
    SALES_AGREEMENT ||--o{ PAYMENT_LINK : "menghasilkan"
    PAYMENT_LINK ||--o{ PAYMENT_ATTEMPT : "dicoba"
    PAYMENT_LINK |o--o| PAYMENT_ENTRY : "lunas oleh"
    SALES_ORDER ||--o{ ORDER_ACTIVITY_LOG : "dicatat di"
```

| Relasi | Keterangan |
| :---- | :---- |
| Sales Order → Sales Agreement | Satu pesanan bisa punya beberapa perjanjian (riwayat), tetapi hanya **satu yang aktif** |
| Sales Agreement → Payment Link | Link dibuat setelah tanda tangan; bisa dibuat ulang jika kedaluwarsa, tetapi hanya **satu yang Unpaid** |
| Payment Link → Payment Attempt | Satu link bisa dicoba bayar beberapa kali |
| Payment Link → Payment Entry | Satu link lunas oleh tepat satu Payment Entry |
| Sales Order → Order Activity Log | Seluruh riwayat aktivitas per pesanan |

## 6.4 Daftar API (Ringkas)

Prinsip: **pakai REST API standar Frappe (`/api/resource`) jika cukup**; custom API hanya untuk aksi Customer (tanpa login), webhook gateway, dan pembuatan ulang link.

**Custom API (7)**

| Endpoint | Akses | Fungsi |
| :---- | :---- | :---- |
| `sales_esign.api.public.sign_agreement` | Customer (token) | Tanda tangan |
| `sales_esign.api.public.reject_agreement` | Customer (token) | Tolak perjanjian |
| `sales_esign.api.public.initiate_payment` | Customer (token) | Mulai pembayaran |
| `sales_esign.api.gateway.simulate_result` | Gateway simulasi | Hasil simulasi berhasil/gagal |
| `sales_esign.api.gateway.webhook` | Gateway (HMAC) | Notifikasi hasil pembayaran |
| `sales_esign.api.internal.resend_signing_link` | Login (Sales User) | Kirim ulang / salin link tanda tangan |
| `sales_esign.api.internal.resend_payment_link` | Login (Sales User) | Kirim ulang / salin link pembayaran |

**REST standar Frappe**

| Endpoint | Fungsi |
| :---- | :---- |
| `GET /api/resource/Sales Order/<name>` | Status pesanan (agreement_status, payment_status) |
| `GET /api/resource/Sales Agreement` | Daftar / detail perjanjian |
| `GET /api/resource/Payment Link` | Daftar / detail link pembayaran |
| `GET /api/resource/Payment Attempt` | Riwayat percobaan bayar |
| `GET /api/resource/Order Activity Log` | Riwayat aktivitas |
| `GET/PUT /api/resource/Sales E-Sign Settings/Sales E-Sign Settings` | Pengaturan |

**Halaman Customer** (`/sign`, `/pay`, `/pay/gateway`) menampilkan data secara server-side, tanpa endpoint JSON terpisah.

## 6.5 Cara Menjalankan

```bash
cd frappe-bench
bench get-app https://github.com/<username>/sales_esign
bench --site <site> install-app sales_esign
bench --site <site> migrate
bench start
```

Kemudian buka `http://<site>:8000/app/sales-order`, buat dan submit Sales Order, lalu ikuti link pada email (Email Queue) atau tombol **E-Sign → Copy Signing Link**.
