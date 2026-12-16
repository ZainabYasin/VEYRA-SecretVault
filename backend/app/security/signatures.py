import base64
import json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

_PSS_PADDING = padding.PSS(
    mgf=padding.MGF1(hashes.SHA256()),
    salt_length=padding.PSS.MAX_LENGTH,
)


def canonical_decision_bytes(decision_record: dict) -> bytes:
    return json.dumps(decision_record, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_decision(decision_record: dict, private_key) -> str:
    payload = canonical_decision_bytes(decision_record)
    signature = private_key.sign(payload, _PSS_PADDING, hashes.SHA256())
    return base64.b64encode(signature).decode("ascii")


def verify_decision(decision_record: dict, signature_b64: str, public_key) -> bool:
    try:
        payload = canonical_decision_bytes(decision_record)
        signature = base64.b64decode(signature_b64.encode("ascii"))
        public_key.verify(signature, payload, _PSS_PADDING, hashes.SHA256())
        return True
    except (InvalidSignature, ValueError):
        return False
