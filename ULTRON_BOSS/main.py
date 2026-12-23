"""Entry point for ULTRON BOSS Personal Desktop & Mobile AI Assistant.

Usage:
    python main.py                           # Launch 3D Hologram Desktop GUI (default)
    python main.py --web                     # Launch Phone + Laptop Web HUD (127.0.0.1:8765)
    python main.py --web --host 0.0.0.0      # Expose Web HUD to your phone on same Wi-Fi
    python main.py --cli                     # Run lightweight terminal mode
"""
from __future__ import annotations

import argparse
import sys

from core.master_agent import UltronMasterAgent


def run_cli(master: UltronMasterAgent) -> int:
    print("=" * 56)
    print("  ULTRON BOSS — Personal Desktop AI (CLI Mode)")
    print("  Type 'help' for commands, 'exit' to quit.")
    print("=" * 56)
    while True:
        try:
            user_input = input("\nYOU > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nShutting down ULTRON BOSS.")
            return 0

        if user_input.lower() in {"exit", "quit"}:
            print("ULTRON BOSS offline.")
            return 0
        result = master.process_command(user_input, source="text")
        print(f"ULTRON [{result.agent_name.upper()}] > {result.message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ULTRON BOSS Desktop & Mobile AI Assistant")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--web", action="store_true", help="Run Phone + Laptop 3D Web HUD (PWA)")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host for --web (use 0.0.0.0 for phone on Wi-Fi)")
    parser.add_argument("--port", type=int, default=8765, help="Port for --web server")
    args = parser.parse_args(argv)

    master = UltronMasterAgent()

    if args.web:
        from web.server import run_web_server

        run_web_server(master, host=args.host, port=args.port)
        return 0

    if args.cli:
        return run_cli(master)

    try:
        from desktop.app import UltronDesktopApp

        app = UltronDesktopApp(master_agent=master)
        app.run()
        return 0
    except Exception as exc:
        print(f"[ULTRON BOSS] Could not launch desktop GUI ({exc}).")
        print("Tip: Run 'python main.py --web' (Phone+Laptop HUD) or 'python main.py --cli'.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
