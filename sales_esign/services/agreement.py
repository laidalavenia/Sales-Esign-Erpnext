import frappe
from frappe import _
from frappe.utils import add_to_date, cint, now_datetime, strip_html

from sales_esign.exceptions import InvalidStateError, InvalidTokenError
from sales_esign.sales_esign.doctype.sales_e_sign_settings.sales_e_sign_settings import get_settings
from sales_esign.services import notification, set_order_status
from sales_esign.utils.activity import log_event
from sales_esign.utils.agreement_document import attach_signed_pdf
from sales_esign.utils.hashing import compute_document_hash
from sales_esign.utils.tokens import generate_token, hash_token

ACTIVE_STATUSES = ("Pending", "Viewed", "Signed")
MAX_SIGNATURE_BYTES = 500 * 1024


def get_customer_email(sales_order):
	return sales_order.contact_email or frappe.db.get_value("Customer", sales_order.customer, "email_id")


def get_terms(sales_order):
	return sales_order.terms or get_settings().default_terms


def signing_expiry():
	return add_to_date(now_datetime(), hours=cint(get_settings().signing_link_validity_hours))


def get_active_agreement(sales_order_name):
	name = frappe.db.get_value(
		"Sales Agreement",
		{"sales_order": sales_order_name, "status": ("in", ACTIVE_STATUSES)},
		"name",
		order_by="creation desc",
	)
	return frappe.get_doc("Sales Agreement", name) if name else None


def create_agreement(sales_order, replaces=None):
	if get_active_agreement(sales_order.name):
		frappe.throw(_("This Sales Order already has an active agreement."), InvalidStateError)

	terms = get_terms(sales_order)
	raw_token = generate_token()
	agreement = frappe.get_doc(
		{
			"doctype": "Sales Agreement",
			"sales_order": sales_order.name,
			"customer": sales_order.customer,
			"customer_name": sales_order.customer_name,
			"customer_email": get_customer_email(sales_order),
			"status": "Pending",
			"sales_person": sales_order.owner,
			"expires_at": signing_expiry(),
			"amended_from_agreement": replaces,
			"currency": sales_order.currency,
			"grand_total": sales_order.grand_total,
			"document_hash": compute_document_hash(sales_order, terms),
			"terms": terms,
			"sent_at": now_datetime(),
			"token_hash": hash_token(raw_token),
		}
	).insert(ignore_permissions=True)

	set_order_status(
		sales_order,
		agreement_status="Pending",
		sales_agreement=agreement.name,
		payment_status="Not Applicable",
		payment_link=None,
	)
	log_event(sales_order.name, "Agreement Created", agreement, to_status="Pending")

	notification.send_signing_request(agreement, raw_token)
	log_event(sales_order.name, "Signing Link Sent", agreement, message=agreement.customer_email)
	return agreement, raw_token


def get_agreement_by_token(token, for_update=False):
	name = frappe.db.get_value("Sales Agreement", {"token_hash": hash_token(token)}, "name") if token else None
	if not name:
		frappe.throw(_("This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative."), InvalidTokenError)
	return frappe.get_doc("Sales Agreement", name, for_update=for_update)


def load_for_page(token):
	"""Returns errors in the result instead of raising, so the page can render them."""
	out = frappe._dict(agreement=None, error=None, notice=None)
	try:
		agreement = get_agreement_by_token(token)
	except InvalidTokenError:
		out.error = _("This link is invalid or has been replaced. Please use the latest link sent to your email, or contact your sales representative.")
		return out

	if agreement.status in ("Pending", "Viewed") and agreement.is_link_expired():
		expire(agreement)

	if agreement.status == "Expired":
		out.error = _("This link has expired. Please contact your sales representative.")
		return out
	if agreement.status == "Cancelled":
		out.error = _("This link is no longer valid. Please contact your sales representative.")
		return out

	if agreement.status == "Pending":
		agreement.mark_viewed()
		set_order_status(agreement.sales_order, agreement_status="Viewed")
		log_event(
			agreement.sales_order,
			"Agreement Viewed",
			agreement,
			from_status="Pending",
			to_status="Viewed",
			actor_type="Customer",
			actor=agreement.customer_email,
		)
	elif agreement.status == "Signed":
		out.notice = _("This agreement has been signed. The payment link has been sent to your email.")
	elif agreement.status == "Rejected":
		out.notice = _("This agreement has been rejected.")

	out.agreement = agreement
	return out


def validate_signer_name(signer_name):
	signer_name = (signer_name or "").strip()
	if not 3 <= len(signer_name) <= 140:
		frappe.throw(_("Full name is required (3–140 characters)."))
	return signer_name


