# AI Coder - Autonomous AI Software Engineer

An intelligent coding assistant powered by Large Language Models (LLMs) with autonomous tool execution capabilities. The AI Coder can read files, write code, execute shell commands, search content, and manage git operations—all with granular user control and security features.

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Setup Guide](#-setup-guide)
- [User Guide](#-user-guide)
- [Security](#-security)
- [Development](#-development)

## ✨ Features

### Core Capabilities
- **🤖 Autonomous Code Generation**: LLM-powered code writing with multi-turn conversations.
- **📁 File Operations**: Full CRUD support including targeted text replacement (`replace_in_file`).
- **⚙️ Shell Command Execution**: Real-time terminal access with foreground/background support.
- **🔍 Smart Context**: Automatically inject file contents using `@filename` syntax.
- **📊 Git Integration**: In-turn access to status, diffs, and commit history.
- **🔒 Security Controls**: Mandatory user confirmation for sensitive operations (y/n/a).
- **📝 Code Diff Display**: View unified diffs of file changes before confirming (y/n/a).
- **⚡ Process Management**: Background task tracking, listing (`/ps`), and termination (`/kill`).

### User Experience
- **🎨 Rich Terminal UI**: Themed output with syntax highlighting and visual panels.
- **🔧 Runtime Settings**: Toggle auto-approval for shell/file operations dynamically with `/auth`.
- **🚀 Slash Commands**: Quick access to system tools (`/help`, `/ps`, `/kill`, `/auth`).
- **💡 Thinking Process**: Agent explains "WHY" it's taking an action before executing tools.

## 🏗️ Architecture

### System Flow
The application uses a **Single Agent Architecture** for maximum robustness and speed, eliminating redundant interaction cycles.

```mermaid
graph TD
    User([User]) 
    subgraph Main_Loop ["Main Loop (main.py)"]
        UI[Console UI]
        ProcReg[Process Registry]
        CmdRoute[Slash Command Router]
    end
    
    subgraph Agent_Layer ["Agent Layer (agent.py)"]
        Engineer[Assistant Agent / Engineer]
        Model[LLM Client]
    end

    subgraph Tool_Layer ["Tool System"]
        FS[Filesystem]
        Term[Terminal]
        Git[Git Tools]
        Search[Code Search]
    end

    User <--> UI
    UI <--> CmdRoute
    UI <--> Engineer
    Engineer <--> Model
    Engineer -- Tool Call --> Tool_Layer
    Tool_Layer -- Result --> Engineer
    Tool_Layer -- Tracking --> ProcReg
```

### Component Details

- **`main.py`**: The central orchestrator. Handles user input, slash commands, and streams agent responses to the Rich console.
- **`agent.py`**: Defines the `AssistantAgent`. Tools are wrapped to protect the LLM from internal state while providing strict type safety and schema compatibility.
- **`tools/`**: A modular toolset where each tool (Shell, File, Git) is independently testable and integrates with the security confirmation system.

## 📁 Project Structure

```
ai_coder/
├── .env                 # API keys & model configuration
├── main.py              # Application entry point
├── config.py            # Settings loader (dotenv)
├── core/
│   ├── agent.py         # Agent creation & Tool registration
│   └── context.py       # Input expansion (@file)
├── tools/
│   ├── filesystem.py    # Read/Write/Replace logic
│   ├── terminal.py      # Shell execution (Timeout & BG)
│   ├── search.py        # File & content discovery
│   └── git_tools.py     # Version control integration
└── ui/
    ├── console.py       # Rich panel themed output
    ├── prompt.py        # Autocomplete input loop
    └── commands.py      # Slash command handlers
```

## 🚀 Setup Guide

### Prerequisites
- **Python**: 3.8+
- **Conda**: Miniconda or Anaconda recommended.

### 1. Environment Creation
```bash
# Create and activate environment
conda create -n autogen_env python=3.10 -y
conda activate autogen_env

# Install dependencies
pip install autogen-agentchat autogen-ext[openai] rich prompt-toolkit python-dotenv
```

### 2. Configuration
Create a `.env` file in the `ai_coder/` directory:
```env
MODEL_NAME=mistralai/devstral-2512:free  # Or your preferred model
API_KEY=your_api_key_here
BASE_URL=https://openrouter.ai/api/v1   # Or OpenAI/local endpoint
WORK_DIR=coding                          # Target directory for AI work
```

### 3. Running
```bash
# From the project root
python -m ai_coder.main
```

## 📖 User Guide

### Common Workflow
1. **Request**: `User > Create a README for @main.py`
2. **Review**: The agent will describe its plan.
3. **Approve**: Press `y` to execute a tool, `n` to skip, or `a` to auto-approve for the session.

### Slash Command Reference
| Command | Action |
|---------|--------|
| `/help` | List all available commands |
| `/auth` | View/Edit auto-approval states (shell/file) |
| `/ps`   | List currently running background processes |
| `/kill <pid>` | Stop a background process |
| `/status`, `/diff` | Quick Git operations |
| `/files` | Tree view of the working directory |

## 🔒 Security

- **HITL (Human-In-The-Loop)**: Sensitive operations require explicit permission.
- **Command Sanitization**: Dangerous commands are blocked at the tool level.
- **Path Isolation**: The agent is restricted to the `WORK_DIR`.
- **Timeouts**: Foreground commands have a 300s safety timeout to prevent hanging.

## 🛠️ Development

### Testing
```bash
python -m tests.verify_tools
python -m tests.verify_process_mgmt
```

---
Built with 🦾 using **Autogen AgentChat**.
