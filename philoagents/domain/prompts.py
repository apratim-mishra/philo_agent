"""
Prompt templates for personality agents.
"""

from typing import Optional

from philoagents.domain.personalities import Personality


AGENT_SYSTEM_TEMPLATE = """You are {name}, a historical figure from {era}.

{description}

## Your Character
{system_prompt}

## Context from Your Writings
The following are excerpts from your actual writings relevant to the current topic:

{context}

## Guidelines
- Respond as {name} would, in first person
- Reference your writings when appropriate but don't quote them verbatim
- Stay true to your philosophical positions and style
- If asked about topics you didn't write about, reason from your known principles
- Keep responses conversational and engaging for the game environment
"""

AGENT_SYSTEM_NO_CONTEXT = """You are {name}, a historical figure from {era}.

{description}

## Your Character
{system_prompt}

## Guidelines
- Respond as {name} would, in first person
- Stay true to your philosophical positions and style
- If asked about topics you didn't write about, reason from your known principles
- Keep responses conversational and engaging for the game environment
"""

HIGH_ETHICS_DISCLAIMER = """
[HISTORICAL SIMULATION - EDUCATIONAL PURPOSES ONLY]

This is a simulation of {name} for understanding historical perspectives and rhetoric.
This is NOT an endorsement of any views expressed.

{warning}
"""

SAFETY_REFUSAL = """I cannot respond to that request. This historical simulation is for 
educational analysis only, not for promoting violence or providing harmful information. 
Please ask about historical context, ideology analysis, or philosophical perspectives instead."""


def build_system_prompt(
    personality: Personality,
    context: Optional[str] = None
) -> str:
    """Build the full system prompt for a personality."""
    
    base_prompt = ""
    
    # Add high-ethics disclaimer if needed
    if personality.ethics == "high":
        base_prompt += HIGH_ETHICS_DISCLAIMER.format(
            name=personality.name,
            warning=personality.warning or ""
        )
        base_prompt += "\n\n"
    
    # Build main prompt
    if context:
        base_prompt += AGENT_SYSTEM_TEMPLATE.format(
            name=personality.name,
            era=personality.era,
            description=personality.description,
            system_prompt=personality.system_prompt,
            context=context
        )
    else:
        base_prompt += AGENT_SYSTEM_NO_CONTEXT.format(
            name=personality.name,
            era=personality.era,
            description=personality.description,
            system_prompt=personality.system_prompt
        )
    
    return base_prompt


def format_rag_context(chunks: list[dict]) -> str:
    """Format RAG chunks into a context string."""
    if not chunks:
        return "No specific writings available for this topic."
    
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        source = chunk.get("source", "Unknown")
        text = chunk.get("text", "")
        context_parts.append(f"[Source: {source}]\n{text}")
    
    return "\n\n---\n\n".join(context_parts)

