import pytest

from config.env import env, env_bool


@pytest.mark.parametrize(
    "value", ["1", "true", "True", "TRUE", "yes", "Yes", "YES", "on", "On", "ON", " true ", "\ttrue\n", " ON "]
)
def test_env_bool_reads_common_true_values(monkeypatch, value):
    monkeypatch.setenv("FLAG", value)
    assert env_bool("FLAG") is True


@pytest.mark.parametrize("value", ["0", "false", "no", "off", "", "tr ue", " ", "truee"])
def test_env_bool_false_for_other_values(monkeypatch, value):
    monkeypatch.setenv("FLAG", value)
    assert env_bool("FLAG") is False


def test_env_bool_default_when_missing(monkeypatch):
    monkeypatch.delenv("FLAG", raising=False)
    assert env_bool("FLAG", default=True) is True


def test_env_bool_empty_value_is_false_even_with_default_true(monkeypatch):
    monkeypatch.setenv("FLAG", "")
    assert env_bool("FLAG", default=True) is False


def test_env_returns_the_value(monkeypatch):
    monkeypatch.setenv("NAME", "sasank")
    assert env("NAME") == "sasank"


def test_env_returns_default_when_missing(monkeypatch):
    monkeypatch.delenv("NAME", raising=False)
    assert env("NAME", default="fallback") == "fallback"
