import hashlib
import secrets


def generate_token() -> str:
	"""256-bit URL-safe token. Only its SHA-256 hash is stored."""
	return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
	return hashlib.sha256((token or "").encode()).hexdigest()
