"""Local Ollama integration for evidence-grounded banking explanations.

This module sends only calculated aggregate metrics, not customer records.
Requires Ollama running locally at http://localhost:11434.
"""
from __future__ import annotations
from pathlib import Path
import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "llama3.2:3b"

SYSTEM_PROMPT = """You are a cautious banking analytics assistant for a synthetic training project.
Answer using ONLY the supplied aggregate data. Never invent figures, branches,
trends or causes. If the data is insufficient, say exactly what is missing.
Treat outstanding amounts as unpaid amounts from sampled EMI records, NOT
contractual outstanding principal. Rule-based risk flags are NOT default predictions.
Give a direct answer, supporting figures, and a brief limitation where relevant.
Do not request or expose individual customer information.
"""


def _clean_json(value):
    """Convert NumPy scalars and non-finite numbers into JSON-safe values."""
    if isinstance(value, dict):
        return {str(k): _clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean_json(v) for v in value]
    if hasattr(value, "item"):
        return _clean_json(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def build_evidence(
    kpis: dict,
    category_df=None,
    branch_df=None,
    monthly_df=None,
    warnings: list[str] | None = None,
    max_rows: int = 50,
) -> dict:
    """Package calculated summaries, limiting rows to avoid oversized prompts."""
    evidence: dict = {
        "kpis": _clean_json(kpis),
        "definitions": {
            "outstanding": "Unpaid balance from sampled EMI records, not remaining principal",
            "high_risk": "Loan with at least one currently unpaid EMI over 30 days late",
            "overdue_percentage_denominator": "Distinct loans represented in repayment history",
        },
    }
    if warnings:
        evidence["data_warnings"] = list(warnings)

    for name, frame in (
        ("loan_categories", category_df),
        ("branches", branch_df),
        ("monthly_repayments", monthly_df),
    ):
        if frame is not None:
            total_rows = len(frame)
            records = (
                frame.head(max_rows)
                .astype(object)
                .where(frame.notna(), None)
                .to_dict("records")
            )
            evidence[name] = {
                "total_rows": int(total_rows),
                "included_rows": len(records),
                "rows": _clean_json(records),
            }
    return evidence


# ============================================================
# LOAD AI PROMPT TEMPLATES
# ============================================================

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(prompt_name: str) -> str:
    """
    Load an AI prompt template from the prompts folder.
    """

    allowed_prompts = {
        "executive_summary",
        "management_qa",
        "recommendations",
    }

    if prompt_name not in allowed_prompts:
        raise ValueError(
            f"Unsupported prompt template: {prompt_name}"
        )

    prompt_path = PROMPTS_DIR / f"{prompt_name}.txt"

    if not prompt_path.is_file():
        raise FileNotFoundError(
            f"Prompt file not found: {prompt_path}"
        )

    return prompt_path.read_text(encoding="utf-8")


def ask_ai(
    question: str,
    evidence: dict,
    model: str = DEFAULT_MODEL,
    timeout: int = 90,
    prompt_name: str = "management_qa",
) -> str:
    """Answer a management question from aggregate evidence using local Ollama."""
    question = question.strip()
    if not question:
        raise ValueError("Enter a management question first.")
    if len(question) > 1500:
        raise ValueError("Question is too long (maximum 1500 characters).")
    if not evidence or not evidence.get("kpis"):
        raise ValueError("Validated financial KPI evidence is required.")


    selected_prompt = load_prompt(prompt_name)
    combined_system_prompt = (
        SYSTEM_PROMPT
        + "\n\n"
        + selected_prompt
    )

    payload = {
        "model": model,
        "stream": False,
        "options": {"temperature": 0.1},
        "messages": [
            {"role": "system", "content": combined_system_prompt},
            {
                "role": "user",
                "content": (
                    "Aggregate evidence (JSON):\n"
                    + json.dumps(_clean_json(evidence), ensure_ascii=False, default=str)
                    + "\n\nQuestion: "
                    + question
                ),
            },
        ],
    }
    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")[:350]
        raise RuntimeError(
            f"Ollama HTTP {exc.code}: {details}. Check model name and installation."
        ) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(
            "Cannot reach Ollama. Start Ollama locally and check the model is installed."
        ) from exc

    answer = result.get("message", {}).get("content", "").strip()
    if not answer:
        raise RuntimeError("Ollama returned an empty response.")
    return answer


def generate_executive_summary(
    evidence: dict,
    model: str = DEFAULT_MODEL
) -> str:

    return ask_ai(
        question=(
            "Generate a concise executive financial summary "
            "using the supplied banking evidence."
        ),
        evidence=evidence,
        model=model,
        prompt_name="executive_summary",
    )