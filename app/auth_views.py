"""
Insight 360 - Authentication & Role-Aware Login View
Renders an enterprise login screen with dual Manager/Employee role demo shortcuts,
secure credential verification, and audit trail logging.
"""

import streamlit as st
from src.security.auth import verify_password
from src.security.audit import log_audit_event
from src.database.repository import repo


def render_login_page():
    """Render the Insight 360 sign-in interface."""
    col1, col2, col3 = st.columns([1, 2.2, 1])

    with col2:
        st.markdown(
            """
            <div style="text-align: center; margin-top: 40px; margin-bottom: 25px;">
                <div style="display: inline-flex; align-items: center; justify-content: center; width: 64px; height: 64px; border-radius: 18px; background: linear-gradient(135deg, #6366F1 0%, #3B82F6 100%); box-shadow: 0 10px 25px -5px rgba(99, 102, 241, 0.5); margin-bottom: 16px;">
                    <span style="font-size: 2rem;">⚡</span>
                </div>
                <h1 style="color: #FFFFFF; font-weight: 800; font-size: 2.2rem; letter-spacing: -0.03em; margin-bottom: 4px;">
                    INSIGHT 360
                </h1>
                <p style="color: #38BDF8; font-weight: 600; font-size: 0.95rem; margin-bottom: 8px;">
                    AI-Powered Business Intelligence & Customer Analytics Platform
                </p>
                <p style="color: #94A3B8; font-size: 0.85rem; max-width: 480px; margin: 0 auto;">
                    Data → Insight → Explanation → Action. Enterprise-grade customer intelligence, predictive sales forecasting, and explainable AI.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container():
            st.markdown('<div class="insight-card">', unsafe_allow_html=True)
            st.markdown("<h3 style='color: #F8FAFC; margin-bottom: 16px; font-size: 1.2rem;'>Sign In to Insight 360</h3>", unsafe_allow_html=True)

            username_input = st.text_input("Username or Email", placeholder="e.g. manager or employee", key="login_user")
            password_input = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pass")

            col_submit, _ = st.columns([1, 1])
            with col_submit:
                submit_btn = st.button("Sign In", type="primary", use_container_width=True)

            if submit_btn:
                if not username_input or not password_input:
                    st.error("Please provide both username and password.")
                else:
                    user_record = repo.get_user_by_username(username_input)
                    if user_record and user_record["is_active"]:
                        if verify_password(password_input, user_record["password_hash"]):
                            # Fetch user permissions
                            perms = repo.get_user_permissions(user_record["user_id"])
                            st.session_state["authenticated"] = True
                            st.session_state["user"] = user_record
                            st.session_state["permissions"] = perms
                            repo.update_last_login(user_record["user_id"])

                            log_audit_event(
                                user_id=user_record["user_id"],
                                user_role=user_record["role"],
                                action="LOGIN_SUCCESS",
                                module="SECURITY_CENTER",
                                status="SUCCESS",
                                details=f"User {user_record['username']} authenticated successfully."
                            )
                            st.rerun()
                        else:
                            st.error("Invalid credentials provided.")
                            log_audit_event(
                                user_id=user_record["user_id"],
                                user_role=user_record["role"],
                                action="LOGIN_FAILED",
                                module="SECURITY_CENTER",
                                status="FAILED",
                                details="Incorrect password attempt."
                            )
                    else:
                        st.error("Account not found or has been deactivated by manager.")

            st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 24px 0 16px 0;'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size: 0.82rem; color: #94A3B8; margin-bottom: 12px; font-weight: 600;'>⚡ QUICK DEMO CREDENTIALS (FOR VIVA / EVALUATION):</p>", unsafe_allow_html=True)

            demo_col1, demo_col2 = st.columns(2)
            with demo_col1:
                if st.button("👑 Quick Login: Manager", use_container_width=True):
                    user_record = repo.get_user_by_username("manager")
                    if user_record:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user_record
                        st.session_state["permissions"] = repo.get_user_permissions(user_record["user_id"])
                        log_audit_event(
                            user_id=user_record["user_id"],
                            user_role="manager",
                            action="DEMO_LOGIN",
                            module="SECURITY_CENTER",
                            status="SUCCESS",
                            details="Manager role demo quick login."
                        )
                        st.rerun()

            with demo_col2:
                if st.button("👤 Quick Login: Employee", use_container_width=True):
                    user_record = repo.get_user_by_username("employee")
                    if user_record:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user_record
                        st.session_state["permissions"] = repo.get_user_permissions(user_record["user_id"])
                        log_audit_event(
                            user_id=user_record["user_id"],
                            user_role="employee",
                            action="DEMO_LOGIN",
                            module="SECURITY_CENTER",
                            status="SUCCESS",
                            details="Employee role demo quick login."
                        )
                        st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)


def logout_user():
    """Clear session authentication state and log audit trail."""
    user = st.session_state.get("user")
    if user:
        log_audit_event(
            user_id=user["user_id"],
            user_role=user["role"],
            action="LOGOUT",
            module="SECURITY_CENTER",
            status="SUCCESS",
            details=f"User {user['username']} logged out."
        )
    st.session_state["authenticated"] = False
    st.session_state["user"] = None
    st.session_state["permissions"] = {}
    st.rerun()
