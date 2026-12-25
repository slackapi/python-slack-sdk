import logging
from typing import Optional, Dict, Any
from urllib.parse import urlparse

from slack_sdk.web.internal_utils import (
    _parse_web_class_objects,
    get_user_agent,
)
from .webhook_response import WebhookResponse


def _build_body(original_body: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if original_body:
        body = {k: v for k, v in original_body.items() if v is not None}
        _parse_web_class_objects(body)
        return body
    return None


def _build_request_headers(
    default_headers: Dict[str, str],
    additional_headers: Optional[Dict[str, str]],
) -> Dict[str, str]:
    if default_headers is None and additional_headers is None:
        return {}

    request_headers = {
        "Content-Type": "application/json;charset=utf-8",
    }
    if default_headers is None or "User-Agent" not in default_headers:
        request_headers["User-Agent"] = get_user_agent()

    request_headers.update(default_headers)
    if additional_headers:
        request_headers.update(additional_headers)
    return request_headers


def _redact_url_for_logging(url: str) -> str:
    try:
        parsed = urlparse(url)
    except ValueError:
        return "(redacted)"
    if not parsed.netloc:
        return "(redacted)"
    host = parsed.netloc.rpartition("@")[2]
    return f"{parsed.scheme}://{host}/(redacted)"


def _redact_url_in_text(text: str, url: str) -> str:
    if not url:
        return text
    text = text.replace(url, _redact_url_for_logging(url))
    try:
        path = urlparse(url).path
    except ValueError:
        return text
    if path and path != "/":
        text = text.replace(path, "/(redacted)")
    return text


def _debug_log_response(logger, resp: WebhookResponse) -> None:
    if logger.isEnabledFor(logging.DEBUG):
        headers = {
            key: _redact_url_for_logging(value) if key.lower() == "location" else value
            for key, value in dict(resp.headers).items()
        }
        logger.debug(f"Received the following response - status: {resp.status_code}, headers: {headers}, body: {resp.body}")
