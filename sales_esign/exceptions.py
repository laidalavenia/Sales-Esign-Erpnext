import frappe


class InvalidTokenError(frappe.ValidationError):
	http_status_code = 404


class LinkExpiredError(frappe.ValidationError):
	http_status_code = 410


class InvalidStateError(frappe.ValidationError):
	http_status_code = 409


class InvalidSignatureError(frappe.ValidationError):
	http_status_code = 401
