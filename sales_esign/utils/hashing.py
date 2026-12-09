import hashlib
import json

from frappe.utils import flt


def compute_document_hash(sales_order, terms) -> str:
	"""SHA-256 of the order content the customer agrees to, as canonical JSON."""
	payload = {
		"sales_order": sales_order.name,
		"customer": sales_order.customer,
		"currency": sales_order.currency,
		"items": [
			{
				"item_code": row.item_code,
				"qty": flt(row.qty, 6),
				"rate": flt(row.rate, 6),
				"amount": flt(row.amount, 6),
			}
			for row in sales_order.items
		],
		"total_taxes_and_charges": flt(sales_order.total_taxes_and_charges, 6),
		"discount_amount": flt(sales_order.discount_amount, 6),
		"grand_total": flt(sales_order.grand_total, 6),
		"terms": terms or "",
	}
	raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
	return hashlib.sha256(raw.encode()).hexdigest()
