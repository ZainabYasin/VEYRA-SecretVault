from cryptography.exceptions import InvalidTag
from app.security.key_management import (
    get_aes_key,
    get_audit_hmac_key,
    load_private_key,
    load_public_key,
)
from app.security.encryption import encrypt_field, decrypt_field, generate_key
from app.security.hmac_utils import hmac_sign_hex, hmac_verify_hex
from app.security.signatures import sign_decision, verify_decision


def run_demo():
    aes_key = get_aes_key()
    aad = "650a0100000000000000001e:national_id"
    encrypted_cnic = encrypt_field("35202-1234567-1", aes_key, aad)
    decrypted_cnic = decrypt_field(encrypted_cnic, aes_key, aad)
    assert decrypted_cnic == "35202-1234567-1"
    print("[PASS] AES-256-GCM round-trip:", encrypted_cnic[:32] + "...", "->", decrypted_cnic)

    try:
        decrypt_field(encrypted_cnic, generate_key(), aad)
        assert False, "Wrong key should fail"
    except InvalidTag:
        print("[PASS] AES-256-GCM rejected wrong key with InvalidTag")

    tampered_bytes = bytearray(encrypted_cnic.encode("ascii"))
    tampered_bytes[-3] ^= 0x01
    try:
        decrypt_field(tampered_bytes.decode("ascii"), aes_key, aad)
        assert False, "Tampered ciphertext should fail"
    except Exception:
        print("[PASS] AES-256-GCM rejected modified ciphertext")

    priv_key = load_private_key()
    pub_key = load_public_key()
    decision = {
        "loan_id": "650a02000000000000000001",
        "decision": "approved",
        "officer_id": "650a01000000000000000007",
        "decision_timestamp": "2026-12-16T08:00:00Z",
        "decision_comment": "Verified income and repayment capacity",
    }
    sig = sign_decision(decision, priv_key)
    assert verify_decision(decision, sig, pub_key) is True
    print("[PASS] RSA-PSS signature verified for untampered loan decision")

    tampered_decision = {**decision, "decision": "rejected"}
    assert verify_decision(tampered_decision, sig, pub_key) is False
    print("[PASS] RSA-PSS rejected tampered loan decision")

    hmac_key = get_audit_hmac_key()
    entry_payload = '{"actor_id":"650a01000000000000000007","action":"LOAN_APPROVED","previous_hash":"' + "0" * 64 + '"}'
    entry_hmac = hmac_sign_hex(entry_payload, hmac_key)
    assert hmac_verify_hex(entry_payload, entry_hmac, hmac_key) is True
    assert hmac_verify_hex(entry_payload.replace("LOAN_APPROVED", "LOAN_DELETED"), entry_hmac, hmac_key) is False
    print("[PASS] HMAC-SHA256 verified valid audit log and rejected modified entry")


if __name__ == "__main__":
    run_demo()
