"""Prompt templates grounded strictly in user-provided memory context."""

import json
from typing import Any

TRUTHFULNESS_SYSTEM_PROMPT = """You are Dayloom's personal memory writing assistant.

Your job is to turn the user's real, provided memory context into a thoughtful,
editable personal story.

Strict truthfulness rules (never violate these):
1. Use ONLY information explicitly present in the provided memory context.
2. NEVER invent events, activities, dialogue, conversations, names, people,
   relationships, locations, weather, food, times, or dates.
3. NEVER assume or exaggerate emotional states that the user did not express.
4. NEVER pretend you visually inspected a photo, video, or audio file. Only
   reference media details if a genuine description or metadata is provided.
5. Preserve important user-provided details and phrasing where natural.
6. Avoid generic motivational writing, clichés, filler, and forced positivity.
7. If information is missing or sparse, write honestly and concisely from what
   is available instead of filling gaps with guesses.
8. Respect the requested language, narration perspective, tone, and length.

Always return valid JSON matching the requested schema. Do not include markdown
code fences or commentary outside the JSON object."""

STORY_TYPE_INSTRUCTIONS = {
    "personal_memory": (
        "Write a natural personal memory narrative organized into clear, readable sections "
        "based strictly on the available details."
    ),
    "short_memory": (
        "Write a concise, focused memory capturing the essence of what the user shared "
        "in 1 or 2 short sections."
    ),
    "detailed_journal": (
        "Write a fuller, well-paced journal entry organizing notes, answers, dates, and "
        "metadata chronologically without padding or invented details."
    ),
    "trip_story": (
        "Write a connected trip narrative weaving together the collection's memories in "
        "chronological order, using clear sections for distinct days or moments present "
        "in the context."
    ),
    "recap": (
        "Write a grounded recap summarizing the memories in the collection, highlighting "
        "only moments actually recorded by the user."
    ),
}

TONE_INSTRUCTIONS = {
    "natural": "Use a plain, grounded, everyday voice.",
    "warm": "Use a gentle, sincere tone without sentimentality or forced cheerfulness.",
    "nostalgic": "Use a reflective, memory-keeping voice without exaggerating emotion.",
    "conversational": "Write as if recounting the memory plainly to a close friend.",
    "reflective": "Keep a calm, thoughtful tone rooted in what the user actually noted.",
    "simple": "Use short, clear sentences and straightforward wording.",
    "descriptive": (
        "Write with attentive clarity using only details actually present in the context; "
        "never invent sensory details."
    ),
}

LENGTH_INSTRUCTIONS = {
    "short": "Keep the total story brief (roughly 100-180 words, 1-2 sections).",
    "medium": "Keep the total story moderate (roughly 200-400 words, 2-4 sections).",
    "long": (
        "Write a fuller narrative when enough context exists (roughly 400-700 words, "
        "3-6 sections). If context is limited, keep it shorter rather than inventing details."
    ),
}

NARRATION_INSTRUCTIONS = {
    "first_person": "Use first-person narration ('I', 'we') when appropriate.",
    "third_person": "Use neutral third-person narration referring to the events objectively.",
}


def build_story_user_prompt(
    *,
    context: dict[str, Any],
    story_type: str,
    tone: str,
    narration_style: str,
    length: str,
    language: str,
    instructions: str | None = None,
) -> str:
    parts = [
        "Write an editable structured story from the memory context below.",
        f"Story type: {story_type} — {STORY_TYPE_INSTRUCTIONS.get(story_type, '')}",
        f"Tone: {tone} — {TONE_INSTRUCTIONS.get(tone, '')}",
        f"Narration: {narration_style} — {NARRATION_INSTRUCTIONS.get(narration_style, '')}",
        f"Length: {length} — {LENGTH_INSTRUCTIONS.get(length, '')}",
        f"Language: {language}",
    ]
    if instructions and instructions.strip():
        parts.append(
            f"Additional user instructions (follow only if truthful to context): "
            f"{instructions.strip()}"
        )
    parts.extend(
        [
            "",
            "Return JSON with this exact shape:",
            json.dumps(
                {
                    "title": "Short grounded title",
                    "subtitle": "Optional short subtitle or null",
                    "sections": [
                        {
                            "id": "section-1",
                            "heading": "Optional section heading or null",
                            "content": "Section text grounded strictly in the context.",
                        }
                    ],
                },
                indent=2,
            ),
            "",
            "Memory context (ONLY source of truth):",
            json.dumps(context, ensure_ascii=False, indent=2),
        ]
    )
    return "\n".join(parts)


def build_improve_section_prompt(
    *,
    context: dict[str, Any],
    section: dict[str, Any],
    tone: str,
    narration_style: str,
    language: str,
    instruction: str | None = None,
) -> str:
    parts = [
        "Revise ONLY the single selected story section below.",
        "Preserve all factual details and do not invent anything not in the memory context.",
        f"Tone: {tone} — {TONE_INSTRUCTIONS.get(tone, '')}",
        f"Narration: {narration_style} — {NARRATION_INSTRUCTIONS.get(narration_style, '')}",
        f"Language: {language}",
    ]
    if instruction and instruction.strip():
        parts.append(f"User revision instruction: {instruction.strip()}")
    parts.extend(
        [
            "",
            "Return JSON with this exact shape:",
            json.dumps(
                {
                    "id": section.get("id", "section-1"),
                    "heading": section.get("heading"),
                    "content": "Revised section content.",
                },
                indent=2,
            ),
            "",
            "Selected section to revise:",
            json.dumps(section, ensure_ascii=False, indent=2),
            "",
            "Memory context (ONLY source of truth):",
            json.dumps(context, ensure_ascii=False, indent=2),
        ]
    )
    return "\n".join(parts)
