import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import now_datetime

from sales_esign.gateways import get_gateway
from sales_esign.services import payment as payment_service


@frappe.whitelist(allow_guest=True, methods=["POST"])
def webhook():
	raw_body = frappe.request.get_data()
	return payment_service.handle_webhook(raw_body, frappe.get_request_header("X-Signature"))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def simulate_result(gateway_reference, result):
	"""Simulated gateway only: acts as the gateway server and sends a signed webhook payload."""
	if result not in ("success", "failed"):
		frappe.throw(_("Result harus 'success' atau 'failed'."))

	attempt = frappe.db.get_value(
		"Payment Attempt", {"gateway_reference": gateway_reference, "gateway": "Simulated"}, ["amount", "payment_link"], as_dict=True
	)
	if not attempt:
		frappe.throw(_("Gateway reference tidak dikenal."), frappe.DoesNotExistError)

	payload = {
		"gateway_reference": gateway_reference,
		"status": result,
		"amount": attempt.amount,
		"currency": frappe.db.get_value("Payment Link", attempt.payment_link, "currency"),
		"paid_at": str(now_datetime()) if result == "success" else None,
		"failure_reason": None if result == "success" else _("Pembayaran ditolak oleh bank (simulasi)"),
	}
	raw_body = json.dumps(payload).encode()
	signature = get_gateway("Simulated").sign_payload(raw_body)
	return payment_service.handle_webhook(raw_body, signature)
