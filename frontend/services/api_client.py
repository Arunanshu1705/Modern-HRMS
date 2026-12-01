"""
HTTP client for the PeopleHub FastAPI backend.

fetch() reads (cached for a few seconds per browser session, because Streamlit reruns the whole
page on every click), send() writes and drops that cache. Problems are raised as ApiError with a
message that can be shown to the user.
"""
import os
import time
from functools import wraps

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
CACHE_SECONDS = 15
TIMEOUT = (3.05, 30)
CACHE_KEY, EXPIRED_KEY, FLASH_KEY = "_api_cache", "_session_expired", "_flash"


class ApiError(Exception):
    """A request the backend refused, or could not be reached for (status 0)."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def _message(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        detail = None
    if isinstance(detail, list):  # validation errors
        return "; ".join(str(d.get("msg", "Invalid value")).removeprefix("Value error, ") for d in detail)
    return detail or f"The server could not complete this request ({response.status_code})."


def _request(method: str, path: str, timeout=TIMEOUT, **kwargs) -> requests.Response:
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.request(
            method, f"{API_BASE_URL}/api{path}", headers=headers, timeout=timeout, **kwargs
        )
    except requests.RequestException as exc:
        raise ApiError("The PeopleHub server cannot be reached. Please try again in a moment.") from exc
    if response.status_code == 401 and token:
        st.session_state[EXPIRED_KEY] = True
        raise ApiError("Your session has ended. Please sign in again.", 401)
    if not response.ok:
        raise ApiError(_message(response), response.status_code)
    return response


def clear_cache() -> None:
    st.session_state.pop(CACHE_KEY, None)


def fetch(path: str, **params):
    """GET JSON."""
    params = {k: v for k, v in params.items() if v is not None}
    cache = st.session_state.setdefault(CACHE_KEY, {})
    key = (path, tuple(sorted((k, str(v)) for k, v in params.items())))
    hit = cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    data = _request("GET", path, params=params).json()
    cache[key] = (time.monotonic() + CACHE_SECONDS, data)
    return data


def fetch_bytes(path: str) -> bytes:
    """GET a file (payslip PDF)."""
    return _request("GET", path).content


def send(method: str, path: str, json: dict | None = None, timeout=TIMEOUT, **params):
    """POST / PUT / DELETE."""
    try:
        return _request(method, path, json=json, params=params or None, timeout=timeout).json()
    finally:
        clear_cache()


def flash(message: str, kind: str = "error") -> None:
    """Show a message once, on the next page run."""
    st.session_state[FLASH_KEY] = (kind, message)


def show_flash() -> None:
    kind, message = st.session_state.pop(FLASH_KEY, (None, None))
    if message:
        st.toast(message, icon="✅" if kind == "success" else "⚠️")


def guarded(fn):
    """Wrap a button callback: failures become a message instead of a stack trace."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ApiError as exc:
            flash(str(exc))
            return None
    return wrapper


def attempt(fn, *args, **kwargs) -> bool:
    """Run a write inside a form or dialog. Shows the error in place and returns False on failure."""
    try:
        fn(*args, **kwargs)
        return True
    except ApiError as exc:
        if exc.status == 401:
            st.rerun()
        st.error(str(exc))
        return False
