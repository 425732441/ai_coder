import os
import re

def expand_file_refs(text: str, work_dir: str) -> str:
    """
    Scans the input text for '@filepath' patterns.
    If found, reads the file content and appends it to the text.
    Returns the expanded text with file contents.
    """
    # Pattern: @ followed by non-whitespace chars
    # We iterate to find unique matches
    matches = set(re.findall(r'@([^\s]+)', text))
    
    if not matches:
        return text

    context_str = "\n\n# User Provided Context Files:\n"
    has_valid_files = False

    for filename in matches:
        # Sanitize and check existence
        # We assume filenames are relative to WORK_DIR
        full_path = os.path.abspath(os.path.join(work_dir, filename))
        
        # Security check: must be inside work_dir
        if not full_path.startswith(os.path.abspath(work_dir)):
            continue
            
        if os.path.exists(full_path) and os.path.isfile(full_path):
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                context_str += f"## File: {filename}\n```\n{content}\n```\n\n"
                has_valid_files = True
            except Exception as e:
                pass
    
    if has_valid_files:
        return text + context_str
    
    return text
