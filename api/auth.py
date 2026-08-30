"""Local authentication utilities for password hashing and verification."""

import hashlib
import os


def hash_password(password: str) -> str:
    """Hashes a password using PBKDF2 HMAC SHA-256 with a random salt."""
    salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}${pwd_hash.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against a stored PBKDF2 salt$hash string."""
    try:
        salt_hex, pwd_hash_hex = hashed_password.split("$")
        salt = bytes.fromhex(salt_hex)
        expected_hash = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100000)
        return expected_hash.hex() == pwd_hash_hex
    except Exception:
        return False
