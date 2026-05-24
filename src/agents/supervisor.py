from src.config import PRODUCTION, LLM_MODEL, ANTHROPIC_API_KEY, GROQ_API_KEY
from src.graph.state import AnalysisState


def _call_llm(prompt: str) -> str:
    if PRODUCTION:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        msg = client.messages.create(
            model=LLM_MODEL,
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text
    else:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.1,
        )
        return resp.choices[0].message.content


def supervisor_agent(state: AnalysisState) -> AnalysisState:
    ml_label = state.get("ml_label", "Unknown")
    ml_conf = (state.get("ml_confidence") or 0) * 100

    clinvar_entries = state.get("clinvar_entries") or []
    clinvar_sig = next(
        (e.get("clinical_significance", "") for e in clinvar_entries if "error" not in e and e.get("clinical_significance")),
        None,
    )

    if clinvar_sig:
        prompt = f"""Briefly evaluate the consistency of this DNA variant data:
- ML model prediction: {ml_label} (confidence {ml_conf:.0f}%)
- ClinVar status found: {clinvar_sig}

Are there any inconsistencies that clinical geneticists should note? Answer in 1-2 formal, professional English sentences.
Start your response with either the word CONSISTENT or ATTENTION REQUIRED."""

        try:
            note = _call_llm(prompt).strip()
        except Exception as exc:
            note = f"Supervisor validation not available: {exc}"
    else:
        note = "No ClinVar data available for cross-validation. Interpretation is based on model prediction and sequence analysis."

    state["supervisor_note"] = note
    state["next_agent"] = "report_synthesizer"
    return state
