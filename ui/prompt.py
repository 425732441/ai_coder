import os
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.styles import Style
from prompt_toolkit.formatted_text import HTML

class AtFileCompleter(Completer):
    """
    Completes filenames starting with '@'.
    Scans the WORK_DIR recursively.
    """
    def __init__(self, root_dir):
        self.root_dir = root_dir

    def get_completions(self, document, complete_event):
        word = document.get_word_before_cursor(WORD=True)
        
        # Trigger only if the word starts with @
        if not word.startswith('@'):
            return

        search_term = word[1:].lower() # Strip @

        for root, dirs, files in os.walk(self.root_dir):
            # Filtering hidden directories
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
            
            for filename in files:
                if filename.startswith('.'): continue
                
                abs_path = os.path.join(root, filename)
                try:
                    rel_path = os.path.relpath(abs_path, self.root_dir)
                except ValueError:
                    continue
                
                # Check for match
                if search_term in rel_path.lower():
                    yield Completion(
                        f"@{rel_path}",
                        start_position=-len(word),
                        display=HTML(f"<b>{rel_path}</b>"),
                        display_meta="File"
                    )

class UserInputSession:
    def __init__(self, work_dir: str):
        self.work_dir = work_dir
        self.completer = AtFileCompleter(work_dir)
        self.style = Style.from_dict({
            'completion-menu.completion': 'bg:#008888 #ffffff',
            'completion-menu.completion.current': 'bg:#00aaaa #000000',
            'scrollbar.background': 'bg:#88aaaa',
            'scrollbar.button': 'bg:#222222',
        })
        try:
            self.session = PromptSession(
                completer=self.completer,
                style=self.style,
                complete_while_typing=True
            )
            self.interactive = True
        except Exception:
            # Fallback for non-interactive environments (like CI/CD or Agent runner)
            self.interactive = False

    async def prompt(self) -> str:
        if self.interactive:
            return await self.session.prompt_async([('class:user', 'User > ')])
        else:
            print("User > ", end="", flush=True)
            # In a real async fallback, we might use run_in_executor, 
            # but for simple fallback direct input() is okay though blocking.
            return input()

    async def prompt_raw_async(self, message: str) -> str:
        if self.interactive:
            return await self.session.prompt_async(message)
        else:
            print(message, end="", flush=True)
            return input()