def validate_signature_image(signature):
	prefix = "data:image/png;base64,"
	if not signature or not signature.startswith(prefix) or len(signature) <= len(prefix) + 100:
		frappe.throw(_("Signature is required."))
	if len(signature) > MAX_SIGNATURE_BYTES:
		frappe.throw(_("The signature image is too large."))
	return signature


def assert_order_unchanged(agreement):
	sales_order = frappe.get_doc("Sales Order", agreement.sales_order)
	if compute_document_hash(sales_order, agreement.terms) != agreement.document_hash:
		frappe.throw(
			_("The order has changed since the agreement was created. Please contact your sales representative."), InvalidStateError
		)


def sign(agreement, signer_name, signature, agree_terms, ip=None, user_agent=None):
	from sales_esign.services import payment

	agreement.assert_signable()
	signer_name = validate_signer_name(signer_name)
	validate_signature_image(signature)
	if not cint(agree_terms):
		frappe.throw(_("You must agree to the terms and conditions."))
	assert_order_unchanged(agreement)

	from_status = agreement.status
	agreement.mark_signed(signer_name, signature, ip=ip, user_agent=user_agent)
	set_order_status(agreement.sales_order, agreement_status="Signed")
	log_event(
		agreement.sales_order,
		"Agreement Signed",
		agreement,
		from_status=from_status,
		to_status="Signed",
		actor_type="Customer",
		actor=signer_name,
		data={"document_hash": agreement.document_hash, "user_agent": user_agent},
	)

	pdf = attach_signed_pdf(agreement)
	link, raw_token = payment.create_payment_link(agreement)
	notification.send_payment_request(link, raw_token, agreement_pdf=pdf)
	log_event(agreement.sales_order, "Payment Link Sent", link, message=link.customer_email)
	return link, raw_token


def reject(agreement, reason):
	agreement.assert_signable()
	reason = strip_html(reason or "").strip()
	if len(reason) < 5:
		frappe.throw(_("A rejection reason is required (at least 5 characters)."))

	from_status = agreement.status
	agreement.mark_rejected(reason)
	set_order_status(agreement.sales_order, agreement_status="Rejected")
	log_event(
		agreement.sales_order,
		"Agreement Rejected",
		agreement,
		from_status=from_status,
		to_status="Rejected",
		actor_type="Customer",
		actor=agreement.customer_email,
		message=reason,
	)


def expire(agreement):
	from_status = agreement.status
	agreement.mark_expired()
	set_order_status(agreement.sales_order, agreement_status="Expired")
	log_event(agreement.sales_order, "Agreement Expired", agreement, from_status=from_status, to_status="Expired")


def cancel_for_order(sales_order, reason):
	from sales_esign.services import payment

	cancelled = None
	for name in frappe.get_all(
		"Sales Agreement",
		filters={"sales_order": sales_order.name, "status": ("in", ("Pending", "Viewed", "Signed", "Expired"))},
		pluck="name",
	):
		agreement = frappe.get_doc("Sales Agreement", name, for_update=True)
		from_status = agreement.status
		agreement.mark_cancelled(reason)
		log_event(
			sales_order.name,
			"Agreement Cancelled",
			agreement,
			from_status=from_status,
			to_status="Cancelled",
			message=reason,
		)
		cancelled = agreement

	payment.cancel_for_order(sales_order, reason)
	if cancelled:
		set_order_status(sales_order, agreement_status="Cancelled")
	return cancelled


def supersede(sales_order):
	old = sales_order.sales_agreement
	cancel_for_order(sales_order, _("Sales Order changed"))
	log_event(sales_order.name, "Order Changed", sales_order, message=_("New agreement sent to the customer"))
	return create_agreement(sales_order, replaces=old)


def resend(sales_order, send_email=True):
	if not sales_order.sales_agreement:
		frappe.throw(_("This Sales Order has no Sales Agreement yet."), InvalidStateError)

	agreement = frappe.get_doc("Sales Agreement", sales_order.sales_agreement, for_update=True)
	if agreement.status not in ("Pending", "Viewed", "Expired"):
		frappe.throw(
			_("The link cannot be resent because the agreement is already {0}.").format(_(agreement.status)),
			InvalidStateError,
		)

	from_status = agreement.status
	raw_token = generate_token()
	agreement.reissue(hash_token(raw_token), signing_expiry())
	set_order_status(sales_order, agreement_status="Pending")

	if send_email:
		notification.send_signing_request(agreement, raw_token)
	log_event(
		sales_order.name,
		"Signing Link Resent",
		agreement,
		from_status=from_status,
		to_status="Pending",
		message=agreement.customer_email if send_email else _("Link copied (no email sent)"),
	)
	return {
		"url": notification.signing_url(raw_token),
		"sent_to": agreement.customer_email if send_email else None,
		"expires_at": agreement.expires_at,
	}

