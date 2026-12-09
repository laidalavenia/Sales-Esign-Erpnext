import frappe
from frappe.utils import cint

from sales_esign.services import agreement as agreement_service
from sales_esign.services import payment as payment_service

ALLOWED_ROLES = ("Sales User", "Sales Manager", "System Manager")


def get_sales_order(sales_order):
	frappe.only_for(ALLOWED_ROLES)
	doc = frappe.get_doc("Sales Order", sales_order)
	doc.check_permission("read")
	return doc


@frappe.whitelist(methods=["POST"])
def resend_signing_link(sales_order, send_email=1):
	return agreement_service.resend(get_sales_order(sales_order), send_email=cint(send_email))


@frappe.whitelist(methods=["POST"])
def resend_payment_link(sales_order, send_email=1):
	return payment_service.resend(get_sales_order(sales_order), send_email=cint(send_email))
