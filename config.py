import json
import os
from dataclasses import dataclass
from typing import Optional, Dict, Any

# Default path relative to project root (assuming run from root)
DEFAULT_CONFIG_PATH = "autogen_demo/OAI_CONFIG_LIST.json"

@dataclass
class AppConfig:
    model: str
    api_key: str
    base_url: Optional[str]
    model_info: Dict[str, Any]
    work_dir: str = "coding" # Add WORK_DIR here

def load_config(config_path: str = DEFAULT_CONFIG_PATH) -> Optional[AppConfig]:
    if not os.path.exists(config_path):
        return None

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config_list = json.load(f)
            
        # Priority logic: Mimo > Gemini > First available
        target_config = next((c for c in config_list if "mimo" in c.get("model", "").lower()), None)
        if not target_config:
            target_config = next((c for c in config_list if "gemini" in c.get("model", "").lower()), None)
        if not target_config and config_list:
            target_config = config_list[0]
            
        if not target_config:
            return None

        return AppConfig(
            model=target_config.get("model"),
            api_key=target_config.get("api_key"),
            base_url=target_config.get("base_url"),
            model_info={
                "vision": False,
                "function_calling": True,
                "json_output": False,
                "family": "unknown",
                "structured_output": False
            }
        )
    except Exception as e:
        print(f"Error loading config: {e}")
        return None
