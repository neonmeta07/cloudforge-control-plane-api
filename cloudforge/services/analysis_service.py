from typing import Any

from cloudforge.analyzers.python_analyzer import analyze_python
from cloudforge.analyzers.javascript_analyzer import analyze_javascript
from cloudforge.config import MAX_SOURCE_LENGTH


class AnalysisError(ValueError):
    """Raised when an analysis request cannot be processed."""


def analyze_source(language: str, source: str) -> dict[str, Any]:
    """Select the correct AST analyzer and process source code safely."""

    if not source or not source.strip():
        raise AnalysisError("Source code cannot be empty.")

    if len(source) > MAX_SOURCE_LENGTH:
        raise AnalysisError(
            f"Source code exceeds the maximum length of {MAX_SOURCE_LENGTH} characters."
        )

    normalized_language = language.strip().lower()

    if normalized_language in {"python", "py"}:
        result = analyze_python(source)

    elif normalized_language in {"javascript", "js"}:
        result = analyze_javascript(source)

    else:
        raise AnalysisError(
            "Unsupported language. Supported languages: Python and JavaScript."
        )

    result["source_length"] = len(source)
    return result