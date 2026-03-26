from dataclasses import dataclass


@dataclass(frozen=True)
class RefreshTokenInput:
    refresh_token: str


@dataclass(frozen=True)
class RefreshTokenOutput:
    access_token: str
    refresh_token: str
