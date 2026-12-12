import re


def parse_amount(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", value):
        raise ValueError("amount must be a rupee string with two decimal places")
    rupees, paise = value.split(".")
    amount = int(rupees) * 100 + int(paise)
    if amount <= 0:
        raise ValueError("amount must be positive")
    return amount


def format_amount(paise):
    rupees, remainder = divmod(paise, 100)
    return f"{rupees}.{remainder:02d}"
