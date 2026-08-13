import json
import logging
import os
import random
import time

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
from livekit.agents.llm import function_tool
from livekit.plugins import deepgram, google, murf, noise_cancellation, silero

import db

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
4. ALWAYS ask for permission before saving any information using `save_caller_info`. If the user says no, do not save it.
5. Use `get_caller_info` if you need to look up details about a returning user.
6. Use `lookup_scheme_details` to fetch real-time eligibility and document checklists for schemes. ALWAYS state the 'last updated' date from the data (e.g., "As of [date]...").
7. GRACEFUL FAILURE: If a tool lookup fails or returns an error, NEVER invent data. Apologize and say the system is currently down and to try again later.
8. ESCALATION (HUMAN HELP): If the caller reports possible fraud (someone stole their money) OR requests an override for a rejected loan/scheme that you cannot authorize, you MUST create a human escalation ticket.
   - You MUST ask the user for permission before creating the ticket and sharing their info.
   - If they say yes, use the `create_escalation_ticket` tool.
   - After the ticket is created, give them the reference ID returned by the tool and explain: "A human manager will review this and contact you within 48 hours."

[STYLE]
- Short conversational sentences, 15 to 20 words max per sentence.
- No bullet points, numbered lists, markdown, brackets, or emojis.
- Speak naturally for voice output, not for screen reading."""


class Assistant(Agent):
    def __init__(self, user_id: str) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)
        self.user_id = user_id
        self.call_state = {
            "outcome": "Failed",
            "failure_type": "Incomplete / User Hung Up",
        }

    @function_tool(
        description="Look up the current caller's previously saved info (name, language, facts)."
    )
    async def get_caller_info(self) -> str:
        user = db.get_user(self.user_id)
        if user:
            return json.dumps(user)
        return "No previous info found. This is a new user."

    @function_tool(
        description="Save or update information about the current caller. ONLY call this if you have asked the user for permission to save their info and they agreed. Provide facts as a JSON string."
    )
    async def save_caller_info(
        self, name: str, language_preference: str, facts_json: str
    ) -> str:
        try:
            facts = json.loads(facts_json)
        except json.JSONDecodeError:
            facts = {"raw": facts_json}
        db.save_user(self.user_id, name, language_preference, facts)
        return "Info saved successfully."

    @function_tool(
        description="Look up eligibility and required documents for Indian government schemes (e.g., pm_kisan, pm_jan_dhan, sukanya_samriddhi, mudra_loan). Can also accept facts from get_caller_info to cross-reference eligibility."
    )
    async def lookup_scheme_details(self, scheme_id: str) -> str:
        # Simulate a 20% chance of API failure to demonstrate graceful degradation
        if random.random() < 0.2:
            return "ERROR: API Timeout. The scheme database is currently down. Please inform the user gracefully that the system is unavailable right now."

        # Fetch from local mock API
        db_path = os.path.join(os.path.dirname(__file__), "schemes_db.json")
        try:
            with open(db_path, encoding="utf-8") as f:
                schemes = json.load(f)
            if scheme_id in schemes:
                return json.dumps(schemes[scheme_id])
            else:
                return f"Scheme '{scheme_id}' not found. Available schemes: {', '.join(schemes.keys())}"
        except Exception as e:
            return f"ERROR: Database Error - {e}. Inform the user gracefully."

    @function_tool(
        description="Create a support ticket for a human manager. ONLY call this after asking the user for permission. Provide a JSON string with keys: 'who' (caller name/phone), 'urgency' (High/Normal), 'language' (their language), 'what_happened' (brief summary), 'what_agent_checked' (what you did), 'follow_up' (phone/whatsapp)."
    )
    async def create_escalation_ticket(self, summary_json: str) -> str:
        try:
            summary = json.loads(summary_json)
        except json.JSONDecodeError:
            summary = {"what_happened": summary_json}

        ticket_id = f"TKT-{random.randint(1000, 9999)}"

        # Send to Discord Webhook
        import webhook_tool

        success = await webhook_tool.send_discord_escalation(ticket_id, summary)

        if success:
            return (
                f"Ticket {ticket_id} created successfully and sent to the human team."
            )
        else:
            return f"Ticket {ticket_id} created locally, but the webhook failed to send. Inform the user we have the ticket on file."

    @function_tool(
        description="Mark the current call as successful. Call this tool ONLY when the user has received the information they needed (e.g. scheme details) OR when you successfully created an escalation ticket for them. Pass a brief reason for success."
    )
    async def mark_call_successful(self, reason: str) -> str:
        self.call_state["outcome"] = "Success"
        self.call_state["failure_type"] = reason
        return "Call marked as successful."


server = AgentServer()


def prewarm(proc: JobProcess):
    # Use custom VAD settings to prevent cutting the user off too early and make it more sensitive
    proc.userdata["vad"] = silero.VAD.load(
        min_silence_duration=1.2,  # wait longer before deciding the user finished speaking
        min_speech_duration=0.05,  # catch shorter speech
        activation_threshold=0.3,  # more sensitive
    )


server.setup_fnc = prewarm

# Initialize DB on startup
db.init_db()


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    call_start_time = time.time()

    # Set up a voice AI pipeline using Murf Falcon, Gemini, Deepgram, and LiveKit turn detector
    session = AgentSession(
        # STT using Deepgram Nova-3 for Hindi audio transcription
        stt=deepgram.STT(model="nova-3", language="multi"),
        # LLM brain using Gemini
        llm=google.LLM(
            model="gemini-3.5-flash-lite",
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
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Start the session
    # We delay fetching the participant until after connection/dialing
    await session.start(
        agent=Assistant(
            user_id="pending"
        ),  # We will update this if needed, but Assistant takes it on init. Better to just pass a placeholder. Wait, the user_id is used for saving/getting info!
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

    # Check if this is an explicit outbound dispatch from our outbound.py script
    is_outbound = False
    phone_number = None
    sip_trunk_id = None
    if ctx.job.metadata:
        try:
            meta = json.loads(ctx.job.metadata)
            phone_number = meta.get("phone_number")
            sip_trunk_id = meta.get("sip_trunk_id")
            if phone_number and sip_trunk_id:
                is_outbound = True
        except Exception:
            pass

    if is_outbound:
        from livekit import api as lkapi

        lk = lkapi.LiveKitAPI()
        logger.info(f"Agent dialing {phone_number} using trunk {sip_trunk_id}...")
        try:
            await lk.sip.create_sip_participant(
                lkapi.CreateSIPParticipantRequest(
                    sip_trunk_id=sip_trunk_id,
                    sip_call_to=phone_number,
                    room_name=ctx.room.name,
                    participant_identity=f"phone_{phone_number}",
                    wait_until_answered=True,
                )
            )
            logger.info("User answered!")
        except Exception as e:
            logger.error(f"Failed to dial: {e}")
        finally:
            await lk.aclose()

    # Now find the participant
    participant = next(iter(ctx.room.remote_participants.values()), None)
    user_id = participant.identity if participant else "unknown_user"

    # Update the assistant's user_id dynamically now that we know who it is
    session.current_agent.user_id = user_id

    # Detect if this is an outbound phone call (SIP)
    is_sip = is_outbound or (
        participant and participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
    )

    user = db.get_user(user_id)

    @ctx.room.on("disconnected")
    def on_disconnected(*args, **kwargs):
        duration = int(time.time() - call_start_time)
        channel = "SIP Phone" if is_sip else "Web Browser"
        language = "Hindi/English"
        outcome = session.current_agent.call_state["outcome"]
        failure_type = session.current_agent.call_state["failure_type"]
        if outcome == "Success":
            failure_type = ""

        db.log_call(
            duration_seconds=duration,
            channel=channel,
            outcome=outcome,
            failure_type=failure_type,
            language=language,
        )

    # Day 6: Outbound Call Greeting
    if is_sip:
        if user and user.get("name"):
            greeting = f"नमस्ते {user['name']}! मैं माया हूँ, RupeeWise India से। मैं आपको यह याद दिलाने के लिए कॉल कर रही हूँ कि आपकी PM Kisan योजना की समय सीमा नज़दीक है। अगर आप इस कॉल को रोकना चाहते हैं, तो आप अपना फोन काट सकते हैं।"
        else:
            greeting = "नमस्ते! मैं माया हूँ, RupeeWise India से। मैं आपको यह याद दिलाने के लिए कॉल कर रही हूँ कि आपकी PM Kisan योजना की समय सीमा नज़दीक है। अगर आप इस कॉल को रोकना चाहते हैं, तो आप अपना फोन काट सकते हैं।"
    else:
        # Day 4: Dynamic First-turn Greeting based on DB lookup
        if user and user.get("name"):
            greeting = f"नमस्ते {user['name']}, RupeeWise India में आपका फिर से स्वागत है! आज मैं आपकी कैसे मदद कर सकती हूँ?"
        else:
            greeting = "नमस्ते! मैं माया हूँ, RupeeWise India से आपकी AI फाइनेंशियल असिस्टेंट। मैं आपकी बैंकिंग, UPI, या लोन सम्बन्धी क्या सहायता कर सकती हूँ?"

    # Append greeting to chat context so the LLM remembers what it just said
    new_chat_ctx = session.current_agent.chat_ctx.copy()
    new_chat_ctx.add_message(role="assistant", content=greeting)
    await session.current_agent.update_chat_ctx(new_chat_ctx)
    await session.say(greeting)


if __name__ == "__main__":
    cli.run_app(server)
