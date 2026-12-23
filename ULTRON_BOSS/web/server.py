"""Lightweight stdlib HTTP server serving ULTRON BOSS HUD to Phone + Laptop browsers."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from core.master_agent import UltronMasterAgent

WEB_DIR = Path(__file__).resolve().parent


def make_handler(master_agent: UltronMasterAgent) -> type[BaseHTTPRequestHandler]:
    class UltronRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            # Keep terminal clean and avoid noisy logs on 4 GB RAM.
            pass

        def _send_json(self, payload: dict, status: int = 200) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_file(self, path: Path, content_type: str) -> None:
            if not path.exists():
                self.send_error(404, "Not found")
                return
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            route = self.path.split("?", 1)[0]
            if route in ("/", "/index.html"):
                self._send_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
                return
            if route == "/manifest.json":
                self._send_file(WEB_DIR / "manifest.json", "application/manifest+json; charset=utf-8")
                return
            if route == "/sw.js":
                self._send_file(WEB_DIR / "sw.js", "application/javascript; charset=utf-8")
                return
            if route == "/icon-192.png":
                self._send_file(WEB_DIR / "icon-192.png", "image/png")
                return
            if route == "/icon-512.png":
                self._send_file(WEB_DIR / "icon-512.png", "image/png")
                return
            if route == "/api/state":
                self._send_json(
                    {
                        "snapshot": master_agent.get_system_snapshot(),
                        "agents": master_agent.list_agents(),
                        "history": master_agent.get_history(limit=20),
                        "stats": master_agent.db.get_task_stats(),
                    }
                )
                return
            self.send_error(404, "Not found")

        def do_POST(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0] != "/api/command":
                self.send_error(404, "Not found")
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(min(length, 16_384)).decode("utf-8", errors="replace")
            try:
                data = json.loads(body)
                text = str(data.get("text", "")).strip()
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON"}, status=400)
                return

            result = master_agent.process_command(text, source="web")
            self._send_json(
                {
                    "agent_name": result.agent_name,
                    "success": result.success,
                    "message": result.message,
                    "risk_level": result.risk_level.value,
                    "requires_approval": result.requires_approval,
                    "approval_id": result.data.get("approval_id"),
                }
            )

    return UltronRequestHandler


def create_web_server(
    master_agent: UltronMasterAgent,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    handler_cls = make_handler(master_agent)
    return ThreadingHTTPServer((host, port), handler_cls)


def run_web_server(
    master_agent: UltronMasterAgent,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> None:
    server = create_web_server(master_agent, host=host, port=port)
    print("=" * 60)
    print("  ULTRON BOSS — Phone + Laptop 3D Hologram Web HUD")
    print(f"  Laptop URL : http://127.0.0.1:{port}")
    if host == "0.0.0.0":
        print(f"  Phone URL  : http://<YOUR-LAPTOP-WIFI-IP>:{port}")
        print("  (Tip: On phone Chrome/Safari -> 'Add to Home Screen' for app mode)")
    else:
        print("  (For phone on same Wi-Fi, launch with: python main.py --web --host 0.0.0.0)")
    print("  Press Ctrl+C to stop.")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nULTRON BOSS Web HUD stopped.")
    finally:
        server.server_close()
