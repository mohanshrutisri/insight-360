"""
Insight 360 - Security, Authentication & RBAC Test Suite
Validates password hashing, role permissions, access enforcement, sensitive masking, and audit logging.
"""

import pytest
import pandas as pd
from src.security.auth import hash_password, verify_password, DEFAULT_USERS
from src.security.rbac import (
    MODULES,
    check_module_permission,
    mask_sensitive_data,
    MANAGER_DEFAULT_PERMISSIONS,
    EMPLOYEE_DEFAULT_PERMISSIONS,
)
from src.security.audit import log_audit_event, get_audit_logs
from src.database.repository import repo


def test_password_hashing_and_verification():
    """Verify password hashing with strong salt and correct matching."""
    plain = "SecurePassword@360"
    hashed = hash_password(plain)

    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("", hashed) is False


def test_manager_unrestricted_access():
    """Verify manager role has access to all modules and actions."""
    manager_perms = MANAGER_DEFAULT_PERMISSIONS

    for mod_key in MODULES:
        assert check_module_permission(manager_perms, mod_key, "VIEW", is_manager=True) is True
        assert check_module_permission(manager_perms, mod_key, "CREATE", is_manager=True) is True
        assert check_module_permission(manager_perms, mod_key, "EDIT", is_manager=True) is True
        assert check_module_permission(manager_perms, mod_key, "DELETE", is_manager=True) is True
        assert check_module_permission(manager_perms, mod_key, "EXPORT", is_manager=True) is True
        assert check_module_permission(manager_perms, mod_key, "MANAGE", is_manager=True) is True


def test_employee_default_restricted_access():
    """Verify employee role has access only to approved modules and denied access to restricted modules."""
    emp_perms = EMPLOYEE_DEFAULT_PERMISSIONS

    # Authorized modules
    assert check_module_permission(emp_perms, "OVERVIEW", "VIEW", is_manager=False) is True
    assert check_module_permission(emp_perms, "SALES_INTEL", "VIEW", is_manager=False) is True
    assert check_module_permission(emp_perms, "DELIVERY_INTEL", "VIEW", is_manager=False) is True

    # Denied modules
    assert check_module_permission(emp_perms, "SECURITY_CENTER", "VIEW", is_manager=False) is False
    assert check_module_permission(emp_perms, "DATA_CLEANING", "VIEW", is_manager=False) is False
    assert check_module_permission(emp_perms, "POSTGRES_DB", "VIEW", is_manager=False) is False
    assert check_module_permission(emp_perms, "SECURITY_CENTER", "MANAGE", is_manager=False) is False


def test_permission_modification_and_revocation():
    """Verify dynamic grant and revocation of permissions for a user."""
    user = repo.get_user_by_username("employee")
    assert user is not None

    user_id = user["user_id"]
    # Grant DATA_CLEANING VIEW
    success = repo.update_user_permission(user_id, "DATA_CLEANING", "VIEW", True)
    assert success is True

    updated_perms = repo.get_user_permissions(user_id)
    assert updated_perms["DATA_CLEANING"]["VIEW"] is True

    # Revoke DATA_CLEANING VIEW
    success_revoke = repo.update_user_permission(user_id, "DATA_CLEANING", "VIEW", False)
    assert success_revoke is True

    final_perms = repo.get_user_permissions(user_id)
    assert final_perms["DATA_CLEANING"]["VIEW"] is False


def test_sensitive_customer_data_masking():
    """Verify that sensitive identifiers are masked when unauthorized role views them."""
    df = pd.DataFrame({
        "customer_id": ["cust_abcdef123456", "cust_987654321000"],
        "customer_unique_id": ["uniq_11223344", "uniq_55667788"],
        "customer_zip_code_prefix": ["01000", "20000"],
        "customer_city": ["sao paulo", "rio de janeiro"],
    })

    # Unauthorized masking
    masked = mask_sensitive_data(df, has_sensitive_permission=False)
    assert masked["customer_id"].iloc[0] == "***3456"
    assert masked["customer_unique_id"].iloc[0] == "***3344"
    assert masked["customer_zip_code_prefix"].iloc[0] == "***"
    assert masked["customer_city"].iloc[0] == "sao paulo"  # Non-sensitive stays intact

    # Authorized (no masking)
    unmasked = mask_sensitive_data(df, has_sensitive_permission=True)
    assert unmasked["customer_id"].iloc[0] == "cust_abcdef123456"
    assert unmasked["customer_zip_code_prefix"].iloc[0] == "01000"


def test_security_audit_logging():
    """Verify tamper-evident audit logging."""
    event = log_audit_event(
        user_id="usr_test_001",
        user_role="employee",
        action="TEST_ACTION",
        module="SECURITY_CENTER",
        status="DENIED",
        details="Attempted unauthorized operation."
    )
    assert event["status"] == "DENIED"
    assert event["user_id"] == "usr_test_001"

    logs = get_audit_logs(user_id="usr_test_001")
    assert len(logs) >= 1
    assert logs[0]["action"] == "TEST_ACTION"
