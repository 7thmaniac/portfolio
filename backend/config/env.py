"""Read configuration from environment variables.

Kept separate from settings.py so it has one job (turning environment
variables into Python objects) and can be tested on its own.
"""

import os
from typing import TypedDict, overload
from urllib.parse import parse_qsl, unquote, urlsplit

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_POSTGRES_SCHEMES = frozenset({"postgres", "postgresql"})


class DatabaseConfig(TypedDict):
    ENGINE: str
    NAME: str
    USER: str
    PASSWORD: str
    HOST: str
    PORT: str
    OPTIONS: dict[str, str]


@overload
def env(name: str, default: str) -> str: ...
@overload
def env(name: str, default: None = None) -> str | None: ...
def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default
    return value


def env_bool(name: str, default: bool = False) -> bool:
    value = env(name)
    if value is None:
        return default
    return value.lower().strip() in _TRUE_VALUES


def env_list(name: str, default: str = "") -> list[str]:
    value = env(name)
    if value is None:
        value = default
    items = (item.strip() for item in value.split(","))
    return [item for item in items if item]


def parse_database_url(url: str) -> DatabaseConfig:
    """Parse a database URL into a Django DATABASES dictionary."""
    parsed = urlsplit(url)
    if parsed.scheme not in _POSTGRES_SCHEMES:
        raise ValueError(f"Unsupported database URL scheme: {parsed.scheme!r}")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parsed.path.removeprefix("/"),
        "USER": parsed.username or "",
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port) if parsed.port is not None else "",
        "OPTIONS": dict(parse_qsl(parsed.query)),
    }
