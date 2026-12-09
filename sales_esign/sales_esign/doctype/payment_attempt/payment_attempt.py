# Copyright (c) 2026, Laida L and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class PaymentAttempt(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status != self.status and not self.flags.system_update:
			frappe.throw(_("Status is managed by the system and cannot be changed manually."))

	def record_webhook(self, payload, client_ip=None):
		self.webhook_received_at = now_datetime()
		self.webhook_payload = json.dumps(payload, indent=1, default=str)
		if client_ip:
			self.client_ip = client_ip

	def mark_success(self, paid_amount):
		self.status = "Success"
		self.paid_amount = paid_amount
		self.system_save()

	def mark_failed(self, reason):
		self.status = "Failed"
		self.failure_reason = reason
		self.system_save()

	def system_save(self):
		self.flags.system_update = True
		self.save(ignore_permissions=True)
