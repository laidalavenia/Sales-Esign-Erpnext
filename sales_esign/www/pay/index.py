import frappe

from sales_esign.services import payment as payment_service

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.show_sidebar = False
	context.token = frappe.form_dict.get("token") or ""

	result = payment_service.load_for_page(context.token)
	context.update(result)
	if result.link:
		context.sales_order = frappe.db.get_value(
			"Sales Order", result.link.sales_order, ["name", "customer_name", "transaction_date"], as_dict=True
		)

	# GET requests are not auto-committed; persist the Expired status
	frappe.db.commit()
	return context
