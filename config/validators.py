"""Shared field validators used across domain apps."""

import re

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

phone_number_validator = RegexValidator(
    regex=r"^\+?[0-9\-\s()]{7,20}$",
    message="Phone number must be 7-20 characters using digits, spaces, parentheses, hyphens, or an optional leading '+'.",
)

specialization_validator = RegexValidator(
    regex=r"^[A-Za-z][A-Za-z\s\-&/,.]{1,119}$",
    message="Specialization must be 2-120 characters starting with a letter and using valid text characters.",
)


def clean_and_validate_phone_number(value):
    """Strip and validate phone number format and digit length (7-15 digits)."""
    cleaned = value.strip()
    phone_number_validator(cleaned)
    digits = re.sub(r"\D", "", cleaned)
    if not (7 <= len(digits) <= 15):
        raise ValidationError("Phone number must contain between 7 and 15 digits.")
    return cleaned
