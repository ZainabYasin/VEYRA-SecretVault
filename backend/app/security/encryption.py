import base64
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def generate_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def encrypt_bytes(plaintext: bytes, key: bytes, aad: bytes = b"") -> bytes:
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad or None)
    return nonce + ciphertext


def decrypt_bytes(ciphertext_blob: bytes, key: bytes, aad: bytes = b"") -> bytes:
    if len(ciphertext_blob) < 28:
        raise ValueError("Ciphertext blob is too short")
    nonce = ciphertext_blob[:12]
    ciphertext = ciphertext_blob[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, aad or None)


def encrypt_field(value: str, key: bytes, context: str) -> str:
    encrypted = encrypt_bytes(
        value.encode("utf-8"),
        key,
        context.encode("utf-8"),
    )
    return base64.b64encode(encrypted).decode("ascii")


def decrypt_field(token_b64: str, key: bytes, context: str) -> str:
    raw = base64.b64decode(token_b64.encode("ascii"))
    decrypted = decrypt_bytes(raw, key, context.encode("utf-8"))
    return decrypted.decode("utf-8")
