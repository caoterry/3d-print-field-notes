"""Claude Code PreToolUse hook, runnable from any folder: python3 /full/path/to/3d-print-field-notes/hook.py

Claude Code refuses a command when the hook says "deny" or exits with code 2, and lets it
through on any other failure. So everything that can go wrong here ends in 2.
"""
import os
import sys

try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from printgate import gate
    sys.exit(gate.hook())
except Exception as ex:
    print(f"printgate hook failed: {ex!r}", file=sys.stderr)
    sys.exit(2)
