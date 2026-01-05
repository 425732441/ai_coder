import os
import asyncio
from typing import Callable, Optional, Dict
# from ai_coder.config import WORK_DIR # No longer needed, passed as arg

def _get_safe_path(filepath: str, work_dir: str) -> str:
    base = os.path.abspath(work_dir)
    target = os.path.abspath(os.path.join(work_dir, filepath))
    if not target.startswith(base):
        raise ValueError(f"Access denied: {filepath} is outside of {work_dir}")
    return target

async def save_file(filepath: str, content: str, work_dir: str, console_confirm_func: Optional[Callable[[str], asyncio.Future[Optional[str]]]] = None, auto_approve_state: Optional[Dict[str, bool]] = None) -> str:
    """Saves text content to a specific file. Useful for writing code."""
    try:
        # Confirmation Logic
        if console_confirm_func and auto_approve_state is not None:
             if not auto_approve_state.get('file', False): 
                confirmation = await console_confirm_func(f"Engineer Agent wants to save file: {filepath}")
                if confirmation == 'n':
                    return "User denied file save."
                elif confirmation == 'a':
                    auto_approve_state['file'] = True

        full_path = _get_safe_path(filepath, work_dir)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"File saved: {filepath}"
    except Exception as e:
        return f"Error saving file: {str(e)}"

async def read_file(filepath: str, work_dir: str) -> str:
    """Reads content from a file."""
    try:
        full_path = _get_safe_path(filepath, work_dir)
        if not os.path.exists(full_path):
            return "Error: File not found."
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"

async def replace_in_file(filepath: str, old_text: str, new_text: str, work_dir: str, console_confirm_func: Optional[Callable[[str], asyncio.Future[Optional[str]]]] = None, auto_approve_state: Optional[Dict[str, bool]] = None) -> str:
    """Replaces unique occurrences of text in a file."""
    try:
        full_path = _get_safe_path(filepath, work_dir)
        if not os.path.exists(full_path):
            return "Error: File not found."

        # Read content
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Check for existence / uniqueness
        count = content.count(old_text)
        if count == 0:
            return "Error: 'old_text' not found in file."
        if count > 1:
            return f"Error: 'old_text' found {count} times. Replacement must be unique to avoid accidents."

        # Confirmation Logic
        if console_confirm_func and auto_approve_state is not None:
             if not auto_approve_state.get('file', False): 
                confirmation = await console_confirm_func(f"Engineer Agent wants to REPLACE text in: {filepath}\nOld: '{old_text[:50]}...'\nNew: '{new_text[:50]}...'")
                if confirmation == 'n':
                    return "User denied file modification."
                elif confirmation == 'a':
                    auto_approve_state['file'] = True

        # Perform Replacement
        new_content = content.replace(old_text, new_text)
        
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(new_content)
            
        return "File updated successfully."

    except Exception as e:
        return f"Error updating file: {str(e)}"
