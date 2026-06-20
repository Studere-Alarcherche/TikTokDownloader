from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentCandidate:
    agent_id: str
    display_name: str
    executable_path: str
    detected_status: str


_DEFAULT_EXECUTABLES = {
    "codex": ("codex", "Codex CLI"),
    "claude": ("claude", "Claude Code"),
    "opencode": ("opencode", "OpenCode"),
    "gemini": ("gemini", "Gemini CLI"),
    "qwen": ("qwen", "Qwen Code"),
}


def detect_agents(*, path_env: str) -> list[AgentCandidate]:
    found: list[AgentCandidate] = []
    seen: set[str] = set()
    for directory in [Path(part) for part in path_env.split(":") if part]:
        for executable, (agent_id, display_name) in _DEFAULT_EXECUTABLES.items():
            candidate = directory / executable
            if agent_id in seen or not candidate.exists() or not candidate.is_file():
                continue
            if not _is_executable(candidate):
                continue
            found.append(
                AgentCandidate(
                    agent_id=agent_id,
                    display_name=display_name,
                    executable_path=str(candidate),
                    detected_status="installed",
                )
            )
            seen.add(agent_id)
    return found


def _is_executable(path: Path) -> bool:
    return bool(path.stat().st_mode & 0o111)
