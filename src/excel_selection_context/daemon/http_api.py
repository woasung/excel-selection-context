from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ..config import HEALTH_PATH, SELECTION_PATH
from ..models import SelectionRequest
from .state import DaemonState


class _Handler(BaseHTTPRequestHandler):
    server_version = "ExcelSelectionContextHTTP/0.1"

    def do_GET(self) -> None:  # noqa: N802
        if not self._is_authorized():
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
            return
        if self.path != HEALTH_PATH:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        payload = self.server.state.get_health().model_dump()  # type: ignore[attr-defined]
        self._send_json(HTTPStatus.OK, payload)

    def do_POST(self) -> None:  # noqa: N802
        if not self._is_authorized():
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
            return
        if self.path != SELECTION_PATH:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(content_length) if content_length else b"{}"
            data = json.loads(raw.decode("utf-8"))
            request = SelectionRequest.model_validate(data)
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        payload = self.server.state.get_active_selection(request).model_dump()  # type: ignore[attr-defined]
        self._send_json(HTTPStatus.OK, payload)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _is_authorized(self) -> bool:
        expected = f"Bearer {self.server.state.bridge_info.token}"  # type: ignore[attr-defined]
        return self.headers.get("Authorization") == expected

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SelectionHTTPServer(ThreadingHTTPServer):
    def __init__(self, host: str, port: int, state: DaemonState):
        super().__init__((host, port), _Handler)
        self.state = state
