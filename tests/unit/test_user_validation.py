import pytest

from app.validations.user import UserValidation as V


# ---------- username (linhas 28, 34) ----------
@pytest.mark.parametrize("value", ["ab", "a" * 101, "  ab  "])
def test_username_invalid_length(value):
    with pytest.raises(ValueError, match="between 3 and 100"):
        V.validate_username(value)


@pytest.mark.parametrize("value", ["john doe", "john@doe", "jo$hn", "joão"])
def test_username_invalid_chars(value):
    with pytest.raises(ValueError, match="only letters"):
        V.validate_username(value)


@pytest.mark.parametrize("value", ["abc", "a" * 100, "john_doe-1.x"])
def test_username_valid(value):
    assert V.validate_username(f"  {value}  ") == value


# ---------- password (linha 42) ----------
@pytest.mark.parametrize("value", ["a" * 11, "a" * 129, ""])
def test_password_invalid_length(value):
    with pytest.raises(ValueError, match="between 12 and 128"):
        V.validate_password(value)


@pytest.mark.parametrize("value", ["a" * 12, "a" * 128])
def test_password_valid_boundaries(value):
    assert V.validate_password(value) == value


# ---------- names (linhas 55, 61) ----------
def test_names_none():
    assert V.validate_names(None, "First name") is None


@pytest.mark.parametrize("value", ["", "   "])
def test_names_empty(value):
    with pytest.raises(ValueError, match="First name cannot be empty"):
        V.validate_names(value, "First name")


def test_names_too_long():
    with pytest.raises(ValueError, match="at most 100"):
        V.validate_names("a" * 101, "First name")


def test_names_strips_and_accepts():
    assert V.validate_names("  Marcelo  ", "First name") == "Marcelo"
    assert V.validate_names("a" * 100, "First name") == "a" * 100


# ---------- collection size (linhas 72-81) ----------
def test_collection_too_small():
    with pytest.raises(ValueError, match="at least 1"):
        V.validate_collection_size([], 10, "roles")


def test_collection_too_large():
    with pytest.raises(ValueError, match="at most 10"):
        V.validate_collection_size(list(range(11)), 10, "roles")


@pytest.mark.parametrize("size", [1, 10])
def test_collection_valid_boundaries(size):
    values = list(range(size))
    assert V.validate_collection_size(values, 10, "roles") is values


@pytest.mark.xfail(reason="max_length é ignorado; usa MAX_ROLES_PER_USER", strict=True)
def test_collection_respects_max_length():
    with pytest.raises(ValueError, match="at most 2"):
        V.validate_collection_size([1, 2, 3], 2, "roles")
