"""Allowlisted connections to the local and isolated CI targets."""

from dataclasses import dataclass

from requests import Session

from automation.core.config import positive_number
from automation.targets.restful_booker.clients import (
    AuthClient, BookingClient, MessageClient, ReportClient, RoomClient,
)
from scripts.check_target import service_origin, target_environment


@dataclass(frozen=True)
class BookerApi:
    auth: AuthClient
    rooms: RoomClient
    bookings: BookingClient
    messages: MessageClient
    reports: ReportClient
    environment: str

    @classmethod
    def configured(cls, session: Session, observe):
        timeout = positive_number("APIFORGE_HTTP_TIMEOUT", 5)
        environment = target_environment()

        def origin(service):
            return f"{service_origin(service, environment)}/{service}"

        return cls(
            auth=AuthClient(session, origin("auth"), timeout, observe),
            rooms=RoomClient(session, origin("room"), timeout, observe),
            bookings=BookingClient(session, origin("booking"), timeout, observe),
            messages=MessageClient(session, origin("message"), timeout, observe),
            reports=ReportClient(session, origin("report"), timeout, observe),
            environment=environment,
        )

    def share_sandbox_session(self, token: str):
        if self.environment == "compose":
            # CI service aliases are different hosts, unlike the loopback services.
            for service in ("room", "booking", "message"):
                self.auth.session.cookies.set("token", token, domain=f"{service}.apiforge.test", path="/")
