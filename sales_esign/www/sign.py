import frappe

from sales_esign.services import agreement as agreement_service
from sales_esign.utils.agreement_document import render_agreement_html

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.show_sidebar = False
	context.token = frappe.form_dict.get("token") or ""

	result = agreement_service.load_for_page(context.token)
	context.error = result.error
	context.notice = result.notice
	context.agreement = result.agreement

	if result.agreement:
		context.agreement_html = render_agreement_html(result.agreement)
		context.can_sign = result.agreement.status in ("Pending", "Viewed")

	# GET requests are not auto-committed; persist the Viewed status
	frappe.db.commit()
	return context
