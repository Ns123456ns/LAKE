from __future__ import annotations

from pathlib import Path


class PromptLibrary:
    def __init__(self, prompt_dir: Path | None = None) -> None:
        self._prompt_dir = prompt_dir or Path(__file__).parent
        self._cache: dict[str, str] = {}

    def load(self, name: str) -> str:
        if name not in self._cache:
            path = self._prompt_dir / name
            if not path.exists():
                raise FileNotFoundError(f"Missing prompt file: {path}")
            self._cache[name] = path.read_text(encoding="utf-8")
        return self._cache[name]

    def build_system_prompt(self, stage: str) -> str:
        stage_file = f"stage_{stage.lower()}.md"
        parts = [
            self.load("system_playbook.md"),
            self.load(stage_file),
            self.load("persona.md"),
            self.load("no_hallucination.md"),
        ]
        return "\n\n".join(parts)

