"""Turning what the user copied from the browser into a ytmusicapi auth file."""

import os
import re

from ytmusicapi.auth.browser import setup_browser


class AuthError(Exception):
    """code is one of: empty, url, powershell, fetch, no_headers, no_cookie, not_logged_in."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _read_ansi_string(text, i):
    """Read the body of a bash $'...' string starting at i."""
    simple = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"'}
    out = []
    while i < len(text) and text[i] != "'":
        if text[i] == "\\" and i + 1 < len(text):
            code = text[i + 1]
            hex_match = re.match(r"u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})", text[i + 1:i + 6])
            if hex_match:
                out.append(chr(int(hex_match.group(1) or hex_match.group(2), 16)))
                i += 1 + len(hex_match.group(0))
            else:
                out.append(simple.get(code, "\\" + code))
                i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out), i + 1


def _tokenize(command):
    """Split a shell command into words, following bash quoting rules."""
    words, word, started = [], [], False
    i, size = 0, len(command)
    while i < size:
        char = command[i]
        if char in " \t\r\n":
            if started:
                words.append("".join(word))
                word, started = [], False
            i += 1
            continue
        if char == "\\":
            following = command[i + 1:i + 3]
            if following == "\r\n":
                i += 3
            elif following[:1] == "\n":
                i += 2
            else:
                word.append(following[:1])
                started = True
                i += 2
            continue
        started = True
        if command[i:i + 2] == "$'":
            value, i = _read_ansi_string(command, i + 2)
            word.append(value)
        elif char == "'":
            end = command.find("'", i + 1)
            end = size if end < 0 else end
            word.append(command[i + 1:end])
            i = end + 1
        elif char == '"':
            i += 1
            while i < size and command[i] != '"':
                if command[i] == "\\" and command[i + 1:i + 2] in ('"', "\\", "$", "`"):
                    i += 1
                word.append(command[i])
                i += 1
            i += 1
        else:
            word.append(char)
            i += 1
    if started:
        words.append("".join(word))
    return words


def _unescape_cmd(command):
    """Undo the ^ escaping of Chrome's 'Copy as cURL (cmd)'."""
    command = re.sub(r"\^\r?\n", " ", command)
    return re.sub(r"\^(.)", r"\1", command, flags=re.S)


def _headers_from_curl(command):
    if '^"' in command:
        command = _unescape_cmd(command)
    words = _tokenize(command)
    headers = {}
    seen_curl = 0
    i = 0
    while i < len(words):
        word = words[i]
        value = words[i + 1] if i + 1 < len(words) else ""
        if word in ("curl", "curl.exe"):
            seen_curl += 1
            if seen_curl > 1 and "cookie" in headers:
                break  # "Copy all as cURL": one complete request is enough
        elif word in ("-H", "--header"):
            name, separator, content = value.partition(":")
            if separator and name.strip():
                headers[name.strip().lower()] = content.strip()
            i += 1
        elif word in ("-b", "--cookie"):
            headers["cookie"] = value.strip()
            i += 1
        i += 1
    return headers


def _headers_from_lines(text):
    """Raw 'name: value' lines, as copied from the request headers panel."""
    headers = {}
    pending = None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(":"):
            continue
        if pending:
            headers[pending] = line
            pending = None
        elif re.fullmatch(r"[A-Za-z0-9-]+:", line):
            pending = line[:-1].lower()
        else:
            match = re.match(r"([A-Za-z0-9-]+):\s*(.*)", line)
            if match:
                headers[match.group(1).lower()] = match.group(2)
    return headers


def parse_headers(text):
    text = (text or "").strip().lstrip("\ufeff").strip()
    if not text:
        raise AuthError("empty")
    if re.fullmatch(r"https?://\S+", text):
        raise AuthError("url")
    if "Invoke-WebRequest" in text or text.startswith("$session"):
        raise AuthError("powershell")
    if text.startswith("fetch("):
        raise AuthError("fetch")

    if re.match(r"curl(\.exe)?\s", text):
        headers = _headers_from_curl(text)
    else:
        headers = _headers_from_lines(text)

    if not headers:
        raise AuthError("no_headers")
    if "cookie" not in headers:
        raise AuthError("no_cookie")
    if "__Secure-3PAPISID" not in headers["cookie"]:
        raise AuthError("not_logged_in")

    headers.setdefault("x-goog-authuser", "0")
    # ytmusicapi recognises browser auth by this prefix and recomputes the value
    # from the cookie before every request.
    if "SAPISIDHASH" not in headers.get("authorization", ""):
        headers["authorization"] = "SAPISIDHASH pending"
    return headers


def save_auth(headers, path):
    raw = "\n".join(f"{name}: {value}" for name, value in headers.items())
    content = setup_browser(None, raw)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = f"{path}.tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        handle.write(content)
    os.chmod(temporary, 0o600)  # these are live session cookies
    os.replace(temporary, path)
