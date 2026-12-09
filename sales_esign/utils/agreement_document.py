import frappe
from frappe.utils.pdf import get_pdf

TEMPLATE = "sales_esign/sales_esign/print_format/print_format_sales_agreement/print_format_sales_agreement.html"


def render_agreement_html(agreement) -> str:
	"""Rendered directly: frappe.get_print requires Print permission and customers are Guest."""
	return frappe.render_template(TEMPLATE, {"doc": agreement})


def build_agreement_pdf(agreement) -> bytes:
	body = render_agreement_html(agreement)
	html = f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>{body}</body></html>"
	return get_pdf(html)


def attach_signed_pdf(agreement) -> bytes:
	"""The template reads items live from the Sales Order; the PDF keeps what was actually signed."""
	pdf = build_agreement_pdf(agreement)
	file_name = f"{agreement.name}-signed.pdf"

	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"content": pdf,
			"is_private": 1,
			"attached_to_doctype": "Sales Agreement",
			"attached_to_name": agreement.name,
			"attached_to_field": "signed_pdf",
		}
	).insert(ignore_permissions=True)

	# Same file, also listed under the Sales Order attachments
	frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"file_url": file.file_url,
			"is_private": 1,
			"attached_to_doctype": "Sales Order",
			"attached_to_name": agreement.sales_order,
		}
	).insert(ignore_permissions=True)

	agreement.db_set("signed_pdf", file.file_url)
	return pdf
