import logging
from typing import Any

from reachy_mini_conversation_app.tools.core_tools import Tool, ToolDependencies


logger = logging.getLogger(__name__)


class SetProactiveMode(Tool):
    """Enable or disable proactive idle conversation."""

    name = "set_proactive_mode"
    description = (
        "Enable or disable Winston's proactive idle questions. "
        "Use this when the user asks Winston to stop initiating conversations, "
        "be quiet for a while, or resume proactive conversation."
    )

    parameters_schema = {
        "type": "object",
        "properties": {
            "enabled": {
                "type": "boolean",
                "description": "Whether proactive idle conversation should be enabled.",
            },
        },
        "required": ["enabled"],
    }

    async def __call__(
        self,
        deps: ToolDependencies,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Set proactive conversation mode."""
        enabled = kwargs.get("enabled")

        if not isinstance(enabled, bool):
            return {"error": "enabled must be a boolean"}

        deps.proactive_enabled = enabled

        logger.info("Proactive conversation enabled=%s", enabled)

        return {
            "proactive_enabled": enabled,
        }