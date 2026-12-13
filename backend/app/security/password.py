from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

# Create the Argon2 password hasher
password_hasher = PasswordHasher()


# Hash a password before storing it in MongoDB
def hash_password(password: str) -> str:

    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty")

    return password_hasher.hash(password)


# Verify a password during login
def verify_password(password: str, password_hash: str) -> bool:

    if not isinstance(password, str) or not isinstance(password_hash, str):
        return False

    try:
        return password_hasher.verify(password_hash, password)

    except VerificationError:
        return False