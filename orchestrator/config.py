from pathlib import Path
import yaml


AGENT_HOME = Path("/workspace/private-ai-agent")
POLICIES_DIR = AGENT_HOME / "policies"


def load_yaml(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing config file: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return data or {}


def load_policy(name: str) -> dict:
    path = POLICIES_DIR / name
    return load_yaml(path)


def load_all_policies() -> dict:
    policies = {}

    for file in POLICIES_DIR.glob("*.yaml"):
        policies[file.stem] = load_yaml(file)

    return policies
