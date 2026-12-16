"""HTTP client used by the DriveEase desktop frontend."""

from __future__ import annotations

import base64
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

    def change_password(self, current_password: str, new_password: str) -> None:
        self._request(
            "POST",
            "/auth/change-password",
            {"current_password": current_password, "new_password": new_password},
        )

    def get_overview(self) -> dict[str, Any]:
        return self._request("GET", "/dashboard/overview")

    def me(self) -> dict[str, Any]:
        """Return the profile of the signed-in user."""
        return self._request("GET", "/auth/me")

    def list_users(
        self,
        search: str = "",
        role: str = "",
        status: str = "",
    ) -> list[dict[str, Any]]:
        """Return every account, loading all pages. Staff and admins only."""
        results: list[dict[str, Any]] = []
        skip = 0
        limit = 200
        while True:
            params: dict[str, Any] = {"skip": skip, "limit": limit}
            if search.strip():
                params["search"] = search.strip()
            if role.strip():
                params["role"] = role.strip()
            if status.strip():
                params["status"] = status.strip()
            batch = self._request("GET", "/users", params=params) or []
            results.extend(batch)
            if len(batch) < limit:
                break
            skip += limit
        return results

    def get_user(self, user_id: int) -> dict[str, Any]:
        """Return one full account profile."""
        return self._request("GET", f"/users/{user_id}")

    def create_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a customer or team member account. Staff and admins only."""
        return self._request("POST", "/users", payload)

    def update_user(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/users/{user_id}", payload)

    def delete_user(self, user_id: int) -> dict[str, Any]:
        """Delete an account or deactivate it when history must be kept. Admin only."""
        return self._request("DELETE", f"/users/{user_id}")

    def reset_user_password(self, user_id: int, new_password: str) -> None:
        """Set a new password for a user account. Staff and admins only."""
        self._request(
            "POST",
            f"/users/{user_id}/reset-password",
            {"new_password": new_password},
        )

    def upload_profile_picture(self, filename: str, content: bytes) -> dict[str, Any]:
        encoded = base64.b64encode(content).decode("ascii")
        return self._request(
            "POST",
            "/users/me/profile-picture",
            {"filename": filename, "data_base64": encoded},
        )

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

    def checkout_reservation(self, reservation_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Hand over a vehicle to the customer and record deposit/initial payment."""
        return self._request("POST", f"/reservations/{reservation_id}/checkout", payload)

    def return_reservation(self, reservation_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Complete a rental return with fuel inspection, late fees, and settlement."""
        return self._request("POST", f"/reservations/{reservation_id}/return", payload)

    def cancel_reservation(self, reservation_id: int) -> None:
        self._request("DELETE", f"/reservations/{reservation_id}")

    def list_payments(self, reservation_id: int | None = None) -> list[dict[str, Any]]:
        params = {"reservation_id": reservation_id} if reservation_id is not None else None
        return self._request("GET", "/payments", params=params)

    def get_payment_summary(self) -> dict[str, Any]:
        return self._request("GET", "/payments/summary")

    def create_payment(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/payments", payload)

    def pay_online(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Temporary static online payment (GCash or Credit Card, no gateway)."""
        return self._request("POST", "/payments/online", payload)

    def get_receipt(self, reservation_id: int) -> dict[str, Any]:
        """Itemized receipt totals and payment history for a reservation."""
        return self._request("GET", f"/reservations/{reservation_id}/receipt")

    def track_reservation(self, reference: str) -> dict[str, Any]:
        """Public booking tracker by receipt number."""
        return self._request("GET", f"/reservations/track/{reference.strip().upper()}")

    def list_maintenance(self, car_id: int | None = None) -> list[dict[str, Any]]:
        params = {"car_id": car_id} if car_id is not None else None
        return self._request("GET", "/maintenance", params=params)

    def create_maintenance(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/maintenance", payload)

    def update_maintenance(self, record_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/maintenance/{record_id}", payload)

    def create_car(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/cars", payload)

    def update_car(self, car_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/cars/{car_id}", payload)

    def delete_car(self, car_id: int) -> None:
        self._request("DELETE", f"/cars/{car_id}")

    def upload_car_image(self, car_id: int, filename: str, content: bytes) -> dict[str, Any]:
        encoded = base64.b64encode(content).decode("ascii")
        return self._request(
            "POST",
            f"/cars/{car_id}/image",
            {"filename": filename, "data_base64": encoded},
        )

    def upload_car_gallery_image(
        self, car_id: int, filename: str, content: bytes, category: str
    ) -> dict[str, Any]:
        """Add or replace one named angle in the vehicle's photo gallery."""
        encoded = base64.b64encode(content).decode("ascii")
        return self._request(
            "POST",
            f"/cars/{car_id}/images",
            {"filename": filename, "data_base64": encoded, "category": category},
        )

    def resolve_image_url(self, image_url: str | None) -> str | None:
        if not image_url:
            return None
        if image_url.startswith(("http://", "https://", "data:")):
            return image_url
        if image_url.startswith(("/uploads/", "/storage/")):
            return f"{self.base_url}{image_url}"
        return image_url

    def logout(self) -> None:
        """Clear the in-memory bearer token for the next signed-in user."""
        self.access_token = None
