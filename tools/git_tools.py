import asyncio
# from ai_coder.config import WORK_DIR # No longer needed, passed as arg

async def _run_git(args: list[str], work_dir: str) -> str:
    try:
        process = await asyncio.create_subprocess_exec(
            "git", *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=work_dir # Use passed work_dir
        )
        stdout, stderr = await process.communicate()
        if stdout: return stdout.decode(errors='replace').strip()
        if stderr: return stderr.decode(errors='replace').strip()
        return ""
    except FileNotFoundError:
        return "Error: Git is not installed or not in PATH."
    except Exception as e:
        return f"Git Error: {str(e)}"

async def git_status(work_dir: str) -> str:
    """Shows the working tree status (short format)."""
    return await _run_git(["status", "-s"], work_dir)

async def git_diff(work_dir: str) -> str:
    """Shows changes between the working tree and the index."""
    return await _run_git(["diff"], work_dir)

async def git_log(limit: int = 5, work_dir: str = ".") -> str:
    """Shows the commit logs."""
    return await _run_git(["log", f"-n {limit}", "--oneline"], work_dir)
