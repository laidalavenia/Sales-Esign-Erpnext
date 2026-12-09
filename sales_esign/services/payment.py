import json

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, get_datetime, getdate, now_datetime

from sales_esign.exceptions import InvalidSignatureError, InvalidStateError, InvalidTokenError
from sales_esign.gateways import get_gateway
from sales_esign.sales_esign.doctype.sales_e_sign_settings.sales_e_sign_settings import get_settings
from sales_esign.services import notification, set_order_status
from sales_esign.utils.activity import log_event
from sales_esign.utils.tokens import generate_token, hash_token

PENDING_ATTEMPT_TIMEOUT_MINUTES = 30


def payment_expiry():
	return add_to_date(now_datetime(), hours=cint(get_settings().payment_link_validity_hours))


def get_outstanding_amount(sales_order):
	return flt(flt(sales_order.rounded_total or sales_order.grand_total) - flt(sales_order.advance_paid))


def create_payment_link(agreement):
	if agreement.status != "Signed":
		frappe.throw(_("The agreement has not been signed."), InvalidStateError)
	if frappe.db.exists("Payment Link", {"sales_order": agreement.sales_order, "status": "Unpaid"}):
		frappe.throw(_("This Sales Order already has an active payment link."), InvalidStateError)

	sales_order = frappe.get_doc("Sales Order", agreement.sales_order)
	amount = get_outstanding_amount(sales_order)
	if amount <= 0:
		frappe.throw(_("There is no outstanding amount to pay."), InvalidStateError)

	raw_token = generate_token()
	link = frappe.get_doc(
		{
			"doctype": "Payment Link",
			"sales_order": sales_order.name,
			"sales_agreement": agreement.name,
			"customer": sales_order.customer,
			"customer_email": agreement.customer_email,
			"sales_person": agreement.sales_person,
			"status": "Unpaid",
			"currency": sales_order.currency,
			"amount": amount,
			"expires_at": payment_expiry(),
			"gateway": get_settings().payment_gateway,
			"token_hash": hash_token(raw_token),
		}
	).insert(ignore_permissions=True)

	set_order_status(sales_order.name, payment_status="Link Sent", payment_link=link.name)
	log_event(sales_order.name, "Payment Link Created", link, to_status="Unpaid")
	return link, raw_token


def get_link_by_token(token, for_update=False):
	name = frappe.db.get_value("Payment Link", {"token_hash": hash_token(token)}, "name") if token else None
	if not name:
		frappe.throw(_("This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."), InvalidTokenError)
	return frappe.get_doc("Payment Link", name, for_update=for_update)


def get_pending_attempt(link_name):
	name = frappe.db.get_value(
		"Payment Attempt", {"payment_link": link_name, "status": "Pending"}, "name", order_by="creation desc"
	)
	return frappe.get_doc("Payment Attempt", name) if name else None


def load_for_page(token):
	"""Returns errors in the result instead of raising, so the page can render them."""
	out = frappe._dict(link=None, error=None, notice=None, last_attempt=None, attempts_left=0, can_pay=False)
	try:
		link = get_link_by_token(token)
	except InvalidTokenError:
		out.error = _("This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative.")
		return out

	if link.status == "Unpaid" and link.is_link_expired() and not get_pending_attempt(link.name):
		expire(link)

	out.link = link
	out.attempts_left = max(cint(get_settings().max_payment_attempts) - cint(link.failed_attempt_count), 0)
	last = frappe.get_all(
		"Payment Attempt",
		filters={"payment_link": link.name},
		fields=["name", "status", "failure_reason", "creation"],
		order_by="creation desc",
		limit=1,
	)
	out.last_attempt = last[0] if last else None

	if link.status == "Paid":
		out.notice = _("Payment received. Thank you!")
	elif link.status == "Expired":
		out.error = _("This payment link has expired. Please contact your sales representative.")
	elif link.status == "Cancelled":
		out.error = _("This payment link is no longer valid. Please contact your sales representative.")
	else:
		out.can_pay = True
	return out


