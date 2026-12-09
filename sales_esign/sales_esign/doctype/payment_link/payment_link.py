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
		if self.status not in TRANSITIONS.get(before.status, ()):
			frappe.throw(
				_("Status Payment Link tidak dapat diubah dari {0} ke {1}.").format(
					_(before.status), _(self.status)
				),
				InvalidStateError,
			)

	def is_link_expired(self):
		return now_datetime() > get_datetime(self.expires_at)

	def assert_payable(self):
		from sales_esign.sales_esign.doctype.sales_e_sign_settings.sales_e_sign_settings import get_settings

		if self.status != "Unpaid":
			frappe.throw(_("Link pembayaran tidak aktif ({0}).").format(_(self.status)), InvalidStateError)
		if self.is_link_expired():
			frappe.throw(_("Link pembayaran sudah kedaluwarsa. Silakan hubungi sales Anda."), LinkExpiredError)
		if cint(self.failed_attempt_count) >= cint(get_settings().max_payment_attempts):
			frappe.throw(_("Batas percobaan pembayaran tercapai."), InvalidStateError)

	def register_attempt(self):
		self.attempt_count = cint(self.attempt_count) + 1
		self.save(ignore_permissions=True)

	def register_failure(self):
		self.failed_attempt_count = cint(self.failed_attempt_count) + 1
		self.save(ignore_permissions=True)

	def mark_paid(self, payment_entry, paid_at):
		self.status = "Paid"
		self.payment_entry = payment_entry
		self.paid_at = paid_at
		self.save(ignore_permissions=True)

	def mark_expired(self):
		self.status = "Expired"
		self.save(ignore_permissions=True)

	def mark_cancelled(self, reason):
		self.status = "Cancelled"
		self.cancel_reason = reason
		self.save(ignore_permissions=True)

	def reissue(self, token_hash, expires_at):
		"""New token for a resend; the previous link stops working."""
		self.token_hash = token_hash
		self.expires_at = expires_at
		self.save(ignore_permissions=True)
