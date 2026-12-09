import frappe
from frappe import _
from frappe.utils import flt

from sales_esign.services import agreement as agreement_service
from sales_esign.utils.hashing import compute_document_hash


def validate(doc, method=None):
	# "Submit for Approval" (Sales Order Approval workflow): fail early, before it reaches the Sales Manager
	if doc.docstatus == 0 and doc.get("workflow_state") == "Pending Approval":
		validate_esign_requirements(doc)


def before_submit(doc, method=None):
	validate_esign_requirements(doc)


def validate_esign_requirements(doc):
	if not agreement_service.get_customer_email(doc):
		frappe.throw(_("Customer tidak memiliki email. Tambahkan email agar link tanda tangan dapat dikirim."))
	if flt(doc.grand_total) <= 0:
		frappe.throw(_("Total pesanan harus lebih dari 0."))


def on_submit(doc, method=None):
	agreement_service.create_agreement(doc)


def order_changed(doc):
	if not doc.sales_agreement:
		return False
	terms, document_hash = frappe.db.get_value("Sales Agreement", doc.sales_agreement, ["terms", "document_hash"])
	return compute_document_hash(doc, terms) != document_hash


def before_update_after_submit(doc, method=None):
	if doc.payment_status == "Paid" and order_changed(doc):
		frappe.throw(_("Pesanan sudah dibayar dan tidak dapat diubah."))


def on_update_after_submit(doc, method=None):
	if doc.payment_status != "Paid" and order_changed(doc):
		agreement_service.supersede(doc)


def before_cancel(doc, method=None):
	if doc.payment_status == "Paid":
		frappe.throw(_("Pesanan sudah dibayar. Batalkan Payment Entry terlebih dahulu."))


def on_cancel(doc, method=None):
	agreement_service.cancel_for_order(doc, _("Sales Order dibatalkan"))
