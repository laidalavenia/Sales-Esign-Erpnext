Dear Customer,

We have received your payment.

| | |
|---|---|
| Order No. | {{ doc.sales_order }} |
| Amount | {{ frappe.utils.fmt_money(doc.amount, currency=doc.currency) }} |
| Date | {{ frappe.utils.format_datetime(doc.paid_at) }} |
| Payment No. | {{ doc.payment_entry }} |

Thank you for your order.
