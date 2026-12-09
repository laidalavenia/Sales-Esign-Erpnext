import hashlib
import hmac
from urllib.parse import urlencode

import frappe
from frappe.utils import get_url, nowdate

from sales_esign.gateways.base import PaymentGateway
from sales_esign.sales_esign.doctype.sales_e_sign_settings.sales_e_sign_settings import get_webhook_secret


class SimulatedGateway(PaymentGateway):
	"""/pay/gateway plays the hosted payment page; results go through the same
	HMAC-signed webhook path a real gateway would use."""

	name = "Simulated"

	def create_charge(self, payment_link, return_url):
		reference = f"SIM-{nowdate().replace('-', '')}-{frappe.generate_hash(length=8).upper()}"
		return {"reference": reference, "redirect_url": self.get_redirect_url(reference, return_url)}

	def get_redirect_url(self, reference, return_url):
		return get_url(f"/pay/gateway?{urlencode({'ref': reference, 'return': return_url})}")

	def sign_payload(self, raw_body):
		return hmac.new(get_webhook_secret().encode(), raw_body, hashlib.sha256).hexdigest()

	def verify_webhook(self, raw_body, signature):
		if not signature:
			return False
		return hmac.compare_digest(self.sign_payload(raw_body), signature)
