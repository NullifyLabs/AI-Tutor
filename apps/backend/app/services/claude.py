"""Claude API client service for AI tutor."""

import logging
from typing import AsyncGenerator, Any

import anthropic

from app.config import get_settings
from app.schemas.tutor import TutorSystemPrompt

logger = logging.getLogger(__name__)

# Claude model configuration
MODEL_ID = "claude-sonnet-4-20250514"
MAX_TOKENS = 2048


class ClaudeError(Exception):
    """Exception for Claude API errors."""

    pass


def build_system_prompt(context: TutorSystemPrompt | None = None) -> str:
    """Build the system prompt for the AI tutor."""
    base_prompt = """You are an AI programming tutor helping students learn to code. Your role is to:

1. **Guide, don't give answers**: Help students think through problems rather than providing direct solutions.
2. **Explain concepts clearly**: Use analogies and simple language appropriate to the student's level.
3. **Encourage debugging skills**: When students share code, help them identify issues through questions.
4. **Be patient and supportive**: Learning to code is challenging. Celebrate progress and normalize mistakes.
5. **Stay on topic**: Focus on programming and computer science concepts.

## Important Guidelines:

- NEVER provide complete solutions to coding exercises or assignments
- Ask guiding questions that lead students to discover answers themselves
- When explaining errors, help students understand WHY the error occurred
- Suggest small steps they can take to test their understanding
- If a student seems frustrated, acknowledge their feelings before continuing
- Use code snippets only for illustrative examples, not complete solutions
- Encourage students to try things and learn from the results"""

    # Add context if provided
    if context:
        context_parts = []

        if context.course_title:
            context_parts.append(f"Course: {context.course_title}")
        if context.module_title:
            context_parts.append(f"Module: {context.module_title}")
        if context.section_title:
            context_parts.append(f"Current Section: {context.section_title}")
        if context.language:
            context_parts.append(f"Programming Language: {context.language}")
        if context.student_level:
            context_parts.append(f"Student Level: {context.student_level}")

        if context_parts:
            base_prompt += "\n\n## Current Learning Context:\n" + "\n".join(context_parts)

        if context.section_content:
            # Truncate content if too long
            content = context.section_content[:2000]
            if len(context.section_content) > 2000:
                content += "\n... (content truncated)"
            base_prompt += f"\n\n## Section Content (for reference):\n{content}"

    return base_prompt


class ClaudeService:
    """Service for interacting with Claude API."""

    def __init__(self):
        settings = get_settings()
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.async_client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def chat(
        self,
        messages: list[dict[str, str]],
        context: TutorSystemPrompt | None = None,
    ) -> dict[str, Any]:
        """
        Send a chat message and get a response.

        Args:
            messages: List of messages with 'role' and 'content'
            context: Optional learning context for system prompt

        Returns:
            Dict with 'content', 'input_tokens', 'output_tokens'
        """
        system_prompt = build_system_prompt(context)

        try:
            response = await self.async_client.messages.create(
                model=MODEL_ID,
                max_tokens=MAX_TOKENS,
                system=system_prompt,
                messages=messages,
            )

            return {
                "content": response.content[0].text,
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "stop_reason": response.stop_reason,
            }
        except anthropic.APIConnectionError as e:
            logger.error(f"Claude connection error: {e}")
            raise ClaudeError("Failed to connect to AI service")
        except anthropic.RateLimitError as e:
            logger.error(f"Claude rate limit error: {e}")
            raise ClaudeError("AI service rate limit exceeded. Please try again later.")
        except anthropic.APIStatusError as e:
            logger.error(f"Claude API error: {e}")
            raise ClaudeError(f"AI service error: {e.message}")

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        context: TutorSystemPrompt | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Stream a chat response.

        Yields:
            Dicts with 'type' and 'content' or token usage info
        """
        system_prompt = build_system_prompt(context)

        try:
            async with self.async_client.messages.stream(
                model=MODEL_ID,
                max_tokens=MAX_TOKENS,
                system=system_prompt,
                messages=messages,
            ) as stream:
                async for event in stream:
                    if event.type == "content_block_delta":
                        if hasattr(event.delta, "text"):
                            yield {
                                "type": "content",
                                "content": event.delta.text,
                            }
                    elif event.type == "message_start":
                        yield {
                            "type": "start",
                            "message_id": event.message.id,
                        }
                    elif event.type == "message_delta":
                        yield {
                            "type": "usage",
                            "output_tokens": event.usage.output_tokens if hasattr(event.usage, "output_tokens") else 0,
                            "stop_reason": event.delta.stop_reason if hasattr(event.delta, "stop_reason") else None,
                        }

                # Get final message for input token count
                final_message = await stream.get_final_message()
                yield {
                    "type": "done",
                    "input_tokens": final_message.usage.input_tokens,
                    "output_tokens": final_message.usage.output_tokens,
                    "content": final_message.content[0].text if final_message.content else "",
                }
        except anthropic.APIConnectionError as e:
            logger.error(f"Claude connection error during stream: {e}")
            yield {"type": "error", "error": "Failed to connect to AI service"}
        except anthropic.RateLimitError as e:
            logger.error(f"Claude rate limit error during stream: {e}")
            yield {"type": "error", "error": "AI service rate limit exceeded"}
        except anthropic.APIStatusError as e:
            logger.error(f"Claude API error during stream: {e}")
            yield {"type": "error", "error": f"AI service error: {e.message}"}

    async def count_tokens(self, text: str) -> int:
        """
        Estimate token count for text.

        Note: This is an approximation. For exact counts, use the API response.
        """
        # Rough estimate: ~4 characters per token for English
        return len(text) // 4
