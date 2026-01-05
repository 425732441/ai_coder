import os
import fnmatch
# from ai_coder.config import WORK_DIR # No longer needed, passed as arg

def _get_safe_path(subdir: str, work_dir: str) -> str:
    base = os.path.abspath(work_dir)
    target = os.path.abspath(os.path.join(work_dir, subdir))
    if not target.startswith(base):
        return base # Fallback to root if unsafe
    return target

async def find_files(pattern: str, subdir: str = ".", work_dir: str = ".") -> str:
    """
    Finds files matching a glob pattern (e.g. '*.py', 'test_*').
    Returns a list of relative paths.
    """
    search_dir = _get_safe_path(subdir, work_dir)
    matches = []
    
    try:
        for root, dirnames, filenames in os.walk(search_dir):
            # Exclude hidden directories
            dirnames[:] = [d for d in dirnames if not d.startswith('.')]
            
            for filename in fnmatch.filter(filenames, pattern):
                abs_path = os.path.join(root, filename)
                rel_path = os.path.relpath(abs_path, work_dir)
                matches.append(rel_path)
        
        if not matches:
            return "No files found matching the pattern."
        return "\n".join(matches)
    except Exception as e:
        return f"Error finding files: {str(e)}"

async def search_content(query: str, subdir: str = ".", work_dir: str = ".") -> str:
    """
    Searches for a text string inside files (case-insensitive).
    Returns 'filename:line_number: content'.
    Limit: Top 50 matches.
    """
    search_dir = _get_safe_path(subdir, work_dir)
    results = []
    count = 0
    MAX_RESULTS = 50
    
    try:
        for root, dirnames, filenames in os.walk(search_dir):
            if count >= MAX_RESULTS: break
            dirnames[:] = [d for d in dirnames if not d.startswith('.')]
            
            for filename in filenames:
                if count >= MAX_RESULTS: break
                
                # Skip binary-like extensions
                if filename.lower().endswith(('.pyc', '.exe', '.dll', '.png', '.jpg', '.zip')):
                    continue

                path = os.path.join(root, filename)
                try:
                    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                        for i, line in enumerate(f):
                            if query.lower() in line.lower():
                                rel_path = os.path.relpath(path, work_dir)
                                results.append(f"{rel_path}:{i+1}: {line.strip()}")
                                count += 1
                                if count >= MAX_RESULTS: break
                except:
                    continue
        
        if not results:
            return f"No matches found for '{query}'."
        return "\n".join(results)
    except Exception as e:
        return f"Error searching content: {str(e)}"