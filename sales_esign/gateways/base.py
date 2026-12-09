class PaymentGateway:
	"""Gateway adapter. Add a real gateway by subclassing and registering it in
	`sales_esign.gateways.GATEWAYS`."""

	name = None

	def create_charge(self, payment_link, return_url: str) -> dict:
		"""Returns {"reference": ..., "redirect_url": ...}."""
		raise NotImplementedError

	def get_redirect_url(self, reference: str, return_url: str) -> str:
		raise NotImplementedError

	def sign_payload(self, raw_body: bytes) -> str:
		raise NotImplementedError

	def verify_webhook(self, raw_body: bytes, signature: str) -> bool:
		raise NotImplementedError
