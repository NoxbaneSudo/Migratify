"""Signing in."""

import os

from .auth import parse_headers, save_auth


def sign_in_with(text, auth_path, open_client, on_check=lambda: None):
    """Validate pasted text, prove it works online and only then keep it.

    Returns (client, account name). The previously saved session survives
    anything that goes wrong.
    """
    candidate = auth_path + ".new"
    try:
        save_auth(parse_headers(text), candidate)
        on_check()
        client = open_client(candidate)
        name = client.account_name()
        os.replace(candidate, auth_path)
        return client, name
    finally:
        if os.path.exists(candidate):
            os.remove(candidate)


def read_headers_file(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return raw.decode(encoding, errors="replace")
