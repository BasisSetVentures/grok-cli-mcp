"""
grok-cli-mcp: MCP server wrapping the Grok CLI.

Provides three tools for interacting with Grok AI:
- grok_query: Simple prompt-response
- grok_chat: Multi-turn conversations
- grok_code: Code generation with context
"""

__version__ = "0.1.0"
__author__ = "Basis Set Ventures"
__license__ = "MIT"

from .server import server
from .types import GrokMessage, GrokParsedOutput

__all__ = ["server", "GrokMessage", "GrokParsedOutput", "__version__"]
