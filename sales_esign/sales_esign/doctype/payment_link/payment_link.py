# Copyright (c) 2026, Laida L and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, get_datetime, now_datetime

from sales_esign.exceptions import InvalidStateError, LinkExpiredError

TRANSITIONS = {
	"Unpaid": ("Paid", "Expired", "Cancelled"),
	"Paid": ("Cancelled",),  # Payment Entry cancelled
	"Expired": (),
	"Cancelled": (),
}


class PaymentLink(Document):
	def validate(self):
		# token_hash is Hidden, so it can't be Mandatory in the DocType
		if not self.token_hash:
			frappe.throw(_("Token Hash is required."))
		self.validate_status_transition()

	def validate_status_transition(self):
		before = self.get_doc_before_save()
		if not before or before.status == self.status:
			return
		# Status only moves through the mark_* methods, never through a form or REST update
		if not self.flags.system_update:
			frappe.throw(_("Status is managed by the system and cannot be changed manually."), InvalidStateError)
		if self.status not in TRANSITIONS.get(before.status, ()):
			frappe.throw(
				_("Payment Link status cannot change from {0} to {1}.").format(
					_(before.status), _(self.status)
				),
				InvalidStateError,
			)

	def is_link_expired(self):
		return now_datetime() > get_datetime(self.expires_at)

	def assert_payable(self):
		from sales_esign.sales_esign.doctype.sales_e_sign_settings.sales_e_sign_settings import get_settings

		if self.status != "Unpaid":
			frappe.throw(_("This payment link is not active ({0}).").format(_(self.status)), InvalidStateError)
		if self.is_link_expired():
			frappe.throw(_("This payment link has expired. Please contact your sales representative."), LinkExpiredError)
		if cint(self.failed_attempt_count) >= cint(get_settings().max_payment_attempts):
			frappe.throw(_("Maximum payment attempts reached."), InvalidStateError)

	def register_attempt(self):
		self.attempt_count = cint(self.attempt_count) + 1
		self.system_save()

	def register_failure(self):
		self.failed_attempt_count = cint(self.failed_attempt_count) + 1
		self.system_save()

	def mark_paid(self, payment_entry, paid_at):
		self.status = "Paid"
		self.payment_entry = payment_entry
		self.paid_at = paid_at
		self.system_save()

	def mark_expired(self):
		self.status = "Expired"
		self.system_save()

	def mark_cancelled(self, reason):
		self.status = "Cancelled"
		self.cancel_reason = reason
		self.system_save()

	def reissue(self, token_hash, expires_at):
		"""New token for a resend; the previous link stops working."""
		self.token_hash = token_hash
		self.expires_at = expires_at
		self.system_save()

	def system_save(self):
		self.flags.system_update = True
		self.save(ignore_permissions=True)
