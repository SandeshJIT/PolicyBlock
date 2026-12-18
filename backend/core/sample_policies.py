"""Sample policies: the synthetic policy texts in data/policies/, for the demo picker."""

from pathlib import Path

from pydantic import BaseModel

POLICIES_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"


class SamplePolicy(BaseModel):
    id: str  # the file name without .txt
    title: str  # the policy's "Subject:" line, or the id if it has none
    text: str


def load_sample_policies() -> list[SamplePolicy]:
    return [_load(path) for path in sorted(POLICIES_DIR.glob("*.txt"))]


def _load(path: Path) -> SamplePolicy:
    text = path.read_text()
    subject_lines = [line for line in text.splitlines() if line.startswith("Subject:")]
    title = subject_lines[0].removeprefix("Subject:").strip() if subject_lines else path.stem
    return SamplePolicy(id=path.stem, title=title, text=text)
