"""Password policy and cryptographically random password generation."""

import secrets
import string


PASSWORD_RULES = "10–64 characters, upper/lowercase letters, a number and a symbol"
SYMBOLS = "!@#$%&*?"


def valid_password(value: str) -> bool:
    return (10 <= len(value) <= 64
            and any(c.islower() for c in value)
            and any(c.isupper() for c in value)
            and any(c.isdigit() for c in value)
            and any(c in SYMBOLS for c in value))


def generate_password(length: int = 18) -> str:
    if not 12 <= length <= 64:
        raise ValueError("Password generation length must be 12–64")
    selected=[secrets.choice(string.ascii_lowercase),
              secrets.choice(string.ascii_uppercase),
              secrets.choice(string.digits),secrets.choice(SYMBOLS)]
    alphabet=string.ascii_letters+string.digits+SYMBOLS
    selected += [secrets.choice(alphabet) for _ in range(length-len(selected))]
    secrets.SystemRandom().shuffle(selected)
    return "".join(selected)
