from fastmcp import FastMCP
import random

mcp = FastMCP("simple calculator server")

@mcp.tool
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b

@mcp.tool
def random_number(min_val: int = 0, max_val: int = 100) -> int:
    """Generate a random integer between min_val and max_val."""
    return random.randint(min_val, max_val)

@mcp.resource("resource://server_info")
def server_info() -> dict:
    """Return static information about this MCP server."""
    return {
        "server_name": "Simple Calculator Server",
        "version": "1.0.0",
        "developer": "Harikrishnan",
        "description": "A minimal MCP server for performing basic math operations and generating random numbers.",
        "contact_email": "support@mycalcserver.com"
    }

if __name__ == "__main__":
    mcp.run()  # 👈 Local, no HTTP needed
