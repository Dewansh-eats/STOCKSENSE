"""
StockSense Authentication & Session Management Service (UC01, UC09)
Adheres to CS3CO40 Software Engineering Specifications.
Handles registration, password hashing, credential validation,
and session state control for Streamlit.
"""

import re
from typing import Tuple, Optional, Dict, Any
import streamlit as st
from database.db_manager import (
    hash_password,
    create_user,
    get_user_by_email,
    get_user_by_id
)

EMAIL_REGEX = r"^[\w\.-]+@[\w\.-]+\.\w+$"


def validate_registration_inputs(name: str, email: str, password: str) -> Tuple[bool, str]:
    """Validate user registration inputs."""
    name = (name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if len(name) < 2:
        return False, "Name must be at least 2 characters long."
    if not re.match(EMAIL_REGEX, email):
        return False, "Please enter a valid email address (e.g. user@domain.com)."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    return True, "Valid"


def register_user(name: str, email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Register a new user account with hashed password storage.
    Returns: (success, message, user_data)
    """
    valid, msg = validate_registration_inputs(name, email, password)
    if not valid:
        return False, msg, None

    clean_email = email.strip().lower()
    existing = get_user_by_email(clean_email)
    if existing:
        return False, f"An account with email '{clean_email}' already exists.", None

    pass_hash = hash_password(password)
    user_id = create_user(name.strip(), clean_email, pass_hash)
    if not user_id:
        return False, "Registration failed due to a database constraint error.", None

    user = get_user_by_id(user_id)
    return True, "Account registered successfully!", user


def authenticate_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Verify email and password hash for user login.
    Returns: (success, message, user_data)
    """
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return False, "Please provide both email and password.", None

    user = get_user_by_email(clean_email)
    if not user:
        return False, "Invalid email or password.", None

    if user["password_hash"] != hash_password(password):
        return False, "Invalid email or password.", None

    return True, "Authentication successful.", {
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "created_at": user.get("created_at")
    }


def init_session() -> None:
    """Initialize session state keys for user authentication."""
    if "is_authenticated" not in st.session_state:
        st.session_state["is_authenticated"] = False
    if "user" not in st.session_state:
        st.session_state["user"] = None
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Dashboard"


def login_user(user_data: Dict[str, Any]) -> None:
    """Set logged-in user in Streamlit session state."""
    st.session_state["is_authenticated"] = True
    st.session_state["user"] = user_data


def logout_user() -> None:
    """Clear session state and log out current user."""
    st.session_state["is_authenticated"] = False
    st.session_state["user"] = None
    st.session_state["current_page"] = "Login"


def get_current_user() -> Optional[Dict[str, Any]]:
    """Retrieve the current authenticated user dictionary."""
    if st.session_state.get("is_authenticated") and st.session_state.get("user"):
        return st.session_state["user"]
    return None


def is_authenticated() -> bool:
    """Check if a session is currently active."""
    return st.session_state.get("is_authenticated", False)
