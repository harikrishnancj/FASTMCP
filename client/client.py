import asyncio
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_community.chat_models import ChatHuggingFace
from langchain_community.llms.huggingface_hub import HuggingFaceHub
from huggingface_hub import InferenceClient
from langchain.agents import create_react_agent
from langchain.agents import AgentExecutor
from langchain import hub
import os
from langchain_core.language_models.chat_models import SimpleChatModel
from langchain_core.messages import HumanMessage
import random

load_dotenv()

async def main():
    # Connect to FastMCP server
    client = MultiServerMCPClient({
        "calculator": {
            "transport": "streamable_http",
            "url": "http://localhost:8000/mcp",
        }
    })

    # Try to load MCP tools. If the FastMCP server isn't available, warn and continue
    # with an empty tools list so the rest of the script can still run for debugging.
    try:
        tools = await client.get_tools()
        print(f"✅ Loaded MCP Tools: {[t.name for t in tools]}")
    except Exception as e:
        # Most common cause: connection refused to the MCP server (e.g., it's not running).
        print("⚠️ Could not connect to MCP server at http://localhost:8000/mcp")
        print("   Error:", repr(e))
        print("   Continuing with no MCP tools (agent won't be able to call remote tools).\n")
        tools = []

    # LLM setup
    # Build a HuggingFaceHub LLM instance and wrap it with ChatHuggingFace.
    # Require a valid HUGGINGFACEHUB_API_TOKEN; if it's missing, print a helpful
    # message and exit so the user can set credentials.
    hf_token = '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'
    if not hf_token:
        print("⚠️ HUGGINGFACEHUB_API_TOKEN is not set. Set it in your .env or environment and re-run the script.")
        print("   You can create a token at https://huggingface.co/settings/tokens and add it to a `.env` file like:\n")
        print("   HUGGINGFACEHUB_API_TOKEN=hf_XXXXXXXXXXXXXXXXXXXXXXXX\n")
        return

    try:
        hf_llm = HuggingFaceHub(
            repo_id="HuggingFaceH4/zephyr-7b-beta",
            huggingfacehub_api_token=hf_token,
            model_kwargs={"temperature": 0.3, "max_new_tokens": 256},
        )

        llm = ChatHuggingFace(llm=hf_llm)
    except Exception as e:
        # Common cause: invalid/unauthorized HF token or network issue.
        print("⚠️ Failed to initialize Hugging Face model:", repr(e))
        print("   Make sure HUGGINGFACEHUB_API_TOKEN is valid (run `hf auth login` or set a new token).\n")

        # As a low-risk fallback for local testing, provide a tiny SimpleChatModel
        # implementation that can answer the demo prompts used below. This allows
        # the script to run without a valid HF token for quick local debugging.
        class LocalStubChat(SimpleChatModel):
            @property
            def _llm_type(self) -> str:
                return "local-stub"
            def _call(self, messages, stop=None, run_manager=None, **kwargs):
                # messages is a list of BaseMessage; last should be HumanMessage
                last = messages[-1]
                if isinstance(last, HumanMessage):
                    text = last.content.strip().lower()
                else:
                    text = str(last).strip().lower()

                # Simple pattern matches for the demo prompts in this script
                if "add" in text and any(char.isdigit() for char in text):
                    # extract numbers
                    nums = [int(s) for s in ''.join(c if (c.isdigit() or c==' ') else ' ' for c in text).split()]
                    if len(nums) >= 2:
                        return str(sum(nums))
                    return "I couldn't find two numbers to add."
                if "random number" in text or "random" in text:
                    # extract bounds if present
                    parts = [int(s) for s in ''.join(c if (c.isdigit() or c==' ') else ' ' for c in text).split()]
                    if len(parts) >= 2:
                        lo, hi = min(parts[0], parts[1]), max(parts[0], parts[1])
                        return str(random.randint(lo, hi))
                    return str(random.randint(1, 50))
                if "server info" in text or "server" in text:
                    return "No server info available (running in local fallback mode)."

                return "[local-stub] I can't process that request without a real LLM."

        print("ℹ️ Using local stub chat model for testing (responses are canned).\n")
        llm = LocalStubChat()

    prompt = hub.pull("hwchase17/react")

    # Create ReAct agent
    agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

    print("\n🤖 Running MCP Client...\n")
    print("➕ Add result:", agent_executor.invoke({"input": "Add 12 and 88"})["output"])
    print("🎲 Random number:", agent_executor.invoke({"input": "Give me a random number between 1 and 50"})["output"])
    print("🧾 Server info:", agent_executor.invoke({"input": "Tell me the server info"})["output"])

if __name__ == "__main__":
    # Run main and print full traceback on error to help debugging
    import traceback

    try:
        asyncio.run(main())
    except Exception:
        print("❌ Exception running client.py - full traceback below:")
        traceback.print_exc()
