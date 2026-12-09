# Copyright (c) 2026, Laida L and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class SalesESignSettings(Document):
	def validate(self):
		for fieldname in ("signing_link_validity_hours", "payment_link_validity_hours", "max_payment_attempts"):
			if cint(self.get(fieldname)) <= 0:
				frappe.throw(_("{0} must be greater than 0.").format(_(self.meta.get_label(fieldname))))


def get_settings():
	return frappe.get_cached_doc("Sales E-Sign Settings")


def get_webhook_secret() -> str:
	secret = get_settings().get_password("webhook_secret", raise_exception=False)
	if not secret:
		frappe.throw(_("Webhook Secret is not set in Sales E-Sign Settings."))
	return secret
