"""
Insight 360 - Authentication & User Security
Handles secure password hashing, user authentication, and credential verification.
Supports bcrypt with automatic PBKDF2-HMAC-SHA256 fallback for high resilience.
"""

import os
import hmac
import hashlib
import binascii
from datetime import datetime, timezone
from typing import Optional, Dict, Any

# Try bcrypt if installed
try:
    import bcrypt
    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False


def hash_password(password: str) -> str:
    """Hash a plaintext password securely using bcrypt or PBKDF2."""
    if not password:
        raise ValueError("Password cannot be empty.")
    
    if _HAS_BCRYPT:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")
    else:
        salt = os.urandom(16)
        kdf = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return f"pbkdf2:sha256:100000${binascii.hexlify(salt).decode()}${binascii.hexlify(kdf).decode()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hashed password."""
    if not plain_password or not hashed_password:
        return False

    if hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
        if _HAS_BCRYPT:
            try:
                return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
            except Exception:
                return False
        else:
            return False

    if hashed_password.startswith("pbkdf2:sha256:"):
        try:
            parts = hashed_password.split("$")
            iterations = int(parts[0].split(":")[2])
            salt = binascii.unhexlify(parts[1])
            expected_hash = binascii.unhexlify(parts[2])
            calc_hash = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
            return hmac.compare_digest(calc_hash, expected_hash)
        except Exception:
            return False

    return False


# Default seeded accounts for the platform
DEFAULT_USERS = [
    {
        "user_id": "usr_mgr_001",
        "username": "manager",
        "email": "manager@insight360.com",
        "full_name": "Sarah Jenkins (Lead Architect)",
        "role": "manager",
        "department": "Executive BI & Analytics",
        "is_active": True,
        # Default password: "Password@123"
        "password_hash": hash_password("Password@123"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_login": None,
    },
    {
        "user_id": "usr_emp_002",
        "username": "employee",
        "email": "employee@insight360.com",
        "full_name": "David Chen (Junior Analyst)",
        "role": "employee",
        "department": "E-Commerce Operations",
        "is_active": True,
        # Default password: "Password@123"
        "password_hash": hash_password("Password@123"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_login": None,
    },
]
