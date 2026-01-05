import asyncio
import os
import sys

from autogen_agentchat.messages import TextMessage, ToolCallRequestEvent, ToolCallExecutionEvent, ModelClientStreamingChunkEvent
from autogen_agentchat.base import TaskResult
from rich.live import Live
from rich.panel import Panel
from rich.markdown import Markdown

from ai_coder.config import load_config
from ai_coder.ui.console import AppConsole
from ai_coder.core.agent import create_agent_team
from ai_coder.core.context import expand_file_refs
from ai_coder.ui.commands import handle_slash_command

async def main():
    # Load Config first
    config = load_config()
    if not config:
        # Cannot use console yet, as it needs config.work_dir
        print("ERROR: Failed to load configuration. Please check OAI_CONFIG_LIST.json")
        return

    # Now that config is loaded, initialize console and ensure work dir exists
    console = AppConsole(config.work_dir)
    os.makedirs(config.work_dir, exist_ok=True)
    
    console.print_system(f"Model Loaded: [bold]{config.model}[/bold]")
    console.print_system(f"Work Directory: [underline]{config.work_dir}[/underline]")
    console.print_system("Type 'exit' to quit or '/help' for commands.\n")

    # Create Agent Team
    auto_approve_state = {'shell': False, 'file': False}
    
    # Process Registry for background commands
    process_registry = {}
    agent_team = create_agent_team(config, console, auto_approve_state, process_registry)

    # Main Loop
    while True:
        try:
            user_input = await console.input()
        except EOFError:
            break
            
        if not user_input.strip():
            continue
        if user_input.lower() in ["exit", "quit"]:
            console.console.print("[bold]Goodbye![/bold]")
            break

        console.rule()
        
        # Handle Slash Commands
        if await handle_slash_command(user_input, console, agent_team, auto_approve_state, process_registry):
            console.rule()
            continue

        # Pre-process input to include referenced files
        task_with_context = expand_file_refs(user_input, config.work_dir)

        # Stream processing
        current_content = ""
        live_display = None

        try:
            async for message in agent_team.run_stream(task=task_with_context):
                if isinstance(message, ModelClientStreamingChunkEvent):
                    if not live_display:
                        live_display = Live(
                            Panel("", title="Thinking...", border_style="cyan"), 
                            console=console.console, 
                            refresh_per_second=10
                        )
                        live_display.start()
                    
                    current_content += message.content
                    live_display.update(Panel(Markdown(current_content), title=f"[bold cyan]{message.source}[/bold cyan]", border_style="cyan"))

                elif isinstance(message, TextMessage):
                    # End of text generation
                    if live_display:
                        live_display.stop()
                        live_display = None
                    current_content = "" # Reset for next turn

                elif isinstance(message, ToolCallRequestEvent):
                    if live_display:
                        live_display.stop()
                        live_display = None
                        current_content = ""

                    for call in message.content:
                        console.print_tool_call(call.name, call.arguments)

                elif isinstance(message, ToolCallExecutionEvent):
                    if live_display:
                        live_display.stop()
                        live_display = None
                        current_content = ""

                    for result in message.content:
                        is_error = result.is_error or "Error" in str(result.content)
                        console.print_tool_result(result.name, str(result.content), is_error)

                elif isinstance(message, TaskResult):
                     pass
                     
            # Cleanup at end of stream
            if live_display:
                live_display.stop()

        except Exception as e:
            if live_display:
                live_display.stop()
            console.print_error(f"Runtime Error: {str(e)}")
        
        console.rule()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nGoodbye!")
