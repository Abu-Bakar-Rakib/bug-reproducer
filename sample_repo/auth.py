"""Sample buggy app - used for demo / eval. DO NOT fix the bug here.

Bug 1: login() fails when the password contains '@'.
A user reported: "Login fails when password has @ symbol, error 500"
"""


def validate_email(email):
    return "@" in email and "." in email


def login(email, password):
    if not validate_email(email):
        return False
    if len(password) < 6:
        return False
    # BUG: password containing '@' is wrongly rejected
    if "@" in password:
        raise ValueError("Invalid character '@' in password")
    return email == "user@test.com" and password == "pass123"


def reset_password(email, new_password):
    if not validate_email(email):
        return False
    if len(new_password) < 6:
        return False
    return True
