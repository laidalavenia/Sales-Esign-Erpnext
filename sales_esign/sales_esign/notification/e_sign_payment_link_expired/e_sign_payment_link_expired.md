Link pembayaran **{{ doc.name }}** untuk Sales Order **{{ doc.sales_order }}** berstatus **{{ doc.status }}**.

{% if doc.cancel_reason %}**Alasan:** {{ doc.cancel_reason }}

{% endif %}Gunakan tombol **E-Sign → Resend Payment Link** di Sales Order jika customer masih ingin membayar.
