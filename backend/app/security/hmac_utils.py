import hashlib
import hmac


def hmac_sign(data: bytes, key: bytes) -> bytes:
    return hmac.new(key, data, hashlib.sha256).digest()


def hmac_verify(data: bytes, signature: bytes, key: bytes) -> bool:
    expected = hmac_sign(data, key)
    return hmac.compare_digest(expected, signature)


def hmac_sign_hex(message: str, key: bytes) -> str:
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).hexdigest()


def hmac_verify_hex(message: str, signature_hex: str, key: bytes) -> bool:
    expected = hmac_sign_hex(message, key)
    return hmac.compare_digest(expected, signature_hex)
