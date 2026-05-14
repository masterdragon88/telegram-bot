# Telegram MCP Server

Connects Telegram to **Claude Desktop** via the [Model Context Protocol](https://modelcontextprotocol.io).

## Tools exposed

| Tool | Description |
|------|-------------|
| `send_message` | Send a text message to any chat/group/channel |
| `get_updates` | Fetch recent incoming messages |
| `get_chat` | Get info about a chat, group, or channel |
| `get_me` | Get info about this bot |

## Setup

### 1. Create a Telegram bot

Message [@BotFather](https://t.me/BotFather) on Telegram and run `/newbot`.  
Copy the token it gives you.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the token

```bash
cp .env.example .env
# Edit .env and set TELEGRAM_BOT_TOKEN=<your token>
```

### 4. Connect to Claude Desktop

Edit Claude Desktop's config file:

- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

Add the following (adjust the path to where you cloned this repo):

```json
{
  "mcpServers": {
    "telegram": {
      "command": "python",
      "args": ["/absolute/path/to/telegram-bot/server.py"],
      "env": {
        "TELEGRAM_BOT_TOKEN": "your_bot_token_here"
      }
    }
  }
}
```

Restart Claude Desktop. You should see the Telegram tools available in the tools panel.
