import frappe
from frappe import _
from frappe.utils import add_to_date, now_datetime

from sales_esign.services import agreement as agreement_service
from sales_esign.services import payment as payment_service


def expire_agreements():
	for name in frappe.get_all(
		"Sales Agreement",
		filters={"status": ("in", ("Pending", "Viewed")), "expires_at": ("<", now_datetime())},
		pluck="name",
	):
		run_safely(agreement_service.expire, "Sales Agreement", name)


def expire_payment_links():
	for name in frappe.get_all(
		"Payment Link",
		filters={"status": "Unpaid", "expires_at": ("<", now_datetime())},
		pluck="name",
	):
		# Wait for a pending attempt to resolve first (see timeout_pending_attempts)
		if payment_service.get_pending_attempt(name):
			continue
		run_safely(payment_service.expire, "Payment Link", name)


def timeout_pending_attempts():
	cutoff = add_to_date(now_datetime(), minutes=-payment_service.PENDING_ATTEMPT_TIMEOUT_MINUTES)
	for name in frappe.get_all(
		"Payment Attempt", filters={"status": "Pending", "creation": ("<", cutoff)}, pluck="name"
	):

		def timeout(attempt):
			link = frappe.get_doc("Payment Link", attempt.payment_link, for_update=True)
			payment_service.fail(attempt, link, _("Timeout: tidak ada respons dari gateway"))

		run_safely(timeout, "Payment Attempt", name)


def run_safely(fn, doctype, name):
	"""One failing document must not stop the rest."""
	try:
		doc = frappe.get_doc(doctype, name, for_update=True)
		fn(doc)
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"Sales E-Sign scheduler: {doctype} {name}")
