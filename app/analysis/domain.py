import ipaddress
import re


def normalize_domain(domain: str) -> str:
    if not isinstance(domain, str):
        raise ValueError("Domain must be text.")
    value = domain.strip().rstrip(".").lower()
    if not value or any(char.isspace() for char in value):
        raise ValueError("Domain is invalid.")
    try:
        normalized = value.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise ValueError("Domain is invalid.") from error
    labels = normalized.split(".")
    if "." not in normalized or len(normalized) > 253 or any(
        len(label) > 63 or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in labels
    ):
        raise ValueError("Domain is invalid.")
    try:
        ipaddress.ip_address(normalized)
    except ValueError:
        pass
    else:
        raise ValueError("Domain is invalid.")
    return normalized
