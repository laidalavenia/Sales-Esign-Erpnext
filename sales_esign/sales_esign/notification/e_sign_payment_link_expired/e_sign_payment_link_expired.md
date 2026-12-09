Payment link **{{ doc.name }}** for Sales Order **{{ doc.sales_order }}** is **{{ doc.status }}**.

{% if doc.cancel_reason %}**Reason:** {{ doc.cancel_reason }}

{% endif %}Use **E-Sign → Resend Payment Link** on the Sales Order if the customer still wants to pay.
