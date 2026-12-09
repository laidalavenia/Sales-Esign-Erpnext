import frappe
from frappe.utils import get_url

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.show_sidebar = False
	reference = frappe.form_dict.get("ref") or ""

	context.attempt = frappe.db.get_value(
		"Payment Attempt",
		{"gateway_reference": reference, "gateway": "Simulated"},
		["name", "gateway_reference", "status", "amount", "payment_link"],
		as_dict=True,
	)
	if context.attempt:
		context.currency = frappe.db.get_value("Payment Link", context.attempt.payment_link, "currency")

	# Only return to this site's /pay page (no open redirect)
	return_url = frappe.form_dict.get("return") or ""
	context.return_url = return_url if return_url.startswith(get_url("/pay?token=")) else get_url("/")
	return context
