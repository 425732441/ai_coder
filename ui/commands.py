from ai_coder.ui.console import AppConsole
from ai_coder.tools.git_tools import git_status, git_diff
import os
from pathlib import Path
# from ai_coder.config import WORK_DIR # No longer imported directly
from rich.tree import Tree

def build_tree(path: Path, tree: Tree, depth: int, max_depth: int):
    if depth > max_depth:
        # tree.add("[dim]...[/dim]") # Optional: Indicate truncation
        return
    
    try:
        # Sort: directories first, then files
        paths = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return

    for p in paths:
        # Ignore hidden files and pycache
        if p.name.startswith(".") or p.name == "__pycache__":
            continue
            
        if p.is_dir():
            # Add directory branch
            branch = tree.add(f"[bold cyan]{p.name}/[/bold cyan]")
            build_tree(p, branch, depth + 1, max_depth)
        else:
            # Add file leaf
            tree.add(f"[green]{p.name}[/green]")

async def handle_slash_command(command: str, console: AppConsole, agent, auto_approve_state: dict, process_registry: dict) -> bool:
    """
    Handles commands starting with /. 
    Returns True if the command was handled internally.
    """
    cmd_parts = command.strip().split()
    if not cmd_parts: return False
    
    base_cmd = cmd_parts[0].lower()
    
    if base_cmd == "/help":
        console.print_markdown("""
### Available Commands
- `/help`: Show this help
- `/clear`: Clear conversation history (Reset Agent)
- `/status`: Show git status
- `/diff`: Show git diff
- `/files`: List files in 'coding' directory (Tree view)
- `/auth [shell|file] [on|off]`: Manage auto-approval settings
- `/ps`: List background processes
- `/kill <pid>`: Terminate a background process
- `exit` / `quit`: Exit the application
        """, title="Help")
        return True

    elif base_cmd == "/ps":
        if not process_registry:
            console.print_system("No background processes running.")
            return True
        
        # Check and clean up completed processes
        to_remove = []
        for pid, info in process_registry.items():
            if info['process'].returncode is not None:
                to_remove.append(pid)
        
        for pid in to_remove:
            del process_registry[pid]
        
        if not process_registry:
            console.print_system("No background processes running.")
            return True
            
        output = "### Background Processes\n\n"
        for pid, info in process_registry.items():
            status = "Running" if info['process'].returncode is None else f"Exited ({info['process'].returncode})"
            output += f"- **PID {pid}**: {status}\n  - Command: `{info['command']}`\n"
        console.print_markdown(output, title="Process List")
        return True

    elif base_cmd == "/kill":
        if len(cmd_parts) < 2:
            console.print_error("Usage: /kill <pid>")
            return True
        
        try:
            pid = int(cmd_parts[1])
            if pid not in process_registry:
                console.print_error(f"Process {pid} not found. Use /ps to list processes.")
                return True
            
            process_info = process_registry[pid]
            process_info['process'].terminate()
            try:
                await asyncio.wait_for(process_info['process'].wait(), timeout=3)
            except asyncio.TimeoutError:
                process_info['process'].kill()
            
            del process_registry[pid]
            console.print_system(f"Process {pid} terminated successfully.")
        except ValueError:
            console.print_error("Invalid PID. Must be a number.")
        except Exception as e:
            console.print_error(f"Error terminating process: {e}")
        return True

    elif base_cmd == "/auth":
        if len(cmd_parts) == 1:
            # Show status
            status_md = "### Auto-Approval Status\n"
            for key, val in auto_approve_state.items():
                status = "**ON**" if val else "OFF"
                status_md += f"- **{key}**: {status}\n"
            console.print_markdown(status_md, title="Auth Settings")
            return True
        
        elif len(cmd_parts) == 3:
            target = cmd_parts[1].lower()
            action = cmd_parts[2].lower()
            
            if target not in auto_approve_state:
                console.print_error(f"Unknown setting '{target}'. Use 'shell' or 'file'.")
                return True
                
            if action in ['on', 'true', 'yes', '1']:
                auto_approve_state[target] = True
                console.print_system(f"Auto-approval for [bold]{target}[/bold] enabled.")
            elif action in ['off', 'false', 'no', '0']:
                auto_approve_state[target] = False
                console.print_system(f"Auto-approval for [bold]{target}[/bold] disabled.")
            else:
                console.print_error("Invalid action. Use 'on' or 'off'.")
            return True
        else:
            console.print_error("Usage: /auth [shell|file] [on|off]")
            return True

    elif base_cmd == "/status":
        res = await git_status(work_dir=console.work_dir) # Use console.work_dir
        console.print_tool_result("System", res)
        return True

    elif base_cmd == "/diff":
        res = await git_diff(work_dir=console.work_dir) # Use console.work_dir
        console.print_tool_result("System", res)
        return True
        
    elif base_cmd == "/files":
        root_path = Path(console.work_dir) # Use console.work_dir
        if not root_path.exists():
            console.print_error(f"Directory '{console.work_dir}' does not exist.")
            return True

        tree = Tree(f"[bold underline]{console.work_dir}[/bold underline]")
        build_tree(root_path, tree, depth=1, max_depth=5)
        
        console.console.print(tree)
        return True

    elif base_cmd == "/clear":
        try:
            # Agent team reset functionality not directly exposed on group_chat
            # This would require deeper integration or recreating the team
            console.print_warning("Agent team reset not fully implemented yet.")
        except:
            console.print_warning("Agent reset functionality might not be fully supported.")
        return True

    return False
