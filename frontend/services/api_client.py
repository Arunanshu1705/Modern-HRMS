"""
API Client for PeopleHub HRMS.
Handles HTTP communication with FastAPI backend with automatic failover to local state.
"""
import os
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

class APIClient:
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")

    def _get_headers(self):
        headers = {"Content-Type": "application/json"}
        token = st.session_state.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def is_backend_online(self) -> bool:
        """Check if FastAPI backend is currently running and reachable."""
        try:
            res = requests.get(f"{self.base_url}/health", timeout=1.5)
            return res.status_code == 200
        except Exception:
            return False

    def get(self, endpoint: str, params: dict = None):
        """GET request with error resilience."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.get(url, headers=self._get_headers(), params=params, timeout=3.0)
            return response
        except Exception as e:
            return None

    def post(self, endpoint: str, data: dict = None):
        """POST request with error resilience."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.post(url, headers=self._get_headers(), json=data, timeout=3.0)
            return response
        except Exception as e:
            return None

    def put(self, endpoint: str, data: dict = None):
        """PUT request with error resilience."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.put(url, headers=self._get_headers(), json=data, timeout=3.0)
            return response
        except Exception as e:
            return None

    def delete(self, endpoint: str):
        """DELETE request with error resilience."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.delete(url, headers=self._get_headers(), timeout=3.0)
            return response
        except Exception as e:
            return None

# Global client singleton
client = APIClient()
