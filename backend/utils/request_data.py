from flask import request


def json_body():
    """The request's JSON object, or {} when the body is missing, malformed or not an object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def text_field(data, key):
    """data[key] with surrounding whitespace removed, or '' when it is missing or not a string."""
    value = data.get(key)
    return value.strip() if isinstance(value, str) else ''


def optional_text(data, key):
    """data[key] stripped, or None when it is missing, blank or not a string."""
    return text_field(data, key) or None
