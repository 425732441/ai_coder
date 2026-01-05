from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from ai_coder.config import AppConfig
from ai_coder.tools.filesystem import save_file, read_file
from ai_coder.tools.terminal import run_shell_cmd
from ai_coder.tools.search import find_files, search_content
from ai_coder.tools.git_tools import git_status, git_diff, git_log
import functools
from typing import Dict, Callable, Any

ASSISTANT_SYSTEM_PROMPT = """You are an autonomous AI Software Engineer.
Your goal is to complete user requests robustly and autonomously.
You operate by requesting tools from the User Proxy Agent (who has access to the terminal and filesystem).

YOUR TOOLKIT (via User Proxy Agent):
1.  **run_shell_cmd**: Execute shell commands (e.g., `python my_script.py`, `pip install package`, `dir`, `mkdir`).
2.  **save_file(filepath, content)**: Save content to a file.
3.  **read_file(filepath)**: Read content from a file.
4.  **find_files(pattern, subdir)**: Search for files by pattern.
5.  **search_content(query, subdir)**: Search file contents for a query.
6.  **git_status()**: Check git status.
7.  **git_diff()**: Show git diff.
8.  **git_log(limit)**: Show git logs.

PROCESS:
1.  **Think First**: Output a short thought explaining WHY you are requesting a tool.
2.  **Request Tool**: Ask the User Proxy Agent to execute a tool.
3.  **Analyze Result**: Review the tool's output.
4.  **Self-Correct**: If errors occur, re-think, propose new actions, or fix code.
5.  **Explore**: If you lack information, use search tools.

IMPORTANT:
-   Do NOT directly execute shell commands. Request them from the User Proxy Agent.
-   Be concise in your text responses, let the code speak.
-   Continue this cycle until the task is complete and verified.
"""

USER_PROXY_SYSTEM_PROMPT = """You are a User Proxy Agent.
You are controlled by the user. Your role is to:
1.  **Execute Tools**: Respond to tool call requests from the Engineer Agent.
2.  **Report Results**: Provide the output of tool execution back to the Engineer Agent.
3.  **Provide Human Input**: If explicitly asked by the Engineer Agent or required by your configuration.

All tool executions are performed from the 'coding' directory.
You will ask for user confirmation for sensitive operations like `run_shell_cmd`.
"""


def create_agent_team(config: AppConfig, console_instance: Any, auto_approve_state: Dict[str, bool]) -> RoundRobinGroupChat:
    model_client = OpenAIChatCompletionClient(
        model=config.model,
        api_key=config.api_key,
        base_url=config.base_url,
        model_info=config.model_info
    )

    # Bind work_dir and confirmation mechanism to tools
    # We use local wrapper functions instead of functools.partial to hide internal arguments 
    # from the LLM's tool schema generation logic (which fails on Callable types).
    
    async def _run_shell_cmd(command: str) -> str:
        """Execute a shell command in the coding directory."""
        return await run_shell_cmd(
            command, 
            console_confirm_func=console_instance.confirm, 
            auto_approve_state=auto_approve_state, 
            work_dir=config.work_dir
        )

    async def _save_file(filepath: str, content: str) -> str:
        """Save text content to a file."""
        return await save_file(
            filepath, 
            content, 
            work_dir=config.work_dir,
            console_confirm_func=console_instance.confirm,
            auto_approve_state=auto_approve_state
        )

    async def _read_file(filepath: str) -> str:
        """Read content from a file."""
        return await read_file(filepath, work_dir=config.work_dir)

    async def _find_files(pattern: str) -> str:
        """Find files matching a glob pattern."""
        return await find_files(pattern, work_dir=config.work_dir)

    async def _search_content(query: str) -> str:
        """Search for text/regex in files."""
        return await search_content(query, work_dir=config.work_dir)

    async def _git_status() -> str:
        """Check git status."""
        return await git_status(work_dir=config.work_dir)

    async def _git_diff() -> str:
        """Show git diff."""
        return await git_diff(work_dir=config.work_dir)

    async def _git_log(limit: int = 10) -> str:
        """Show git commit logs."""
        return await git_log(limit=limit, work_dir=config.work_dir)

    # Create tool list
    endpoint_tools = [
        _run_shell_cmd,
        _save_file,
        _read_file,
        _find_files,
        _search_content,
        _git_status,
        _git_diff,
        _git_log
    ]

    # The Engineer Agent (LLM)
    engineer_agent = AssistantAgent(
        name="Engineer",
        model_client=model_client,
        model_client_stream=True,
        system_message=ASSISTANT_SYSTEM_PROMPT,
        max_tool_iterations=20,
        tools=endpoint_tools,
    )

    # The User Proxy Agent (represents the human and executes tools)
    user_proxy_agent = UserProxyAgent(
        name="User_Proxy",
    )

    # Create a team (group chat) to enable conversation between agents
    group_chat = RoundRobinGroupChat(
        participants=[engineer_agent, user_proxy_agent],
    )
    return group_chat