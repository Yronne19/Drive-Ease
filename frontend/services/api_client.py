"""Small HTTP client used by the authentication screens."""

from __future__ import annotations

import os
from typing import Any

import httpx


class ApiError(RuntimeError):
    """A user-facing error returned by the backend API."""


class ApiClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or os.getenv("API_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.access_token: str | None = None

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                json=payload,
                params=params,
                headers=headers,
                timeout=10,
            )
        except httpx.RequestError as exc:
            raise ApiError(
                "Cannot connect to the backend. Start FastAPI and try again."
            ) from exc

        if response.is_error:
            try:
                detail = response.json().get("detail", "Request failed")
            except (ValueError, AttributeError):
                detail = "Request failed"
            if isinstance(detail, list):
                detail = "; ".join(str(item.get("msg", item)) for item in detail)
            raise ApiError(str(detail))
        if not response.content:
            return None
        return response.json()

    def login(self, email: str, password: str) -> dict[str, Any]:
        data = self._request("POST", "/auth/login", {"email": email, "password": password})
        self.access_token = data["access_token"]
        return data["user"]

    def register(self, full_name: str, email: str, password: str, phone: str = "") -> dict[str, Any]:
        data = self._request(
            "POST",
            "/auth/register",
            {"full_name": full_name, "email": email, "password": password, "phone": phone or None},
        )
        self.access_token = data["access_token"]
        return data["user"]

    def get_overview(self) -> dict[str, Any]:
        return self._request("GET", "/dashboard/overview")

    def me(self) -> dict[str, Any]:
        """Return the profile of the signed-in user."""
        return self._request("GET", "/auth/me")

    def list_users(self) -> list[dict[str, Any]]:
        """Return every account. Staff and admins only."""
        return self._request("GET", "/users")

    def update_user(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/users/{user_id}", payload)

    def list_cars(
        self,
        search: str = "",
        available_only: bool = False,
        available_from: str | None = None,
        available_to: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"available_only": available_only}
        if search.strip():
            params["search"] = search.strip()
        if available_from and available_to:
            params["available_from"] = available_from
            params["available_to"] = available_to
        return self._request("GET", "/cars", params=params)

    def list_reservations(self) -> list[dict[str, Any]]:
        return self._request("GET", "/reservations")

    def create_reservation(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/reservations", payload)

    def update_reservation(self, reservation_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Change the status or the details of one reservation."""
        return self._request("PUT", f"/reservations/{reservation_id}", payload)

    def cancel_reservation(self, reservation_id: int) -> None:
        self._request("DELETE", f"/reservations/{reservation_id}")

    def create_car(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/cars", payload)

    def update_car(self, car_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/cars/{car_id}", payload)

    def delete_car(self, car_id: int) -> None:
        self._request("DELETE", f"/cars/{car_id}")

    def logout(self) -> None:
        """Clear the in-memory bearer token for the next signed-in user."""
        self.access_token = None
