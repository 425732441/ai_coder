import asyncio
from typing import Callable, Dict, Optional # Keep these imports, they are for type hints in functools.partial
# from ai_coder.config import WORK_DIR # No longer needed, passed as arg

# Basic safety check (same as before)
FORBIDDEN_CMDS = ["rm -rf /", "format c:", "mkfs"] # This is now a global/module level constant

async def run_shell_cmd(command: str, console_confirm_func: Callable[[str], asyncio.Future[Optional[str]]], auto_approve_state: Dict[str, bool], work_dir: str, process_registry: Optional[Dict] = None) -> str:
    """
    Executes a shell command in the working directory after user confirmation.
    `console_confirm_func`: An async function from AppConsole to get user confirmation.
    `auto_approve_state`: A mutable dict {'shell': bool} for session-level auto-approval.
    `work_dir`: The directory to execute the command in.
    `process_registry`: Optional dict to track background processes.
    """
    # Detect background execution
    is_background = command.strip().endswith('&')
    if is_background:
        command = command.strip()[:-1].strip()  # Remove & suffix
    
    # Safety Check
    if any(bad in command.lower() for bad in FORBIDDEN_CMDS):
        return "Error: Command blocked by safety policy."

    # Confirmation Logic
    if not auto_approve_state.get('shell', False):
        confirmation = await console_confirm_func(f"Engineer Agent wants to run shell command: \"{command}\"" + (" (BACKGROUND)" if is_background else ""))
        
        if confirmation == 'n':
            return "User denied execution."
        elif confirmation == 'a':
            auto_approve_state['shell'] = True
            
    # Execute the command
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=work_dir
        )
        
        if is_background and process_registry is not None:
            # Background execution: register and return immediately
            pid = process.pid
            process_registry[pid] = {
                'command': command,
                'process': process,
                'started_at': asyncio.get_event_loop().time()
            }
            return f"Background process started with PID: {pid}\nCommand: {command}\nUse '/ps' to list or '/kill {pid}' to terminate."
        
        else:
            # Foreground execution: wait for completion (with timeout)
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=300)  # 5 min timeout
            except asyncio.TimeoutError:
                process.kill()
                return "Error: Command timed out after 300 seconds. Use '&' suffix for background execution."
                
            output = ""
            if stdout: output += f"STDOUT:\n{stdout.decode(errors='replace')}\n"
            if stderr: output += f"STDERR:\n{stderr.decode(errors='replace')}\n"
            
            if not output:
                output = "Command executed. (No output)"
            return output
    except Exception as e:
        return f"Shell Error: {str(e)}"