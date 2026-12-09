import json

import frappe


def log_event(
	sales_order,
	event,
	reference=None,
	from_status=None,
	to_status=None,
	actor_type=None,
	actor=None,
	message=None,
	data=None,
):
	if not actor_type:
		actor_type = "System" if frappe.session.user in ("Administrator", "Guest") else "User"
	if not actor and actor_type == "User":
		actor = frappe.session.user

	frappe.get_doc(
		{
			"doctype": "Order Activity Log",
			"sales_order": sales_order,
			"event": event,
			"reference_doctype": reference.doctype if reference else None,
			"reference_name": reference.name if reference else None,
			"from_status": from_status,
			"to_status": to_status,
			"actor_type": actor_type,
			"actor": actor,
			"ip_address": getattr(frappe.local, "request_ip", None),
			"message": message,
			"data": json.dumps(data, default=str, indent=1) if data else None,
		}
	).insert(ignore_permissions=True)

	content = event
	if reference:
		content += f" — {reference.doctype} {reference.name}"
	if message:
		content += f": {frappe.utils.escape_html(message)}"
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Sales Order",
			"reference_name": sales_order,
			"content": content,
		}
	).insert(ignore_permissions=True)
