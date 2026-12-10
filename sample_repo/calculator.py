"""Sample buggy app - calculator."""


def add(a, b):
    return a + b


def divide(a, b):
    # BUG: no check for b == 0, raises ZeroDivisionError
    return a / b


def apply_discount(price, percent):
    # BUG: percent > 100 gives a negative price, should be clamped to 0
    return price - (price * percent / 100)
