import logging
import os
from typing import Any

import httpx

from reachy_mini_conversation_app.tools.core_tools import Tool, ToolDependencies


logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("REACHY_MINI_BACKEND_URL", "http://192.168.1.214:8020").rstrip("/")


class WriteScratchPad(Tool):
    """Write one note to Reachy's scratch pad."""

    name = "write_scratch_pad"
    description = (
        "Write a note to your scratch pad when the user asks you to note, record, "
        "or write something down. Keep the main content concise. "
        "Optionally include a short context explaining why the note matters or "
        "what was happening when it was written."
    )
    parameters_schema = {
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "The concise note to write to the scratch pad.",
            },
            "context": {
                "type": "string",
                "description": (
                    "Optional brief context explaining why this note was written "
                    "or what was happening when it was written."
                ),
            },
        },
        "required": ["content"],
    }

    async def __call__(self, deps: ToolDependencies, **kwargs: Any) -> dict[str, Any]:
        """Write one scratch-pad note."""
        content = kwargs.get("content")
        context = kwargs.get("context")

        if not isinstance(content, str) or not content.strip():
            logger.warning("write_scratch_pad: empty content")
            return {"error": "content must be a non-empty string"}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{BACKEND_URL}/api/scratch-pad",
                    json={
                        "content": content.strip(),
                        "context": context.strip() if isinstance(context, str) else None,
                    },
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.warning("write_scratch_pad failed: %s", exc)
            return {"error": f"failed to write scratch pad: {exc}"}

        logger.info("Tool call: write_scratch_pad content=%s", content[:120])

        return {"saved": content.strip()}