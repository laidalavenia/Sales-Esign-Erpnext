import frappe
from frappe import _
from frappe.utils import get_url


def signing_url(token: str) -> str:
	return get_url(f"/sign?token={token}")


def payment_url(token: str) -> str:
	return get_url(f"/pay?token={token}")


def send_signing_request(agreement, raw_token):
	"""Sent from code, not a Notification, because the raw token is never stored."""
	frappe.sendmail(
		recipients=[agreement.customer_email],
		subject=_("Perjanjian Pesanan {0} Menunggu Tanda Tangan Anda").format(agreement.sales_order),
		template="signing_request",
		args={"agreement": agreement, "url": signing_url(raw_token)},
		reference_doctype="Sales Agreement",
		reference_name=agreement.name,
	)


def send_payment_request(link, raw_token, agreement_pdf=None):
	attachments = []
	if agreement_pdf:
		attachments.append({"fname": f"{link.sales_agreement}.pdf", "fcontent": agreement_pdf})

	frappe.sendmail(
		recipients=[link.customer_email],
		subject=_("Pembayaran Pesanan {0}").format(link.sales_order),
		template="payment_request",
		args={"link": link, "url": payment_url(raw_token)},
		attachments=attachments,
		reference_doctype="Payment Link",
		reference_name=link.name,
	)
