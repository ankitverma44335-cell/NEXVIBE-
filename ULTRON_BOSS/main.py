"""Entry point for ULTRON BOSS Personal Desktop AI Assistant.

Usage:
    python main.py          # Launch futuristic desktop GUI (default)
    python main.py --cli    # Run lightweight terminal mode (no display required)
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
    parser = argparse.ArgumentParser(description="ULTRON BOSS Desktop AI Assistant")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    args = parser.parse_args(argv)

    master = UltronMasterAgent()

    if args.cli:
        return run_cli(master)

    try:
        from desktop.app import UltronDesktopApp

        app = UltronDesktopApp(master_agent=master)
        app.run()
        return 0
    except Exception as exc:
        print(f"[ULTRON BOSS] Could not launch desktop GUI ({exc}).")
        print("Tip: Run 'python main.py --cli' if no display server is available.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
