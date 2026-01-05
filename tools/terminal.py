import asyncio
from typing import Callable, Dict, Optional # Keep these imports, they are for type hints in functools.partial
# from ai_coder.config import WORK_DIR # No longer needed, passed as arg

# Basic safety check (same as before)
FORBIDDEN_CMDS = ["rm -rf /", "format c:", "mkfs"] # This is now a global/module level constant

async def run_shell_cmd(command: str, console_confirm_func: Callable[[str], asyncio.Future[Optional[str]]], auto_approve_state: Dict[str, bool], work_dir: str) -> str:
    """
    Executes a shell command in the working directory after user confirmation.
    `console_confirm_func`: An async function from AppConsole to get user confirmation.
    `auto_approve_state`: A mutable dict {'shell': bool} for session-level auto-approval.
    `work_dir`: The directory to execute the command in.
    """
    # Safety Check
    if any(bad in command.lower() for bad in FORBIDDEN_CMDS):
        return "Error: Command blocked by safety policy."

    # Confirmation Logic
    if not auto_approve_state.get('shell', False): # Default is False
        confirmation = await console_confirm_func(f"Engineer Agent wants to run shell command: \"{command}\"")
        
        if confirmation == 'n':
            return "User denied execution."
        elif confirmation == 'a':
            auto_approve_state['shell'] = True # Set session-level auto-approve
            
    # Execute the command (same as before)
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=work_dir # Use passed work_dir
        )
        stdout, stderr = await process.communicate()
        
        output = ""
        if stdout: output += f"STDOUT:\n{stdout.decode(errors='replace')}\n"
        if stderr: output += f"STDERR:\n{stderr.decode(errors='replace')}\n"
        
        if not output:
            output = "Command executed. (No output)"
        return output
    except Exception as e:
        return f"Shell Error: {str(e)}"