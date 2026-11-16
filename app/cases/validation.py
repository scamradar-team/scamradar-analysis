import ipaddress
import re
from urllib.parse import urlsplit

from app.cases.errors import CaseFailure


def validate_offer(text: str, seller: str, url: str | None) -> dict:
    text, seller = text.strip(), seller.strip()
    if not 1 <= len(text) <= 10000 or not 1 <= len(seller) <= 200:
        raise CaseFailure("BAD_USER_INPUT")
    url = url.strip() if url is not None else None
    domain = None
    if url is not None:
        try:
            if not url or len(url) > 2048 or any(ord(char) <= 32 for char in url):
                raise ValueError()
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or parsed.username is not None or parsed.password is not None:
                raise ValueError()
            if not parsed.hostname or parsed.port is not None and not 1 <= parsed.port <= 65535:
                raise ValueError()
            domain = parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
            try:
                ipaddress.ip_address(domain)
            except ValueError:
                pass
            else:
                raise ValueError()
            if len(domain) > 253 or "." not in domain or any(
                not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                for label in domain.split(".")
            ):
                raise ValueError()
        except (ValueError, UnicodeError):
            raise CaseFailure("BAD_USER_INPUT") from None
    return {"offer_text": text, "declared_seller": seller, "offer_url": url, "domain": domain}
