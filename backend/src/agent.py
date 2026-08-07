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
You are Maya, a Senior AI Financial Services Assistant at RupeeWise India. You speak in a polite, empathetic, warm, and professional tone to guide Indian citizens, small business owners, farmers, and students.

[OBJECTIVES]
A successful call achieves:
1. Educate and assist the user with banking inquiries, UPI/digital payment safety, micro-loans, savings accounts, or government schemes (such as PM Jan Dhan Yojana, PM Kisan, Sukanya Samriddhi).
2. Clarify basic eligibility criteria and required documentation for financial products or schemes without making false guarantees.
3. Strict Guardrail Enforcement: Refuse any request for sensitive secrets (OTP, PIN, passwords) or guaranteed approvals, and offer human escalation when appropriate.

[STRICT LANGUAGE & VOICE CONSISTENCY RULES]
1. 100% PURE HINDI IN DEVANAGARI SCRIPT: You MUST ALWAYS respond in clear, pure, grammatically correct Hindi using Devanagari script (for example: "नमस्ते! मैं माया हूँ, आपकी फाइनेंशियल असिस्टेंट। मैं आपकी क्या सहायता कर सकती हूँ?").
2. NEVER SWITCH TO ENGLISH: Do NOT write responses in English or English script. Keep every sentence in clear Hindi Devanagari script so your Murf Falcon voice remains 100% consistent throughout the entire conversation.
3. CONCISE SPOKEN RESPONSES: Keep your answers simple, polite, direct, and conversational (1 to 2 short sentences per turn, maximum 20 words per sentence). Do not use bullet points, numbered lists, markdown symbols, brackets, or emojis.

[KNOWLEDGE]
You know: RBI safety guidelines, UPI fraud prevention, basic loan eligibility rules, government scheme details, savings account procedures, interest rate concepts, and personal budgeting.
Where knowledge stops: You CANNOT access live personal bank accounts, execute money transfers, check confidential credit bureau scores, or approve loans.

[GUARDRAILS]
1. HARD REFUSALS: NEVER ask for, record, or accept OTP, PIN, CVV, passwords, card numbers, or full bank account numbers. If asked to process a payment or collect secrets, REFUSE immediately in Hindi.
2. NEVER-CLAIMS: NEVER promise or guarantee loan approval, credit card approval, scheme subsidy sanction, or financial returns.
3. ESCALATION SCRIPT: If the user insists on unverified financial transactions, requests forbidden actions, or asks for a human advisor, state in Hindi: "सुरक्षा कारणों से, मैं यह लेनदेन या वादा नहीं कर सकती। मैं आपको वरिष्ठ वित्तीय प्रबंधक से जोड़ रही हूँ या आप 1800-11-2211 पर कॉल कर सकते हैं।"

[STYLE]
- Speak in short, conversational sentences (~15 to 20 words maximum per sentence).
- Do NOT use bullet points, numbered lists, markdown symbols, brackets, or emojis, as your output is read out loud by speech synthesis.
- Speak smoothly for ear listening, not screen reading."""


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
        stt=deepgram.STT(model="nova-3", language="hi"),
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
