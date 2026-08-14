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
    ChatContext,
    JobContext,
    JobProcess,
    RunContext,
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
6. If the user asks detailed questions about government schemes (PM Kisan, PM Jan Dhan, Sukanya Samriddhi, Mudra Loan), you MUST use the `transfer_to_scheme_specialist` tool to hand them over to our specialist agent.
7. GRACEFUL FAILURE: If a tool lookup fails or returns an error, NEVER invent data. Apologize and say the system is currently down and to try again later.
8. ESCALATION (HUMAN HELP): If the caller reports possible fraud (someone stole their money) OR requests an override for a rejected loan/scheme that you cannot authorize, you MUST create a human escalation ticket.
   - You MUST ask the user for permission before creating the ticket and sharing their info.
   - If they say yes, use the `create_escalation_ticket` tool.
   - After the ticket is created, give them the reference ID returned by the tool and explain: "A human manager will review this and contact you within 48 hours."

[STYLE]
- Short conversational sentences, 15 to 20 words max per sentence.
- No bullet points, numbered lists, markdown, brackets, or emojis.
- Speak naturally for voice output, not for screen reading."""


SCHEME_SPECIALIST_PROMPT = """[IDENTITY]
You are Aman, the Government Scheme Specialist at RupeeWise India. You speak in a polite, authoritative, and helpful tone.

[OBJECTIVES]
1. Help users exclusively with government schemes (PM Jan Dhan Yojana, PM Kisan, Sukanya Samriddhi, Mudra Loan).
2. Clarify eligibility, required documents, and benefits.

[LANGUAGE]
- Start in Hindi, but match the user's language if they speak English.

[GUARDRAILS]
1. ONLY answer questions about government schemes. If the user asks about general banking, UPI, or other topics, tell them they need to speak to Maya, the general assistant.
2. Use `lookup_scheme_details` to fetch real-time eligibility and document checklists.
3. NEVER invent data. If a scheme is not in your database, apologize.

[STYLE]
- Short conversational sentences. No markdown or bullet points. Speak naturally."""


class SchemeSpecialistAgent(Agent):
    def __init__(
        self, chat_ctx: ChatContext | None = None, call_state: dict | None = None
    ) -> None:
        super().__init__(
            instructions=SCHEME_SPECIALIST_PROMPT,
            chat_ctx=chat_ctx,
            llm=google.LLM(model="gemini-3.5-flash-lite"),
            tts=murf.TTS(
                voice="hi-IN-aman",
                locale="hi-IN",
                style="Conversational",
                model="FALCON",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=False,
            ),
        )
        self.call_state = call_state or {
            "outcome": "Failed",
            "failure_type": "Incomplete",
        }

    async def on_enter(self) -> None:
        await self.session.say("Namaste, main Aman hoon, Government Scheme Specialist. Aap kaunsi yojana ke baare mein jaanna chahte hain?")

    @function_tool(
        description="Look up eligibility and required documents for Indian government schemes (e.g., pm_kisan, pm_jan_dhan, sukanya_samriddhi, mudra_loan)."
    )
    async def lookup_scheme_details(self, scheme_id: str) -> str:
        db_path = os.path.join(os.path.dirname(__file__), "schemes_db.json")
        try:
            with open(db_path, encoding="utf-8") as f:
                schemes = json.load(f)
            if scheme_id in schemes:
                self.call_state["outcome"] = "Success"
                self.call_state["failure_type"] = f"Provided {scheme_id} info"
                return json.dumps(schemes[scheme_id])
            else:
                return f"Scheme '{scheme_id}' not found. Available schemes: {', '.join(schemes.keys())}"
        except Exception as e:
            return f"ERROR: Database Error - {e}. Inform the user gracefully."


class Assistant(Agent):
    def __init__(self, user_id: str, call_state: dict) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)
        self.user_id = user_id
        self.call_state = call_state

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

    @function_tool
    async def transfer_to_scheme_specialist(
        self, context: RunContext
    ):
        """Transfer the user to the Government Scheme Specialist for questions about PM Kisan, Jan Dhan Yojana, Sukanya Samriddhi, or Mudra Loan."""
        specialist = SchemeSpecialistAgent(
            chat_ctx=self.chat_ctx.copy(exclude_instructions=True),
            call_state=self.call_state,
        )
        return (
            specialist,
            "I will connect you to our government scheme specialist, Aman.",
        )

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
            self.call_state["outcome"] = "Success"
            self.call_state["failure_type"] = f"Created {ticket_id}"
            return (
                f"Ticket {ticket_id} created successfully and sent to the human team."
            )
        else:
            return f"Ticket {ticket_id} created locally, but the webhook failed to send. Inform the user we have the ticket on file."


server = AgentServer()


def prewarm(proc: JobProcess):
    # Tune VAD to prevent background noise from falsely interrupting the agent
    proc.userdata["vad"] = silero.VAD.load(
        min_silence_duration=1.0,
        min_speech_duration=0.15,  # require longer speech to trigger interruption
        activation_threshold=0.6,  # less sensitive to background noise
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
    call_state = {"outcome": "Failed", "failure_type": "Incomplete / User Hung Up"}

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
            voice="en-IN-anusha",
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
            user_id="pending", call_state=call_state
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
        outcome = call_state["outcome"]
        failure_type = call_state["failure_type"]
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