def initiate(token):
	from sales_esign.services.agreement import assert_order_unchanged

	link = get_link_by_token(token, for_update=True)
	link.assert_payable()

	so_docstatus, so_status = frappe.db.get_value("Sales Order", link.sales_order, ["docstatus", "status"])
	if so_docstatus != 1 or so_status in ("Closed", "Cancelled", "On Hold"):
		frappe.throw(_("This order is no longer active."), InvalidStateError)
	agreement = frappe.get_doc("Sales Agreement", link.sales_agreement)
	if agreement.status != "Signed":
		frappe.throw(_("The agreement for this order is no longer valid."), InvalidStateError)
	assert_order_unchanged(agreement)

	gateway = get_gateway(link.gateway)
	return_url = notification.payment_url(token)

	# One pending attempt per link: clicking Pay again resumes it
	attempt = get_pending_attempt(link.name)
	if attempt:
		return {
			"payment_attempt": attempt.name,
			"gateway_reference": attempt.gateway_reference,
			"redirect_url": gateway.get_redirect_url(attempt.gateway_reference, return_url),
		}

	charge = gateway.create_charge(link, return_url)
	attempt = frappe.get_doc(
		{
			"doctype": "Payment Attempt",
			"payment_link": link.name,
			"sales_order": link.sales_order,
			"gateway": gateway.name,
			"gateway_reference": charge["reference"],
			"status": "Pending",
			"amount": link.amount,
			"client_ip": getattr(frappe.local, "request_ip", None),
		}
	).insert(ignore_permissions=True)

	link.register_attempt()
	log_event(
		link.sales_order,
		"Payment Initiated",
		attempt,
		actor_type="Customer",
		actor=link.customer_email,
		data={"gateway_reference": attempt.gateway_reference, "amount": attempt.amount},
	)
	return {
		"payment_attempt": attempt.name,
		"gateway_reference": attempt.gateway_reference,
		"redirect_url": charge["redirect_url"],
	}


def handle_webhook(raw_body: bytes, signature: str):
	if not get_gateway(get_settings().payment_gateway).verify_webhook(raw_body, signature):
		frappe.throw(_("Invalid webhook signature."), InvalidSignatureError)

	try:
		payload = frappe._dict(json.loads(raw_body))
	except ValueError:
		frappe.throw(_("Invalid webhook payload."))

	return process_webhook(payload)


def process_webhook(payload):
	name = frappe.db.get_value("Payment Attempt", {"gateway_reference": payload.get("gateway_reference")}, "name")
	if not name:
		frappe.throw(_("Unknown gateway reference."), frappe.DoesNotExistError)

	attempt = frappe.get_doc("Payment Attempt", name, for_update=True)
	if attempt.status != "Pending":
		return {"result": "already_processed", "status": attempt.status}

	link = frappe.get_doc("Payment Link", attempt.payment_link, for_update=True)
	attempt.record_webhook(payload, getattr(frappe.local, "request_ip", None))

	if payload.get("status") != "success":
		fail(attempt, link, payload.get("failure_reason") or _("Payment failed"), payload)
		return {"result": "processed", "status": "Failed"}

	# Money was taken but the link is no longer active (e.g. order cancelled mid-payment): needs a manual refund
	if link.status != "Unpaid":
		fail(attempt, link, _("Payment link is already {0}; a manual refund is required").format(link.status), payload)
		return {"result": "processed", "status": "Failed"}
	if flt(payload.get("amount")) != flt(link.amount) or (payload.get("currency") or link.currency) != link.currency:
		fail(attempt, link, _("Amount mismatch"), payload)
		return {"result": "processed", "status": "Failed"}

	paid_at = get_datetime(payload.get("paid_at")) if payload.get("paid_at") else now_datetime()
	payment_entry = create_payment_entry(link, attempt, paid_at)

	attempt.mark_success(flt(payload.get("amount")))
	log_event(link.sales_order, "Payment Succeeded", attempt, to_status="Success", actor_type="Gateway", actor=attempt.gateway)

	link.mark_paid(payment_entry.name, paid_at)
	set_order_status(link.sales_order, payment_status="Paid")
	log_event(link.sales_order, "Payment Entry Created", payment_entry, actor_type="System")
	return {"result": "processed", "status": "Success", "payment_entry": payment_entry.name}


