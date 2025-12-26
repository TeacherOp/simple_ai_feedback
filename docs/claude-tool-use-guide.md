# Claude API Tool Use Guide (Python)

## Overview

Tool use (also called function calling) allows Claude to interact with external functions you define. Claude can request to call these tools, receive results, and use them to provide more accurate responses.

---

## How Tool Use Works

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   User      │────▶│   Claude    │────▶│   Your      │
│   Message   │     │   API       │     │   Tools     │
└─────────────┘     └─────────────┘     └─────────────┘
                          │                    │
                          │  tool_use block    │
                          │◀───────────────────┤
                          │                    │
                          │  tool_result       │
                          │───────────────────▶│
                          │                    │
                          │  Final Response    │
                          │◀───────────────────┘
```

### Flow:
1. You send a message with available `tools` defined
2. Claude decides if a tool is needed and returns a `tool_use` block
3. You execute the tool and send back a `tool_result`
4. Claude generates the final response using the tool result

---

## Tool Definition Schema

Each tool requires three components:

| Parameter      | Description                                           |
|----------------|-------------------------------------------------------|
| `name`         | Tool name (alphanumeric, underscores, hyphens only)   |
| `description`  | Detailed description of what the tool does            |
| `input_schema` | JSON Schema defining expected parameters              |

### Example Tool Definition:

```python
tools = [
    {
        "name": "get_weather",
        "description": "Get the current weather in a given location. Returns temperature and conditions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City and state, e.g. San Francisco, CA"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperature unit"
                }
            },
            "required": ["location"]
        }
    }
]
```

---

## Basic Implementation Pattern

### Installation

```bash
pip install anthropic
```

### Complete Working Example

```python
import anthropic
import json

client = anthropic.Anthropic()

# 1. Define your tools
tools = [
    {
        "name": "get_weather",
        "description": "Get the current weather in a given location",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City and state, e.g. San Francisco, CA"
                }
            },
            "required": ["location"]
        }
    }
]

# 2. Define actual tool implementations
def get_weather(location: str) -> str:
    # Your actual implementation here
    return json.dumps({
        "location": location,
        "temperature": "72°F",
        "condition": "Sunny"
    })

def execute_tool(name: str, input_data: dict) -> str:
    if name == "get_weather":
        return get_weather(input_data["location"])
    raise ValueError(f"Unknown tool: {name}")

# 3. Send message with tools
messages = [{"role": "user", "content": "What's the weather in Boston?"}]

response = client.messages.create(
    model="claude-sonnet-4-5-20250929",
    max_tokens=1024,
    tools=tools,
    messages=messages
)

# 4. Handle tool use loop
while response.stop_reason == "tool_use":
    # Extract tool use blocks
    tool_use_block = next(
        block for block in response.content
        if block.type == "tool_use"
    )

    # Execute the tool
    tool_result = execute_tool(
        tool_use_block.name,
        tool_use_block.input
    )

    # Build messages with tool result
    messages = [
        {"role": "user", "content": "What's the weather in Boston?"},
        {"role": "assistant", "content": response.content},
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use_block.id,
                    "content": tool_result
                }
            ]
        }
    ]

    # Continue conversation
    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1024,
        tools=tools,
        messages=messages
    )

# 5. Get final text response
final_response = next(
    block.text for block in response.content
    if hasattr(block, 'text')
)
print(final_response)
```

---

## Response Structure

### Tool Use Response (from Claude)

When Claude wants to use a tool, `stop_reason` is `"tool_use"`:

```json
{
  "stop_reason": "tool_use",
  "content": [
    {
      "type": "text",
      "text": "I'll check the weather for you."
    },
    {
      "type": "tool_use",
      "id": "toolu_01A09q90qw90lq917835lq9",
      "name": "get_weather",
      "input": {"location": "Boston, MA"}
    }
  ]
}
```

### Tool Result (you send back)

```json
{
  "role": "user",
  "content": [
    {
      "type": "tool_result",
      "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
      "content": "{\"temperature\": \"72°F\", \"condition\": \"Sunny\"}"
    }
  ]
}
```

---

## Tool Runner (Recommended - Beta)

The SDK provides a simpler approach using the `@beta_tool` decorator:

```python
import anthropic
import json
from anthropic import beta_tool

client = anthropic.Anthropic()

@beta_tool
def get_weather(location: str) -> str:
    """Get the current weather in a given location.

    Args:
        location: The city and state, e.g. San Francisco, CA
    """
    return json.dumps({
        "location": location,
        "temperature": "68°F",
        "condition": "Sunny"
    })

@beta_tool
def calculate(a: int, b: int, operation: str) -> str:
    """Perform a calculation.

    Args:
        a: First number
        b: Second number
        operation: One of 'add', 'subtract', 'multiply', 'divide'
    """
    ops = {
        "add": a + b,
        "subtract": a - b,
        "multiply": a * b,
        "divide": a / b if b != 0 else "Error: division by zero"
    }
    return str(ops.get(operation, "Unknown operation"))

# Use the tool runner
runner = client.beta.messages.tool_runner(
    model="claude-sonnet-4-5-20250929",
    max_tokens=1024,
    tools=[get_weather, calculate],
    messages=[
        {"role": "user", "content": "What's the weather in Paris? Also, what's 15 + 27?"}
    ]
)

# Iterate through responses
for message in runner:
    for block in message.content:
        if hasattr(block, 'text'):
            print(block.text)

# Or get final message directly
# final_message = runner.until_done()
```

---

## Handling Errors

### Tool Execution Error

```python
{
    "type": "tool_result",
    "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
    "content": "Error: API service unavailable",
    "is_error": True
}
```

---

## Controlling Tool Behavior

### Tool Choice Options

```python
# Let Claude decide (default)
tool_choice={"type": "auto"}

# Force use of any tool
tool_choice={"type": "any"}

# Force specific tool
tool_choice={"type": "tool", "name": "get_weather"}

# Prevent tool use
tool_choice={"type": "none"}
```

---

## Best Practices

1. **Detailed Descriptions**: Write clear, comprehensive tool descriptions (3-4+ sentences)

2. **Parameter Documentation**: Describe each parameter with examples

3. **Error Handling**: Return meaningful error messages with `is_error: True`

4. **JSON for Complex Results**: Stringify JSON objects before returning

5. **Tool Result Ordering**: In parallel tool use, put all `tool_result` blocks in a single user message

---

## Recommended Model

For tool use, use:
```python
model="claude-sonnet-4-5-20250929"
```

This is Claude Sonnet 4.5 - handles complex tools well and seeks clarification when needed.

---

## Sources

- [Anthropic Tool Use Documentation](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use)
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)
- [Advanced Tool Use Features](https://www.anthropic.com/engineering/advanced-tool-use)
