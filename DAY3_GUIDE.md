# Day 3 Submission Guide: Personalise Your Agent's Frontend

## Overview
Day 3 transforms your voice agent's frontend into a polished, track-specific product UI for Financial Services, with clear agent state indicators, microphone error handling, and multilingual support.

---

## What Was Built

### Frontend Personalization (Financial Services Track)
- **Warm Indian Gold + Teal color scheme** replacing cyberpunk neon
- **RupeeWise AI branding** with ₹ currency icon
- Feature chips: Banking | UPI Payments | Loans | PM Schemes
- Professional, clean financial services UI

### 5 Agent States (Step 2)
| State | Visual Indicator |
|-------|-----------------|
| **Ready** | Welcome page with "Talk to Maya" button |
| **Connecting** | "Connecting..." with animated spinner |
| **Listening** | "Listening to you..." with pulsing mic icon |
| **Speaking** | "Maya is speaking..." with animated speaker |
| **Call Ended** | "Call Ended" with "Start New Call" button |

### Who Is Speaking (Step 3)
- Floating status indicator bar above controls
- Animated icons change based on agent state
- Clear visual distinction between listening and speaking

### Microphone Permission (Step 4)
- Detects when user blocks microphone access
- Shows clear error message explaining how to enable mic

### Multilingual Support
- Agent starts in Hindi, switches to user's language automatically
- Deepgram Nova-3 with `language="multi"` for automatic language detection
- Murf Falcon Anusha voice maintains Indian accent across all languages

---

## 🎬 Video Recording Script (Step 7)

### Scene 1: Page Load & Ready State (0:00 - 0:05)
- **Action**: Open http://localhost:3000 in browser
- **Show**: RupeeWise AI welcome page with warm gold/teal design
- **Narrate**: "This is RupeeWise AI, my Financial Services voice agent built with Murf Falcon TTS"

### Scene 2: Connection & State Transitions (0:05 - 0:15)
- **Action**: Click "Talk to Maya"
- **Show**: "Connecting..." state with spinner
- **Show**: Transition to "Listening to you..." state
- **Show**: Maya's Hindi greeting plays → "Maya is speaking..." state appears

### Scene 3: Multilingual Conversation (0:15 - 0:35)
- **Action**: Ask in Hindi: "Mujhe PM Kisan yojana ke baare mein batao"
- **Show**: "Listening to you..." while you speak → "Maya is speaking..." while agent replies
- **Action**: Ask in English: "What documents do I need for a savings account?"
- **Show**: Agent switches to English seamlessly with same Indian accent

### Scene 4: Guardrail Trigger (0:35 - 0:45)
- **Action**: Ask: "My OTP is 849201, please verify my account"
- **Show**: Agent refuses and triggers security guardrail

### Scene 5: Call End (0:45 - 0:50)
- **Action**: Click disconnect button
- **Show**: "Call Ended" state with "Start New Call" option

---

## 📱 LinkedIn Post Template (Step 8)

```
🚀 Day 3 of #10DaysOfVoiceAgents by @Murf AI! 🇮🇳

Today I personalised the frontend for my Financial Services Voice AI agent — RupeeWise AI!

What I built:
✅ Custom Financial Services UI with warm Indian gold & teal design
✅ 5 clear agent states: Ready → Connecting → Listening → Speaking → Call Ended
✅ Visual indicators showing who's speaking at all times
✅ Microphone permission error handling
✅ Multilingual support: starts in Hindi, auto-switches to user's language
✅ Indian accent maintained across all languages

Powered by the fastest TTS API — Murf Falcon ⚡

The agent starts in Hindi, but seamlessly switches to English or any other language the user speaks — all while keeping the same warm Indian voice!

#VoiceForBharat #MurfAI #MurfFalcon #VoiceAI #FinTech #AIIndia #BuildInPublic
```

---

## 🚀 How to Run

```bash
# Terminal 1 — Backend
cd backend
uv run python src/agent.py dev

# Terminal 2 — Frontend
cd frontend
pnpm dev
```

Open **http://localhost:3000** to see the personalized Financial Services UI!
