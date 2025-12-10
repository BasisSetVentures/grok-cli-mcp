#!/usr/bin/env python3
"""Entry point for running grok-cli-mcp server."""

import sys

from .server import main

if __name__ == "__main__":
    sys.exit(main())
