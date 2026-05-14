"""
Telegram MCP Server — exposes Telegram Bot API tools to Claude Desktop
via the Model Context Protocol (stdio transport).

Setup:
  1. Copy .env.example to .env and fill in TELEGRAM_BOT_TOKEN
  2. Add this server to Claude Desktop's config (see README)
  3. Run: python server.py
"""

import asyncio
import os
import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

app = Server("telegram-bot")


async def _telegram(method: str, **params) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{BASE_URL}/{method}", json={k: v for k, v in params.items() if v is not None})
        r.raise_for_status()
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(data.get("description", "Telegram API error"))
        return data["result"]


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="send_message",
            description="Send a text message to a Telegram chat.",
            inputSchema={
                "type": "object",
                "properties": {
                    "chat_id": {"type": "string", "description": "Telegram chat ID or @username"},
                    "text": {"type": "string", "description": "Message text (supports Markdown)"},
                    "parse_mode": {
                        "type": "string",
                        "enum": ["Markdown", "HTML", "MarkdownV2"],
                        "description": "Optional parse mode for message formatting",
                    },
                },
                "required": ["chat_id", "text"],
            },
        ),
        types.Tool(
            name="get_updates",
            description="Fetch recent incoming messages and updates from Telegram.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Max number of updates to return (1–100, default 20)",
                        "default": 20,
                    },
                    "offset": {
                        "type": "integer",
                        "description": "Update ID offset — pass (last_update_id + 1) to acknowledge previous updates",
                    },
                },
                "required": [],
            },
        ),
        types.Tool(
            name="get_chat",
            description="Get information about a Telegram chat, group, or channel.",
            inputSchema={
                "type": "object",
                "properties": {
                    "chat_id": {"type": "string", "description": "Telegram chat ID or @username"},
                },
                "required": ["chat_id"],
            },
        ),
        types.Tool(
            name="get_me",
            description="Get basic information about this bot.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if not BOT_TOKEN:
        return [types.TextContent(type="text", text="Error: TELEGRAM_BOT_TOKEN is not set.")]

    try:
        if name == "send_message":
            result = await _telegram(
                "sendMessage",
                chat_id=arguments["chat_id"],
                text=arguments["text"],
                parse_mode=arguments.get("parse_mode"),
            )
            return [types.TextContent(type="text", text=f"Message sent. Message ID: {result['message_id']}")]

        elif name == "get_updates":
            updates = await _telegram(
                "getUpdates",
                limit=arguments.get("limit", 20),
                offset=arguments.get("offset"),
            )
            if not updates:
                return [types.TextContent(type="text", text="No new updates.")]
            lines = []
            for u in updates:
                msg = u.get("message") or u.get("edited_message") or u.get("channel_post")
                if msg:
                    sender = msg.get("from", {}).get("username") or msg.get("from", {}).get("first_name", "unknown")
                    chat_id = msg["chat"]["id"]
                    text = msg.get("text", "<non-text>")
                    lines.append(f"[{u['update_id']}] @{sender} (chat {chat_id}): {text}")
            return [types.TextContent(type="text", text="\n".join(lines) if lines else "No text messages in updates.")]

        elif name == "get_chat":
            result = await _telegram("getChat", chat_id=arguments["chat_id"])
            info = {k: result[k] for k in ("id", "type", "title", "username", "first_name", "last_name", "description") if k in result}
            return [types.TextContent(type="text", text="\n".join(f"{k}: {v}" for k, v in info.items()))]

        elif name == "get_me":
            result = await _telegram("getMe")
            info = {k: result[k] for k in ("id", "username", "first_name", "is_bot") if k in result}
            return [types.TextContent(type="text", text="\n".join(f"{k}: {v}" for k, v in info.items()))]

        else:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]

    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {e}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
