"""
Insight 360 - Relational Database Schema
Defines SQLAlchemy ORM models for authentication, audit, Olist e-commerce entities,
data quality, machine learning segments, forecasts, and business insights.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    Index,
)
from src.database.connection import Base, db_manager


class User(Base):
    """User accounts and identity."""
    __tablename__ = "users"

    user_id = Column(String(50), primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="employee")  # 'manager' or 'employee'
    full_name = Column(String(100), nullable=False)
    department = Column(String(100), default="Analytics")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)


class UserPermission(Base):
    """Granular module-level user permissions."""
    __tablename__ = "user_permissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), ForeignKey("users.user_id"), nullable=False, index=True)
    module_key = Column(String(50), nullable=False, index=True)
    can_view = Column(Boolean, default=False)
    can_create = Column(Boolean, default=False)
    can_edit = Column(Boolean, default=False)
    can_delete = Column(Boolean, default=False)
    can_export = Column(Boolean, default=False)
    can_manage = Column(Boolean, default=False)


class AuditLog(Base):
    """Audit log of security events and operations."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    user_role = Column(String(20), nullable=False)
    action = Column(String(50), nullable=False)
    module = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    details = Column(Text, nullable=True)
    record_id = Column(String(100), nullable=True)
    ip_address = Column(String(45), default="127.0.0.1")


class Customer(Base):
    """Cleaned customer table."""
    __tablename__ = "customers"

    customer_id = Column(String(50), primary_key=True)
    customer_unique_id = Column(String(50), index=True, nullable=False)
    customer_zip_code_prefix = Column(String(10), nullable=True)
    customer_city = Column(String(100), nullable=True)
    customer_state = Column(String(10), nullable=True, index=True)


class Order(Base):
    """Cleaned orders table."""
    __tablename__ = "orders"

    order_id = Column(String(50), primary_key=True)
    customer_id = Column(String(50), ForeignKey("customers.customer_id"), nullable=False, index=True)
    order_status = Column(String(30), nullable=False, index=True)
    order_purchase_timestamp = Column(DateTime, nullable=False, index=True)
    order_approved_at = Column(DateTime, nullable=True)
    order_delivered_carrier_date = Column(DateTime, nullable=True)
    order_delivered_customer_date = Column(DateTime, nullable=True)
    order_estimated_delivery_date = Column(DateTime, nullable=True)


class OrderItem(Base):
    """Order items detailing purchased goods and freight."""
    __tablename__ = "order_items"

    order_id = Column(String(50), ForeignKey("orders.order_id"), primary_key=True)
    order_item_id = Column(Integer, primary_key=True)
    product_id = Column(String(50), ForeignKey("products.product_id"), nullable=False, index=True)
    seller_id = Column(String(50), nullable=False, index=True)
    shipping_limit_date = Column(DateTime, nullable=True)
    price = Column(Float, nullable=False)
    freight_value = Column(Float, nullable=False)


class Product(Base):
    """Cleaned products catalog."""
    __tablename__ = "products"

    product_id = Column(String(50), primary_key=True)
    product_category_name = Column(String(100), nullable=True, index=True)
    product_name_lenght = Column(Float, nullable=True)
    product_description_lenght = Column(Float, nullable=True)
    product_photos_qty = Column(Float, nullable=True)
    product_weight_g = Column(Float, nullable=True)
    product_length_cm = Column(Float, nullable=True)
    product_height_cm = Column(Float, nullable=True)
    product_width_cm = Column(Float, nullable=True)


class Payment(Base):
    """Order payment transactions."""
    __tablename__ = "payments"

    order_id = Column(String(50), ForeignKey("orders.order_id"), primary_key=True)
    payment_sequential = Column(Integer, primary_key=True)
    payment_type = Column(String(30), nullable=False, index=True)
    payment_installments = Column(Integer, default=1)
    payment_value = Column(Float, nullable=False)


class Review(Base):
    """Customer ratings and reviews."""
    __tablename__ = "reviews"

    review_id = Column(String(50), primary_key=True)
    order_id = Column(String(50), ForeignKey("orders.order_id"), nullable=False, index=True)
    review_score = Column(Integer, nullable=False, index=True)
    review_comment_title = Column(Text, nullable=True)
    review_comment_message = Column(Text, nullable=True)
    review_creation_date = Column(DateTime, nullable=True)
    review_answer_timestamp = Column(DateTime, nullable=True)


class Seller(Base):
    """Sellers information."""
    __tablename__ = "sellers"

    seller_id = Column(String(50), primary_key=True)
    seller_zip_code_prefix = Column(String(10), nullable=True)
    seller_city = Column(String(100), nullable=True)
    seller_state = Column(String(10), nullable=True)


