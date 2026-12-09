import frappe


def set_order_status(sales_order, **values):
	"""Write via db.set_value so Sales Order hooks don't fire again.

	Accepts a name or a Document; a Document is also updated in memory.
	"""
	if isinstance(sales_order, str):
		name = sales_order
	else:
		name = sales_order.name
		sales_order.update(values)
	frappe.db.set_value("Sales Order", name, values, update_modified=False)
