import os
import secrets
from pathlib import Path
from dotenv import load_dotenv
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

KEYS_DIR = Path(__file__).resolve().parents[2] / "keys"
PRIVATE_KEY_PATH = KEYS_DIR / "rsa_private.pem"
PUBLIC_KEY_PATH = KEYS_DIR / "rsa_public.pem"


def _load_or_generate_hex_key(env_var: str) -> bytes:
    raw = os.getenv(env_var, "").strip()
    if raw:
        key = bytes.fromhex(raw)
        if len(key) != 32:
            raise ValueError(f"{env_var} must be a 64-character hex string (32 bytes)")
        return key
    return secrets.token_bytes(32)


def get_aes_key() -> bytes:
    return _load_or_generate_hex_key("AES_ENCRYPTION_KEY")


def get_totp_encryption_key() -> bytes:
    return _load_or_generate_hex_key("TOTP_ENCRYPTION_KEY")


def get_audit_hmac_key() -> bytes:
    return _load_or_generate_hex_key("AUDIT_HMAC_KEY")


def ensure_rsa_keypair() -> tuple[Path, Path]:
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    if not PRIVATE_KEY_PATH.exists() or not PUBLIC_KEY_PATH.exists():
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        PRIVATE_KEY_PATH.write_bytes(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
        PUBLIC_KEY_PATH.write_bytes(
            private_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )
    return PRIVATE_KEY_PATH, PUBLIC_KEY_PATH


def load_private_key():
    ensure_rsa_keypair()
    return serialization.load_pem_private_key(
        PRIVATE_KEY_PATH.read_bytes(),
        password=None,
    )


def load_public_key():
    ensure_rsa_keypair()
    return serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())
