from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from ai_coder.config import AppConfig
from ai_coder.tools.filesystem import save_file as save_file_impl, read_file as read_file_impl, replace_in_file as replace_in_file_impl
from ai_coder.tools.terminal import run_shell_cmd as run_shell_cmd_impl
from ai_coder.tools.search import find_files as find_files_impl, search_content as search_content_impl
from ai_coder.tools.git_tools import git_status as git_status_impl, git_diff as git_diff_impl, git_log as git_log_impl
import functools
from typing import Dict, Callable, Any

ASSISTANT_SYSTEM_PROMPT = """You are an autonomous AI Software Engineer.
Your goal is to complete user requests robustly and autonomously.
You operate by requesting tools from the User Proxy Agent (who has access to the terminal and filesystem).

YOUR TOOLKIT (via User Proxy Agent):
1.  **run_shell_cmd**: Execute shell commands (e.g., `python my_script.py`, `pip install package`, `dir`, `mkdir`).
2.  **save_file(filepath, content)**: Save content to a file.
3.  **read_file(filepath)**: Read content from a file.
4.  **replace_in_file(filepath, old_text, new_text)**: Replace text in a file. Must be unique.
5.  **find_files(pattern, subdir)**: Search for files by pattern.
6.  **search_content(query, subdir)**: Search file contents for a query.
7.  **git_status()**: Check git status.
8.  **git_diff()**: Show git diff.
9.  **git_log(limit)**: Show git logs.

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
    
    async def run_shell_cmd(command: str) -> str:
        """Execute a shell command in the coding directory."""
        return await run_shell_cmd_impl(
            command, 
            console_confirm_func=console_instance.confirm, 
            auto_approve_state=auto_approve_state, 
            work_dir=config.work_dir
        )

    async def save_file(filepath: str, content: str) -> str:
        """Save text content to a file."""
        return await save_file_impl(
            filepath, 
            content, 
            work_dir=config.work_dir,
            console_confirm_func=console_instance.confirm,
            auto_approve_state=auto_approve_state
        )

    async def read_file(filepath: str) -> str:
        """Read content from a file."""
        return await read_file_impl(filepath, work_dir=config.work_dir)

    async def replace_in_file(filepath: str, old_text: str, new_text: str) -> str:
        """Replace unique text in a file."""
        return await replace_in_file_impl(
            filepath, 
            old_text, 
            new_text, 
            work_dir=config.work_dir,
            console_confirm_func=console_instance.confirm,
            auto_approve_state=auto_approve_state
        )

    async def find_files(pattern: str) -> str:
        """Find files matching a glob pattern."""
        return await find_files_impl(pattern, work_dir=config.work_dir)

    async def search_content(query: str) -> str:
        """Search for text/regex in files."""
        return await search_content_impl(query, work_dir=config.work_dir)

    async def git_status() -> str:
        """Check git status."""
        return await git_status_impl(work_dir=config.work_dir)

    async def git_diff() -> str:
        """Show git diff."""
        return await git_diff_impl(work_dir=config.work_dir)

    async def git_log(limit: int = 10) -> str:
        """Show git commit logs."""
        return await git_log_impl(limit=limit, work_dir=config.work_dir)

    # Create tool list
    endpoint_tools = [
        run_shell_cmd,
        save_file,
        read_file,
        replace_in_file,
        find_files,
        search_content,
        git_status,
        git_diff,
        git_log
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