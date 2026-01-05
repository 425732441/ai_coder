import json
from typing import Optional # Add this import

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.theme import Theme

# Import the new prompt session
from ai_coder.ui.prompt import UserInputSession

class AppConsole:
    def __init__(self, work_dir: str):
        self.work_dir = work_dir # Expose work_dir
        self.console = Console(theme=Theme({
            "info": "dim cyan",
            "warning": "yellow",
            "error": "bold red",
            "success": "bold green",
            "user": "bold blue",
            "tool": "magenta"
        }))
        # Initialize Prompt Toolkit Session
        self.input_session = UserInputSession(work_dir)

    def print_system(self, text: str):
        self.console.print(f"[info]{text}[/info]")

    def print_error(self, text: str):
        self.console.print(f"[error]{text}[/error]")
    
    async def input(self) -> str:
        """Uses prompt_toolkit for input with autocomplete."""
        return await self.input_session.prompt()

    # --- NEW: Raw prompt for confirmation ---
    async def prompt_raw(self, prompt_message: str = "") -> str:
        if self.input_session.interactive:
            return await self.input_session.prompt_raw_async(prompt_message)
        else:
            self.console.print(prompt_message, end="", style="warning")
            return input()

    # --- NEW: Confirmation method ---
    async def confirm(self, prompt_text: str, diff: Optional[str] = None) -> Optional[str]: # Returns 'y', 'n', 'a' or None for error
        """
        Prompts the user for confirmation.
        Returns 'y' (yes), 'n' (no), 'a' (always allow this type of tool).
        In non-interactive mode, defaults to 'n' for safety.
        """
        if not self.input_session.interactive:
            self.print_warning("Cannot confirm in non-interactive mode. Assuming 'n' for safety.")
            return 'n' # Default to deny for safety in non-interactive

        # Display Diff if provided
        if diff:
            self.console.print(Panel(
                Syntax(diff, "diff", theme="monokai", word_wrap=True, line_numbers=True),
                title="[bold cyan]Pending Changes[/bold cyan]",
                border_style="cyan"
            ))

        # Improved Prompt UI
        self.console.print(Panel(
            f"{prompt_text}\n\n[bold yellow]Options:[/bold yellow]\n"
            "  [bold green]y[/bold green] : Approve once\n"
            "  [bold red]n[/bold red] : Deny\n"
            "  [bold blue]a[/bold blue] : Always approve for this session",
            title="[bold red]Action Required[/bold red]",
            border_style="red"
        ))

        while True:
            response = (await self.prompt_raw("Enter choice (y/n/a): ")).strip().lower()
            if response in ('y', 'yes'):
                return 'y'
            elif response in ('n', 'no'):
                return 'n'
            elif response in ('a', 'always'):
                return 'a'
            else:
                self.console.print("[error]Invalid input. Please enter 'y', 'n', or 'a'.[/error]")

    def print_markdown(self, content: str, title: str = ""):
        self.console.print(Panel(
            Markdown(content), 
            title=f"[bold cyan]{title}[/bold cyan]", 
            border_style="cyan"
        ))

    def print_tool_call(self, name: str, args: str):
        self.console.print(f"[tool]>>> Call Tool:[/tool] [bold]{name}[/bold]")
        try:
            json.loads(args)
            self.console.print(Syntax(args, "json", theme="monokai", word_wrap=True))
        except:
            self.console.print(args)

    def print_tool_result(self, name: str, content: str, is_error: bool = False):
        style = "red" if is_error else "dim white"
        title = f"Result: {name}"
        display_content = content
        if len(display_content) > 2000:
            display_content = display_content[:2000] + "\n...[Output Truncated]..."
        self.console.print(Panel(display_content, title=title, border_style=style))

    def rule(self):
        self.console.rule(style="dim")