class Geolocation(Base):
    """Geographic coordinates for postal codes."""
    __tablename__ = "geolocation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    geolocation_zip_code_prefix = Column(String(10), index=True)
    geolocation_lat = Column(Float)
    geolocation_lng = Column(Float)
    geolocation_city = Column(String(100))
    geolocation_state = Column(String(10))


class CategoryTranslation(Base):
    """Portuguese to English product category mapping."""
    __tablename__ = "category_translations"

    product_category_name = Column(String(100), primary_key=True)
    product_category_name_english = Column(String(100), nullable=False)


class DataQualityReport(Base):
    """Persisted data quality assessment reports."""
    __tablename__ = "data_quality_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(100), nullable=False)
    completeness_score = Column(Float, nullable=False)
    validity_score = Column(Float, nullable=False)
    consistency_score = Column(Float, nullable=False)
    timeliness_score = Column(Float, nullable=False)
    overall_score = Column(Float, nullable=False)
    details_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CleaningLog(Base):
    """Audit log of data cleaning and transformation steps."""
    __tablename__ = "cleaning_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_name = Column(String(100), nullable=False)
    action_taken = Column(String(100), nullable=False)
    records_affected = Column(Integer, default=0)
    status = Column(String(50), default="COMPLETED")
    created_at = Column(DateTime, default=datetime.utcnow)


class CustomerSegmentRecord(Base):
    """Persisted RFM and K-Means segmentation results."""
    __tablename__ = "customer_segments"

    customer_unique_id = Column(String(50), primary_key=True)
    recency = Column(Float, nullable=False)
    frequency = Column(Integer, nullable=False)
    monetary = Column(Float, nullable=False)
    cluster_id = Column(Integer, nullable=False)
    segment_name = Column(String(50), nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow)


class SalesForecastRecord(Base):
    """Persisted time-series forecasts."""
    __tablename__ = "sales_forecasts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    forecast_date = Column(DateTime, nullable=False, index=True)
    predicted_revenue = Column(Float, nullable=False)
    lower_bound = Column(Float, nullable=True)
    upper_bound = Column(Float, nullable=True)
    model_name = Column(String(50), default="ExponentialSmoothing")
    created_at = Column(DateTime, default=datetime.utcnow)


class DetectedAnomalyRecord(Base):
    """Identified business and operational anomalies."""
    __tablename__ = "detected_anomalies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_date = Column(DateTime, nullable=False, index=True)
    metric_name = Column(String(50), nullable=False)
    actual_value = Column(Float, nullable=False)
    expected_value = Column(Float, nullable=False)
    anomaly_type = Column(String(50), nullable=False)  # 'SPIKE', 'DROP', 'OUTLIER'
    severity = Column(String(20), default="MEDIUM")
    explanation = Column(Text, nullable=True)


class BusinessInsightRecord(Base):
    """Evidence-linked BI recommendation items."""
    __tablename__ = "business_insights"

    id = Column(String(50), primary_key=True)
    title = Column(String(200), nullable=False)
    what_happened = Column(Text, nullable=False)
    why_happened = Column(Text, nullable=False)
    evidence = Column(Text, nullable=False)
    impact = Column(Text, nullable=False)
    action = Column(Text, nullable=False)
    category = Column(String(50), default="SALES")
    module_link = Column(String(50), default="OVERVIEW")
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """Create all tables and seed default users if they don't exist."""
    Base.metadata.create_all(bind=db_manager.engine)
    _seed_users()


def _seed_users():
    """Seed initial Manager and Employee accounts if users table is empty."""
    from src.security.auth import DEFAULT_USERS
    from src.security.rbac import MANAGER_DEFAULT_PERMISSIONS, EMPLOYEE_DEFAULT_PERMISSIONS
    session = db_manager.get_session()
    try:
        if session.query(User).count() == 0:
            for u_data in DEFAULT_USERS:
                new_user = User(
                    user_id=u_data["user_id"],
                    username=u_data["username"],
                    email=u_data["email"],
                    password_hash=u_data["password_hash"],
                    role=u_data["role"],
                    full_name=u_data["full_name"],
                    department=u_data["department"],
                    is_active=u_data["is_active"],
                )
                session.add(new_user)
                session.flush()

                # Seed user permissions
                perms_source = (
                    MANAGER_DEFAULT_PERMISSIONS
                    if u_data["role"] == "manager"
                    else EMPLOYEE_DEFAULT_PERMISSIONS
                )
                for mod_key, actions in perms_source.items():
                    perm = UserPermission(
                        user_id=u_data["user_id"],
                        module_key=mod_key,
                        can_view=actions.get("VIEW", False),
                        can_create=actions.get("CREATE", False),
                        can_edit=actions.get("EDIT", False),
                        can_delete=actions.get("DELETE", False),
                        can_export=actions.get("EXPORT", False),
                        can_manage=actions.get("MANAGE", False),
                    )
                    session.add(perm)

            session.commit()
    except Exception as e:
        session.rollback()
    finally:
        session.close()
