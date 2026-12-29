import pytest

from src.auth.validators import (
    ValidationError,
    validate_email_address,
    validate_full_name,
    validate_password,
)


def test_valid_password_has_no_problems():
    assert validate_password("Str0ng!Pass") == []


@pytest.mark.parametrize(
    "password, expected",
    [
        ("Sh0rt!", "at least 8"),
        ("alllowercase1!", "uppercase"),
        ("ALLUPPERCASE1!", "lowercase"),
        ("NoNumbers!!", "number"),
        ("NoSpecial123", "special"),
        ("Has Space1!", "spaces"),
        ("A1!" + "a" * 80, "at most 72"),
    ],
)
def test_weak_passwords_are_rejected(password, expected):
    assert any(expected in p for p in validate_password(password))


def test_email_is_normalised():
    assert validate_email_address("  John.Doe@Example.COM ") == "john.doe@example.com"


@pytest.mark.parametrize("bad", ["", "plainaddress", "a@", "@b.com", "a b@c.com", "a@b"])
def test_invalid_emails_rejected(bad):
    with pytest.raises(ValidationError):
        validate_email_address(bad)


def test_full_name_cleaned_and_validated():
    assert validate_full_name("  Anne   O'Neil-Smith ") == "Anne O'Neil-Smith"
    assert validate_full_name("Zoë Müller") == "Zoë Müller"
    for bad in ["", "A", "12345", "Bob<script>", "x" * 101]:
        with pytest.raises(ValidationError):
            validate_full_name(bad)
