import os
from dataclasses import dataclass
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load .env file from the package directory
current_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(current_dir, ".env")
load_dotenv(env_path)

@dataclass
class AppConfig:
    model: str
    api_key: str
    base_url: Optional[str]
    model_info: Dict[str, Any]
    work_dir: str = "coding"

def load_config() -> Optional[AppConfig]:
    try:
        model = os.getenv("MODEL_NAME")
        api_key = os.getenv("API_KEY")
        base_url = os.getenv("BASE_URL")
        work_dir = os.getenv("WORK_DIR", "coding")

        if not model or not api_key:
            print("Error: MODEL_NAME or API_KEY not found in .env")
            return None

        return AppConfig(
            model=model,
            api_key=api_key,
            base_url=base_url,
            work_dir=work_dir,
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
