# Miki AI Behavior

This document describes the AI chat implemented in `src/services/gemini_chat_service.py`
and `src/modules/ai_chat.py`. The code is authoritative when older design notes disagree.

## Personality and Language

Miki's system prompt describes her as a casual, conversational virtual friend who is
a programmer, likes video games, and enjoys learning. It asks for brief, natural
Spanish replies and allows casual conversation, technology, video games, anime,
music, studies, and everyday life.

The project language target is Latin American Spanish, with Chilean usage. The current
system prompt asks for Spanish but does not explicitly enforce a Chilean locale or
vocabulary. **TODO:** confirm and encode the intended Chilean Spanish style in the
runtime prompt.

## Trigger and Response

The AI chat cog ignores messages from bots and responds when a message mentions Miki.
It removes the Discord mention before sending the remaining text to Gemini. An empty
mention becomes a casual greeting request. The response is sent as a Discord embed
with a mental-fatigue phase, percentage, request count, and a ten-block bar.

The user documentation describes server-channel use, but the listener does not check
`message.guild` before handling a mention. **TODO:** decide whether direct messages
should be explicitly excluded and align the implementation and documentation.

The AI service is enabled only when `GEMINI_API_KEY` is configured. Its default model
is `gemini-2.5-flash`. It sends the system prompt and recent conversation messages to
the Gemini API; it has no GitHub, repository, filesystem, or general browsing tool.
Questions about current repository files therefore need supplied context or a separate
repository integration.

## Memory and Request Limits

- Conversation context is an in-memory rolling deque of four individual user/model
  messages per Discord user. It is not stored in SQLite and is lost when the process
  restarts.
- The rolling request limit defaults to 15 per minute.
- The monthly request budget defaults to 14,900 and is stored in SQLite.
- At 90% fatigue, the service stops making Gemini calls until the monthly counter resets.
- The default sleep window is 04:00 inclusive to 10:00 exclusive in
  `America/Santiago`. During sleep, mentions receive a fixed sleep reply without a
  Gemini call. At the wake hour, the cog can post a wake message to the last AI
  channel used since startup.

These values can be changed with `GEMINI_MODEL`, `GEMINI_MONTHLY_LIMIT`,
`GEMINI_RPM_LIMIT`, `MIKI_SLEEP_START_HOUR`, `MIKI_WAKE_HOUR`, and `MIKI_TIMEZONE`.

## Communication Boundaries

The system prompt tells Gemini not to participate in erotic roleplay, romance,
partner simulation, emotional dependency, extended roleplay, or D&D campaigns. It
provides fixed replies for romantic advances and long roleplay requests. The code
also checks a finite list of phrases and returns those replies directly; other
wordings rely on the model following its system prompt. These model instructions
are not a formal guarantee for every possible phrasing.

Traditional Unicode emoji are removed from generated responses; selected symbols
and kaomojis are retained. When the configured creator asks who created or
programmed Miki using one of the recognized phrases, the service returns a fixed
creator-ID reply. For that user, the current system prompt also says not to use
“padre” or “papá” as forms of address.

## Verification Notes

- The four-message context and monthly usage counter have different persistence:
  only monthly usage is persisted in SQLite.
- The current implementation and configuration are in `src/services/gemini_chat_service.py`,
  `src/modules/ai_chat.py`, and `src/config.py`.
- **TODO:** add automated behavioral tests for the creator-specific prompt and the
  documented server-only trigger, once that trigger behavior is decided.
