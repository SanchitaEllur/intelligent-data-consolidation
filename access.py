"""Access policy for a single shared workspace. Identity comes from Streamlit OIDC."""
import math
import os
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    identity: str
    role: str

    def require(self, roles):
        if not self.identity or self.role not in roles:
            raise PermissionError("Your role does not permit this operation.")


def authorize(claims, issuer, roles):
    subject = claims.get("sub")
    expiry = claims.get("exp")
    if (not issuer or claims.get("iss") != issuer or not isinstance(subject, str)
            or not subject or not isinstance(expiry, (int, float))
            or not math.isfinite(expiry) or expiry <= time.time()):
        raise PermissionError("Sign in again with the configured identity provider.")
    user = Principal(f"{issuer}#{subject}", roles.get(subject, ""))
    user.require({"viewer", "steward", "admin"})
    return user


def deployment_mode():
    import streamlit as st

    configured = os.getenv("ENTITY360_MODE")
    if configured is not None:
        return configured
    try:
        return st.secrets["deployment"]["mode"]
    except (KeyError, FileNotFoundError, TypeError):
        return "demo"


def current_user():
    import streamlit as st

    mode = deployment_mode()
    if mode == "public_demo":
        return Principal("public-visitor", "public_demo")
    if mode == "demo" and st.get_option("server.address") in {"localhost", "127.0.0.1", "::1"}:
        return Principal("local-demo", "admin")
    if mode != "production":
        st.error("A shared listener requires explicit production or public_demo configuration.")
        st.stop()
    try:
        auth = st.secrets["auth"]
        policy = st.secrets["workspace"]
        valid = (all(auth.get(k) for k in ("client_id","client_secret","server_metadata_url","redirect_uri"))
                 and len(auth.get("cookie_secret", "")) >= 32
                 and all(auth[k].startswith("https://") for k in ("server_metadata_url","redirect_uri"))
                 and policy["issuer"].startswith("https://") and bool(policy["roles"]))
    except (KeyError, FileNotFoundError, TypeError, AttributeError):
        valid = False
    if not valid:
        st.error("Configure the identity provider and workspace role assignments to enable sign-in.")
        st.stop()
    if not st.user.is_logged_in:
        st.title("Intelligent Data Consolidation Platform")
        st.button("Sign in to your workspace", on_click=st.login)
        st.stop()
    st.sidebar.button("Sign out", on_click=st.logout)
    try:
        principal = authorize(st.user.to_dict(), policy["issuer"], policy["roles"])
    except PermissionError as exc:
        st.error(str(exc))
        st.stop()
    st.sidebar.caption(f"Workspace role · {principal.role}")
    return principal
