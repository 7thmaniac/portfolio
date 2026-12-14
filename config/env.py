"""Read configuration from environment variables.

kept separate from settings.py so it has one job (turning environment
variables into Python objects) and can be tested on its own.
"""


import os


def env_bool(name: str, default: bool=False) -> bool:
    value = os.getenv(name, "").lower()
    if value == "":
        return default
    return value in {"1", "true", "yes", "on"}