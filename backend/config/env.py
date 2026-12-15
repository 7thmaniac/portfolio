"""Read configuration from environment variables.

Kept separate from settings.py so it has one job (turning environment
variables into Python objects) and can be tested on its own.
"""

import os

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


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
