"""Guest endpoints. Access is authorized by the token in the emailed link."""

import frappe
from frappe.rate_limiter import rate_limit

from sales_esign.services import agreement as agreement_service
from sales_esign.services import notification
from sales_esign.services import payment as payment_service


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def sign_agreement(token, signer_name, signature, agree_terms=0):
	agreement = agreement_service.get_agreement_by_token(token, for_update=True)
	link, raw_token = agreement_service.sign(
		agreement,
		signer_name,
		signature,
		agree_terms,
		ip=getattr(frappe.local, "request_ip", None),
		user_agent=frappe.get_request_header("User-Agent"),
	)
	return {
		"agreement": agreement.name,
		"status": agreement.status,
		"signed_at": agreement.signed_at,
		"document_hash": agreement.document_hash,
		"payment_url": notification.payment_url(raw_token),
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def reject_agreement(token, reason):
	agreement = agreement_service.get_agreement_by_token(token, for_update=True)
	agreement_service.reject(agreement, reason)
	return {"agreement": agreement.name, "status": agreement.status}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def initiate_payment(token):
	return payment_service.initiate(token)
