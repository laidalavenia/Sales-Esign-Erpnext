Payment for Sales Order **{{ doc.sales_order }}** of **{{ frappe.utils.fmt_money(doc.amount, currency=doc.currency) }}** has been received.

Payment Entry: **{{ doc.payment_entry }}**. The order is ready to be processed.
