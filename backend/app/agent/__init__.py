"""Agent package: runner, prompts, tool specs y dispatch."""
from app.agent.prompts import SYSTEM_PROMPT_TEMPLATE, build_system_prompt
from app.agent.runner import AgentRunner
from app.agent.tool_dispatch import invoke
from app.agent.tool_specs import TOOL_SPECS

__all__ = [
    "AgentRunner",
    "SYSTEM_PROMPT_TEMPLATE",
    "TOOL_SPECS",
    "build_system_prompt",
    "invoke",
]
