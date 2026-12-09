Yth. Pelanggan,

Pembayaran Anda telah kami terima.

| | |
|---|---|
| No. Pesanan | {{ doc.sales_order }} |
| Jumlah | {{ frappe.utils.fmt_money(doc.amount, currency=doc.currency) }} |
| Tanggal | {{ frappe.utils.format_datetime(doc.paid_at) }} |
| No. Pembayaran | {{ doc.payment_entry }} |

Terima kasih atas pesanan Anda.
