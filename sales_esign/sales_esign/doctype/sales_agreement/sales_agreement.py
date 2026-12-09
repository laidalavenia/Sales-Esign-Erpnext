# Copyright (c) 2026, Laida L and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime

from sales_esign.exceptions import InvalidStateError, LinkExpiredError

# Allowed next statuses
TRANSITIONS = {
	"Pending": ("Viewed", "Signed", "Rejected", "Expired", "Cancelled"),
	"Viewed": ("Pending", "Signed", "Rejected", "Expired", "Cancelled"),
	"Expired": ("Pending", "Cancelled"),
	"Signed": ("Cancelled",),
	"Rejected": (),
	"Cancelled": (),
}


class SalesAgreement(Document):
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
				_("Sales Agreement status cannot change from {0} to {1}.").format(
					_(before.status), _(self.status)
				),
				InvalidStateError,
			)

	def is_link_expired(self):
		return now_datetime() > get_datetime(self.expires_at)

	def assert_signable(self):
		if self.status not in ("Pending", "Viewed"):
			frappe.throw(_("This agreement is already {0}.").format(_(self.status)), InvalidStateError)
		if self.is_link_expired():
			frappe.throw(_("This link has expired. Please contact your sales representative."), LinkExpiredError)

		docstatus, status = frappe.db.get_value("Sales Order", self.sales_order, ["docstatus", "status"])
		if docstatus != 1 or status in ("Closed", "Cancelled"):
			frappe.throw(_("This order is no longer active."), InvalidStateError)

	def mark_viewed(self):
		self.status = "Viewed"
		self.viewed_at = now_datetime()
		self.system_save()

	def mark_signed(self, signer_name, signature, ip=None, user_agent=None):
		self.status = "Signed"
		self.signer_name = signer_name
		self.signature = signature
		self.signed_at = now_datetime()
		self.signer_ip = ip
		self.signer_user_agent = user_agent
		self.system_save()

	def mark_rejected(self, reason):
		self.status = "Rejected"
		self.rejection_reason = reason
		self.rejected_at = now_datetime()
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
		self.status = "Pending"
		self.token_hash = token_hash
		self.expires_at = expires_at
		self.sent_at = now_datetime()
		self.system_save()

	def system_save(self):
		self.flags.system_update = True
		self.save(ignore_permissions=True)
