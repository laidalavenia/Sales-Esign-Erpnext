from sales_esign.gateways.base import PaymentGateway
from sales_esign.gateways.simulated import SimulatedGateway

GATEWAYS = {"Simulated": SimulatedGateway}


def get_gateway(name: str) -> PaymentGateway:
	return GATEWAYS[name]()
