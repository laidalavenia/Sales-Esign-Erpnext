import frappe

MODE_OF_PAYMENT = "Online Payment"

# Masters used by the "Sales Order Approval" workflow fixture. Created here because
# after_install runs before fixtures are imported (fixtures load alphabetically).
WORKFLOW_STATES = {
	"Draft": "",
	"Pending Approval": "Warning",
	"Approved": "Success",
	"Rejected": "Danger",
	"Cancelled": "Inverse",
}
WORKFLOW_ACTIONS = ("Submit for Approval", "Approve", "Reject", "Revise", "Cancel")

DEFAULT_TERMS = """<ol>
<li>Pelanggan menyetujui pembelian barang sesuai rincian pesanan di atas.</li>
<li>Harga sudah termasuk pajak sesuai rincian.</li>
<li>Pembayaran dilakukan melalui link pembayaran yang dikirim setelah perjanjian ditandatangani.</li>
<li>Pesanan diproses setelah pembayaran diterima.</li>
<li>Perubahan pesanan setelah ditandatangani memerlukan penandatanganan ulang.</li>
</ol>"""


def after_install():
	create_workflow_masters()
	create_mode_of_payment()
	setup_settings()


def create_workflow_masters():
	for state, style in WORKFLOW_STATES.items():
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": style}).insert(
				ignore_permissions=True
			)
	for action in WORKFLOW_ACTIONS:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)


def create_mode_of_payment():
	if not frappe.db.exists("Mode of Payment", MODE_OF_PAYMENT):
		frappe.get_doc({"doctype": "Mode of Payment", "mode_of_payment": MODE_OF_PAYMENT, "type": "Bank"}).insert(
			ignore_permissions=True
		)

	mop = frappe.get_doc("Mode of Payment", MODE_OF_PAYMENT)
	existing = {row.company for row in mop.accounts}
	for company in frappe.get_all("Company", pluck="name"):
		if company in existing:
			continue
		account = get_default_bank_account(company)
		if account:
			mop.append("accounts", {"company": company, "default_account": account})
	mop.save(ignore_permissions=True)


def get_default_bank_account(company):
	# Only trust the company default when it is a real (Asset) bank ledger; otherwise leave it for manual setup
	account = frappe.get_cached_value("Company", company, "default_bank_account")
	if account and frappe.db.get_value("Account", account, "root_type") == "Asset":
		return account


def setup_settings():
	settings = frappe.get_single("Sales E-Sign Settings")
	if not settings.default_terms:
		settings.default_terms = DEFAULT_TERMS
	if not settings.mode_of_payment:
		settings.mode_of_payment = MODE_OF_PAYMENT
	if not settings.payment_gateway:
		settings.payment_gateway = "Simulated"
	if not settings.get_password("webhook_secret", raise_exception=False):
		settings.webhook_secret = frappe.generate_hash(length=40)
	settings.save(ignore_permissions=True)
