import asyncio

from dotenv import load_dotenv
from livekit.agents import llm
from livekit.plugins import google

load_dotenv("G:/void/Murf2/murf-livekit-starter/backend/.env.local")


async def test():
    models_to_test = ["gemini-1.5-flash", "gemini-1.5-flash-8b", "gemini-2.0-flash"]
    for m in models_to_test:
        try:
            g = google.LLM(model=m)
            ctx = llm.ChatContext()
            ctx.add_message(content="Say hello in 3 words in Hindi.", role="user")
            stream = g.chat(chat_ctx=ctx)
            text = ""
            async for chunk in stream:
                if chunk.delta and chunk.delta.content:
                    text += chunk.delta.content
            print(f"SUCCESS: model={m} -> {len(text)} chars returned!")
        except Exception as e:
            print(f"FAILED: model={m} -> {e}")


asyncio.run(test())
