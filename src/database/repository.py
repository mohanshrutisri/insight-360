"""
Insight 360 - Database Repository Layer
Provides transactional and parameterized operations for users, permissions, audit logs,
e-commerce datasets, and analytical outputs.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import text
from src.database.connection import db_manager
from src.database.schema import (
    User,
    UserPermission,
    AuditLog,
    Customer,
    Order,
    OrderItem,
    Product,
    Payment,
    Review,
    Seller,
    DataQualityReport,
    CleaningLog,
    CustomerSegmentRecord,
    SalesForecastRecord,
    DetectedAnomalyRecord,
    BusinessInsightRecord,
    init_db,
)


class Repository:
    """Central repository for all database queries and transactions."""

    def __init__(self):
        init_db()

    # --- User & Permission Management ---

    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch user by username or email."""
        session = db_manager.get_session()
        try:
            user = (
                session.query(User)
                .filter((User.username == username) | (User.email == username))
                .first()
            )
            if not user:
                return None
            return {
                "user_id": user.user_id,
                "username": user.username,
                "email": user.email,
                "password_hash": user.password_hash,
                "role": user.role,
                "full_name": user.full_name,
                "department": user.department,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_login": user.last_login.isoformat() if user.last_login else None,
            }
        finally:
            session.close()

    def get_user_permissions(self, user_id: str) -> Dict[str, Dict[str, bool]]:
        """Retrieve all module permissions for a user. Seeds defaults if unseeded."""
        session = db_manager.get_session()
        try:
            perms = session.query(UserPermission).filter(UserPermission.user_id == user_id).all()
            if not perms:
                user = session.query(User).filter(User.user_id == user_id).first()
                if user:
                    from src.security.rbac import MANAGER_DEFAULT_PERMISSIONS, EMPLOYEE_DEFAULT_PERMISSIONS
                    defaults = MANAGER_DEFAULT_PERMISSIONS if user.role == "manager" else EMPLOYEE_DEFAULT_PERMISSIONS
                    for mod_k, acts in defaults.items():
                        new_p = UserPermission(
                            user_id=user_id,
                            module_key=mod_k,
                            can_view=acts.get("VIEW", False),
                            can_create=acts.get("CREATE", False),
                            can_edit=acts.get("EDIT", False),
                            can_delete=acts.get("DELETE", False),
                            can_export=acts.get("EXPORT", False),
                            can_manage=acts.get("MANAGE", False),
                        )
                        session.add(new_p)
                    session.commit()
                    perms = session.query(UserPermission).filter(UserPermission.user_id == user_id).all()

            result = {}
            for p in perms:
                result[p.module_key] = {
                    "VIEW": p.can_view,
                    "CREATE": p.can_create,
                    "EDIT": p.can_edit,
                    "DELETE": p.can_delete,
                    "EXPORT": p.can_export,
                    "MANAGE": p.can_manage,
                }
            return result
        finally:
            session.close()

    def update_user_permission(
        self, user_id: str, module_key: str, action: str, enabled: bool
    ) -> bool:
        """Update a single module action permission for a user."""
        session = db_manager.get_session()
        try:
            perm = (
                session.query(UserPermission)
                .filter(UserPermission.user_id == user_id, UserPermission.module_key == module_key)
                .first()
            )
            if not perm:
                perm = UserPermission(user_id=user_id, module_key=module_key)
                session.add(perm)

            action_col = f"can_{action.lower()}"
            if hasattr(perm, action_col):
                setattr(perm, action_col, enabled)
            session.commit()
            return True
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()

    def set_user_active_status(self, user_id: str, is_active: bool) -> bool:
        """Activate or deactivate a user account."""
        session = db_manager.get_session()
        try:
            user = session.query(User).filter(User.user_id == user_id).first()
            if user:
                user.is_active = is_active
                session.commit()
                return True
            return False
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()

    def get_all_users(self) -> List[Dict[str, Any]]:
        """List all users."""
        session = db_manager.get_session()
        try:
            users = session.query(User).all()
            return [
                {
                    "user_id": u.user_id,
                    "username": u.username,
                    "email": u.email,
                    "role": u.role,
                    "full_name": u.full_name,
                    "department": u.department,
                    "is_active": u.is_active,
                    "created_at": u.created_at.strftime("%Y-%m-%d %H:%M") if u.created_at else "-",
                    "last_login": u.last_login.strftime("%Y-%m-%d %H:%M") if u.last_login else "Never",
                }
                for u in users
            ]
        finally:
            session.close()

    def create_user(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: str,
        full_name: str,
        department: str,
        permissions: Optional[Dict[str, Dict[str, bool]]] = None
    ) -> Optional[str]:
        """Create a new user with initial permissions."""
        session = db_manager.get_session()
        try:
            user_id = f"usr_{role[:3]}_{int(datetime.utcnow().timestamp())}"
            user = User(
                user_id=user_id,
                username=username,
                email=email,
                password_hash=password_hash,
                role=role,
                full_name=full_name,
                department=department,
                is_active=True,
            )
            session.add(user)
            session.flush()

            if permissions is None:
                from src.security.rbac import MANAGER_DEFAULT_PERMISSIONS, EMPLOYEE_DEFAULT_PERMISSIONS
                permissions = MANAGER_DEFAULT_PERMISSIONS if role == "manager" else EMPLOYEE_DEFAULT_PERMISSIONS

            for mod, acts in permissions.items():
                perm = UserPermission(
                    user_id=user_id,
                    module_key=mod,
                    can_view=acts.get("VIEW", False),
                    can_create=acts.get("CREATE", False),
                    can_edit=acts.get("EDIT", False),
                    can_delete=acts.get("DELETE", False),
                    can_export=acts.get("EXPORT", False),
                    can_manage=acts.get("MANAGE", False),
                )
                session.add(perm)

            session.commit()
            return user_id
        except Exception:
            session.rollback()
            return None
        finally:
            session.close()

    def update_last_login(self, user_id: str):
        """Update last login timestamp."""
        session = db_manager.get_session()
        try:
            user = session.query(User).filter(User.user_id == user_id).first()
            if user:
                user.last_login = datetime.utcnow()
                session.commit()
        except Exception:
            session.rollback()
        finally:
            session.close()

    # --- Data Persistence & Ingestion ---

    def insert_dataframe(self, table_name: str, df: pd.DataFrame, if_exists: str = "append") -> int:
        """Insert a pandas DataFrame into a database table using SQLAlchemy."""
        if df.empty:
            return 0
        df.to_sql(table_name, con=db_manager.engine, if_exists=if_exists, index=False)
        return len(df)

    def load_table(self, table_name: str, limit: Optional[int] = None) -> pd.DataFrame:
        """Load an entire table or top N rows into a DataFrame."""
        query = f"SELECT * FROM {table_name}"
        if limit:
            query += f" LIMIT {limit}"
        try:
            return pd.read_sql(query, con=db_manager.engine)
        except Exception:
            return pd.DataFrame()

    def get_table_row_count(self, table_name: str) -> int:
        """Get the row count of a table."""
        try:
            with db_manager.engine.connect() as conn:
                res = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                return res.scalar() or 0
        except Exception:
            return 0


repo = Repository()
