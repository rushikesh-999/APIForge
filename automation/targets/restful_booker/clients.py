"""The direct Restful Booker Platform APIs used by the initial suite."""

from automation.core.http import HttpClient


class AuthClient(HttpClient):
    def login(self, credentials: dict):
        return self.request("POST", "login", json_body=credentials)

    def validate(self, token: str):
        return self.request("POST", "validate", json_body={"token": token})

    def logout(self, token: str):
        return self.request("POST", "logout", json_body={"token": token})


class RoomClient(HttpClient):
    def list(self, dates: dict | None = None):
        return self.request("GET", "/", params=dates)

    def get(self, room_id: int):
        return self.request("GET", str(room_id))

    def create(self, payload: dict):
        return self.request("POST", "/", json_body=payload)

    def update(self, room_id: int, payload: dict):
        return self.request("PUT", str(room_id), json_body=payload)

    def delete(self, room_id: int):
        return self.request("DELETE", str(room_id))


class BookingClient(HttpClient):
    def list(self, room_id: int | None = None):
        params = {"roomid": room_id} if room_id is not None else None
        return self.request("GET", "/", params=params)

    def get(self, booking_id: int):
        return self.request("GET", str(booking_id))

    def create(self, payload: dict):
        return self.request("POST", "/", json_body=payload)

    def update(self, booking_id: int, payload: dict):
        return self.request("PUT", str(booking_id), json_body=payload)

    def delete(self, booking_id: int):
        return self.request("DELETE", str(booking_id))

    def summary(self, room_id: int):
        return self.request("GET", "summary", params={"roomid": room_id})

    def unavailable(self, dates: dict):
        return self.request("GET", "unavailable", params=dates)


class MessageClient(HttpClient):
    def list(self):
        return self.request("GET", "/")

    def count(self):
        return self.request("GET", "count")

    def get(self, message_id: int):
        return self.request("GET", str(message_id))

    def send(self, payload: dict):
        return self.request("POST", "/", json_body=payload)

    def mark_read(self, message_id: int):
        return self.request("PUT", f"{message_id}/read")

    def delete(self, message_id: int):
        return self.request("DELETE", str(message_id))


class ReportClient(HttpClient):
    def room(self, room_id: int):
        return self.request("GET", f"room/{room_id}")
