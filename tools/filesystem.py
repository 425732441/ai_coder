import os
import asyncio
import difflib
from typing import Callable, Optional, Dict

def _get_safe_path(filepath: str, work_dir: str) -> str:
    base = os.path.abspath(work_dir)
    target = os.path.abspath(os.path.join(work_dir, filepath))
    if not target.startswith(base):
        raise ValueError(f"Access denied: {filepath} is outside of {work_dir}")
    return target

def _generate_diff(filepath: str, old_content: str, new_content: str) -> str:
    """Generates a unified diff between old and new content."""
    old_lines = old_content.splitlines(keepends=True)
    new_lines = new_content.splitlines(keepends=True)
    diff = difflib.unified_diff(
        old_lines, new_lines, 
        fromfile=f"a/{filepath}", 
        tofile=f"b/{filepath}"
    )
    return "".join(diff)

async def save_file(filepath: str, content: str, work_dir: str, console_confirm_func: Optional[Callable[[str, Optional[str]], asyncio.Future[Optional[str]]]] = None, auto_approve_state: Optional[Dict[str, bool]] = None) -> str:
    """Saves text content to a specific file. Useful for writing code."""
    try:
        full_path = _get_safe_path(filepath, work_dir)
        
        # Get old content for diff if file exists
        old_content = ""
        if os.path.exists(full_path):
            with open(full_path, "r", encoding="utf-8") as f:
                old_content = f.read()

        # Confirmation Logic
        if console_confirm_func and auto_approve_state is not None:
             if not auto_approve_state.get('file', False): 
                diff = _generate_diff(filepath, old_content, content)
                confirmation = await console_confirm_func(f"Engineer Agent wants to save file: {filepath}", diff=diff)
                if confirmation == 'n':
                    return "User denied file save."
                elif confirmation == 'a':
                    auto_approve_state['file'] = True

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

async def replace_in_file(filepath: str, old_text: str, new_text: str, work_dir: str, console_confirm_func: Optional[Callable[[str, Optional[str]], asyncio.Future[Optional[str]]]] = None, auto_approve_state: Optional[Dict[str, bool]] = None) -> str:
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

        # Prepare new content
        new_content = content.replace(old_text, new_text)

        # Confirmation Logic
        if console_confirm_func and auto_approve_state is not None:
             if not auto_approve_state.get('file', False): 
                diff = _generate_diff(filepath, content, new_content)
                confirmation = await console_confirm_func(f"Engineer Agent wants to REPLACE text in: {filepath}", diff=diff)
                if confirmation == 'n':
                    return "User denied file modification."
                elif confirmation == 'a':
                    auto_approve_state['file'] = True

        # Perform Write
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(new_content)
            
        return "File updated successfully."

    except Exception as e:
        return f"Error updating file: {str(e)}"
