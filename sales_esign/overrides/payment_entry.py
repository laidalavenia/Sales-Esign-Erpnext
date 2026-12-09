from sales_esign.services import payment as payment_service


def on_cancel(doc, method=None):
	payment_service.on_payment_entry_cancel(doc)
