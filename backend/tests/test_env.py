import pytest

from config.env import env, env_bool, env_list, parse_database_url


@pytest.mark.parametrize(
    "value",
    [
        "1",
        "true",
        "True",
        "TRUE",
        "yes",
        "Yes",
        "YES",
        "on",
        "On",
        "ON",
        " true ",
        "\ttrue\n",
        " ON ",
    ],
)
def test_env_bool_reads_common_true_values(monkeypatch, value):
    monkeypatch.setenv("FLAG", value)
    assert env_bool("FLAG") is True


@pytest.mark.parametrize(
    "value", ["0", "false", "no", "off", "", "tr ue", " ", "truee"]
)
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


def test_env_list_splits_on_commas(monkeypatch):
    monkeypatch.setenv("ITEMS", "a,b")
    assert env_list("ITEMS") == ["a", "b"]


def test_env_list_missing_without_default_is_empty(monkeypatch):
    monkeypatch.delenv("ITEMS", raising=False)
    assert env_list("ITEMS") == []


def test_env_list_strips_whitespace_around_items(monkeypatch):
    monkeypatch.setenv("ITEMS", " a, b ")
    assert env_list("ITEMS") == ["a", "b"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param("a, ,b", ["a", "b"], id="one-space"),
        pytest.param("a,  ,b", ["a", "b"], id="many-spaces"),
        pytest.param("a,\t,b", ["a", "b"], id="tab"),
        pytest.param("a,b, ", ["a", "b"], id="trailing-blank"),
        pytest.param(" ,a, ,b, ", ["a", "b"], id="blanks-everywhere"),
        pytest.param("   ", [], id="only-whitespace"),
        pytest.param("          , a", ["a"], id="leading-blank-item"),
        pytest.param("a,          ", ["a"], id="trailing-blank-item"),
    ],
)
def test_env_list_drops_blank_items(monkeypatch, value, expected):
    monkeypatch.setenv("ITEMS", value)
    assert env_list("ITEMS") == expected


def test_env_list_returns_default_when_missing(monkeypatch):
    monkeypatch.delenv("ITEMS", raising=False)
    assert env_list("ITEMS", default="a,b") == ["a", "b"]


def test_env_list_empty_value_ignores_default(monkeypatch):
    monkeypatch.setenv("ITEMS", "")
    assert env_list("ITEMS", default="x") == []


def test_parse_database_url_local():
    assert parse_database_url("postgres://alice:s3cret@localhost:5432/shop") == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "shop",
        "USER": "alice",
        "PASSWORD": "s3cret",
        "HOST": "localhost",
        "PORT": "5432",
        "OPTIONS": {},
    }


def test_parse_database_url_unquotes_password():
    url = "postgres://alice:p%40ss%3Aword@localhost:5432/shop"
    assert parse_database_url(url)["PASSWORD"] == "p@ss:word"


def test_parse_database_url_query_params_become_options():
    url = (
        "postgresql://neondb_owner:fakepass@ep-example-123456-pooler.us-east-1.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    assert parse_database_url(url)["OPTIONS"] == {
        "sslmode": "require",
        "channel_binding": "require",
    }


def test_parse_database_url_decodes_option_values():
    url = "postgresql://alice:s3cret@localhost:5432/shop?options=endpoint%3Dep-example-123456"
    assert parse_database_url(url)["OPTIONS"] == {
        "options": "endpoint=ep-example-123456"
    }


def test_parse_database_url_missing_port_is_empty_string():
    url = "postgres://alice:s3cret@localhost/shop"
    assert parse_database_url(url)["PORT"] == ""


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_parse_database_url_accepts_postgres_schemes(scheme):
    url = f"{scheme}://alice:s3cret@localhost:5432/shop"
    assert parse_database_url(url)["ENGINE"] == "django.db.backends.postgresql"


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("mysql://alice:s3cret@localhost:3306/shop", id="mysql"),
        pytest.param("sqlite:///db.sqlite3", id="sqlite"),
        pytest.param("https://alice:s3cret@example.com/shop", id="https"),
    ],
)
def test_parse_database_url_rejects_other_schemes(url):
    with pytest.raises(ValueError, match="scheme") as excinfo:
        parse_database_url(url)
    assert "s3cret" not in str(excinfo.value)
