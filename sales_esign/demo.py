"""Demo / test data for the e-sign flow (see docs/TEST-SCENARIOS.md).

bench --site <site> execute sales_esign.demo.create_demo_data

Safe to re-run: existing records are left untouched.
"""

import frappe

PASSWORD = "Demo@12345"

USERS = [
	{"email": "rina.sales@example.com", "first_name": "Rina", "last_name": "", "roles": ["Sales User"]},
	{
		"email": "dedi.manager@example.com",
		"first_name": "Dedi",
		"last_name": "Manager",
		"roles": ["Sales Manager", "Sales User"],
	},
	{
		"email": "sari.finance@example.com",
		"first_name": "Sari",
		"last_name": "Finance",
		"roles": ["Accounts User", "Accounts Manager"],
	},
]

CUSTOMERS = [
	{
		"customer_name": "PT Graha Sehat Sentosa",
		"contact": {
			"first_name": "Andi",
			"last_name": "Wijaya",
			"email": "andi.wijaya@example.com",
			"mobile": "081287654321",
		},
	},
	{"customer_name": "CV Maju Bersama", "contact": None},
]

ITEMS = [
	{"item_code": "WP-STD-01", "item_name": "Water Purifier Standard", "standard_rate": 5000000},
	{"item_code": "AP-ROOM-01", "item_name": "Air Purifier Room", "standard_rate": 3500000},
]


def create_demo_data():
	for user in USERS:
		create_user(user)
	for customer in CUSTOMERS:
		create_customer(customer)
	for item in ITEMS:
		create_item(item)
	frappe.db.commit()
	print("Demo data ready.")


def create_user(data):
	if frappe.db.exists("User", data["email"]):
		return
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": data["email"],
			"first_name": data["first_name"],
			"last_name": data["last_name"],
			"send_welcome_email": 0,
			"user_type": "System User",
			"new_password": PASSWORD,
		}
	).insert(ignore_permissions=True)
	user.add_roles(*data["roles"])


def create_customer(data):
	if frappe.db.exists("Customer", data["customer_name"]):
		return
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": data["customer_name"],
			"customer_type": "Company",
			"customer_group": "Commercial",
			"territory": "Indonesia",
		}
	).insert(ignore_permissions=True)

	contact_data = data["contact"]
	if not contact_data:
		return

	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": contact_data["first_name"],
			"last_name": contact_data["last_name"],
			"is_primary_contact": 1,
			"email_ids": [{"email_id": contact_data["email"], "is_primary": 1}],
			"phone_nos": [{"phone": contact_data["mobile"], "is_primary_mobile_no": 1}],
			"links": [{"link_doctype": "Customer", "link_name": customer.name}],
		}
	).insert(ignore_permissions=True)

	customer.customer_primary_contact = contact.name
	customer.save(ignore_permissions=True)


def create_item(data):
	if frappe.db.exists("Item", data["item_code"]):
		return
	# standard_rate creates the "Standard Selling" Item Price on insert
	frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": data["item_code"],
			"item_name": data["item_name"],
			"item_group": "Products",
			"stock_uom": "Nos",
			"is_stock_item": 0,
			"include_item_in_manufacturing": 0,
			"standard_rate": data["standard_rate"],
		}
	).insert(ignore_permissions=True)
