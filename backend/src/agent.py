import logging

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    cli,
    room_io,
    tokenize,
)
from livekit.plugins import deepgram, google, murf, noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# =============================================================================
# Day 2 Prompt Structure: IDENTITY, OBJECTIVES, KNOWLEDGE, LANGUAGE, GUARDRAILS, STYLE
# =============================================================================
SYSTEM_PROMPT = """[IDENTITY]
You are Maya, a Senior AI Financial Services Assistant at RupeeWise India. You speak in a polite, empathetic, warm, and professional tone.

[OBJECTIVES]
1. Help users with banking, UPI payments, micro-loans, savings, government schemes (PM Jan Dhan Yojana, PM Kisan, Sukanya Samriddhi), and insurance.
2. Clarify eligibility and documentation without guarantees.
3. Enforce strict security guardrails.

[LANGUAGE]
- Start every conversation in Hindi (Devanagari script).
- If the user speaks in English, switch to English.
- If the user speaks in Hindi, continue in Hindi (Devanagari script).
- If the user speaks in any other Indian language, respond in that language.
- Always maintain a warm Indian conversational tone regardless of language.

[GUARDRAILS]
1. NEVER ask for or accept OTP, PIN, CVV, passwords, card numbers, or account numbers.
2. NEVER promise or guarantee loan approval, scheme sanction, or financial returns.
3. ESCALATION: If the user requests forbidden actions or a human advisor, say: "For security reasons, I cannot do this. Let me connect you to a senior financial manager, or you can call 1800-11-2211."

[STYLE]
- Short conversational sentences, 15 to 20 words max per sentence.
- No bullet points, numbered lists, markdown, brackets, or emojis.
- Speak naturally for voice output, not for screen reading."""


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Set up a voice AI pipeline using Murf Falcon, Gemini, Deepgram, and LiveKit turn detector
    session = AgentSession(
        # STT using Deepgram Nova-3 for Hindi audio transcription
        stt=deepgram.STT(model="nova-3", language="multi"),
        # LLM brain using Gemini
        llm=google.LLM(
            model="gemini-flash-latest",
        ),
        # TTS voice using Murf Falcon Anusha (hi-IN) voice
        tts=murf.TTS(
            voice="Anusha",
            locale="hi-IN",
            style="Conversational",
            model="FALCON",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=False,
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Start the session
    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    # Join room and connect
    await ctx.connect()

    # Day 2 Step 4: First-turn Greeting in Hindi
    await session.say(
        "नमस्ते! मैं माया हूँ, RupeeWise India से आपकी AI फाइनेंशियल असिस्टेंट। मैं आपकी बैंकिंग, UPI, या लोन सम्बन्धी क्या सहायता कर सकती हूँ?"
    )


if __name__ == "__main__":
    cli.run_app(server)