def fail(attempt, link, reason, payload=None):
	attempt.mark_failed(reason)
	log_event(
		link.sales_order,
		"Payment Failed",
		attempt,
		to_status="Failed",
		actor_type="Gateway",
		actor=attempt.gateway,
		message=reason,
		data=payload,
	)
	if link.status != "Unpaid":
		return

	link.register_failure()
	if cint(link.failed_attempt_count) >= cint(get_settings().max_payment_attempts):
		cancel_link(link, _("Maximum payment attempts reached"))


def create_payment_entry(link, attempt, paid_at):
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
	from erpnext.accounts.doctype.sales_invoice.sales_invoice import get_bank_cash_account

	settings = get_settings()
	if not settings.mode_of_payment:
		frappe.throw(_("Mode of Payment is not set in Sales E-Sign Settings."))

	company = frappe.db.get_value("Sales Order", link.sales_order, "company")
	bank_account = get_bank_cash_account(settings.mode_of_payment, company)["account"]

	# Webhooks arrive as Guest; create the Payment Entry as Administrator
	user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		pe = get_payment_entry(
			"Sales Order",
			link.sales_order,
			party_amount=link.amount,
			bank_account=bank_account,
			reference_date=getdate(paid_at),
			ignore_permissions=True,
		)
		pe.mode_of_payment = settings.mode_of_payment
		pe.reference_no = attempt.gateway_reference
		pe.reference_date = getdate(paid_at)
		pe.remarks = _("Online payment {0} for {1} ({2})").format(
			attempt.gateway_reference, link.sales_order, link.name
		)
		pe.flags.ignore_permissions = True
		pe.insert()
		pe.submit()
	finally:
		frappe.set_user(user)
	return pe


def expire(link):
	link.mark_expired()
	set_order_status(link.sales_order, payment_status="Expired")
	log_event(link.sales_order, "Payment Link Expired", link, from_status="Unpaid", to_status="Expired")


def cancel_link(link, reason):
	from_status = link.status
	link.mark_cancelled(reason)
	set_order_status(link.sales_order, payment_status="Cancelled")
	log_event(
		link.sales_order,
		"Payment Link Cancelled",
		link,
		from_status=from_status,
		to_status="Cancelled",
		message=reason,
	)


def cancel_for_order(sales_order, reason):
	for name in frappe.get_all(
		"Payment Link", filters={"sales_order": sales_order.name, "status": "Unpaid"}, pluck="name"
	):
		cancel_link(frappe.get_doc("Payment Link", name, for_update=True), reason)


def resend(sales_order, send_email=True):
	if sales_order.payment_status == "Paid":
		frappe.throw(_("This order has already been paid."), InvalidStateError)
	if sales_order.agreement_status != "Signed":
		frappe.throw(_("The agreement has not been signed."), InvalidStateError)

	agreement = frappe.get_doc("Sales Agreement", sales_order.sales_agreement)
	link = (
		frappe.get_doc("Payment Link", sales_order.payment_link, for_update=True)
		if sales_order.payment_link
		else None
	)

	raw_token = generate_token()
	if link and link.status == "Unpaid":
		# A new token invalidates the old link
		link.reissue(hash_token(raw_token), payment_expiry())
	else:
		link, raw_token = create_payment_link(agreement)

	if send_email:
		notification.send_payment_request(link, raw_token)
	log_event(
		sales_order.name,
		"Payment Link Resent",
		link,
		message=link.customer_email if send_email else _("Link copied (no email sent)"),
	)
	return {
		"url": notification.payment_url(raw_token),
		"sent_to": link.customer_email if send_email else None,
		"expires_at": link.expires_at,
	}


def on_payment_entry_cancel(payment_entry):
	name = frappe.db.get_value("Payment Link", {"payment_entry": payment_entry.name, "status": "Paid"}, "name")
	if not name:
		return

	link = frappe.get_doc("Payment Link", name, for_update=True)
	link.mark_cancelled(_("Payment Entry {0} cancelled").format(payment_entry.name))
	set_order_status(link.sales_order, payment_status="Cancelled")
	log_event(
		link.sales_order,
		"Payment Entry Cancelled",
		payment_entry,
		from_status="Paid",
		to_status="Cancelled",
		message=_("Payment Link {0} cancelled").format(link.name),
	)
