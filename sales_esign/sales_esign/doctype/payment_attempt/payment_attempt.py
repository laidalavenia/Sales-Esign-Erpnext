# Copyright (c) 2026, Laida L and contributors
# For license information, please see license.txt

import json

from frappe.model.document import Document
from frappe.utils import now_datetime


class PaymentAttempt(Document):
	def record_webhook(self, payload, client_ip=None):
		self.webhook_received_at = now_datetime()
		self.webhook_payload = json.dumps(payload, indent=1, default=str)
		if client_ip:
			self.client_ip = client_ip

	def mark_success(self, paid_amount):
		self.status = "Success"
		self.paid_amount = paid_amount
		self.save(ignore_permissions=True)

	def mark_failed(self, reason):
		self.status = "Failed"
		self.failure_reason = reason
		self.save(ignore_permissions=True)
