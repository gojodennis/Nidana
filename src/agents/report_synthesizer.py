from src.config import PRODUCTION, LLM_MODEL, ANTHROPIC_API_KEY, GROQ_API_KEY
from src.graph.state import AnalysisState


def _call_llm(prompt: str) -> str:
    if PRODUCTION:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        msg = client.messages.create(
            model=LLM_MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text
    else:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
            temperature=0.3,
        )
        return resp.choices[0].message.content


def report_synthesizer_agent(state: AnalysisState) -> AnalysisState:
    seq = state["dna_sequence"]
    seq_display = seq[:80] + "..." if len(seq) > 80 else seq

    seq_analysis = state.get("sequence_analysis") or {}
    clinvar = state.get("clinvar_entries") or []
    pubmed = state.get("pubmed_refs") or []
    tavily = state.get("tavily_results") or []
    probs = state.get("ml_probabilities") or {}
    supervisor_note = state.get("supervisor_note", "")

    clinvar_summary = "\n".join(
        f"- {e.get('title', 'N/A')} | Significance: {e.get('clinical_significance', 'N/A')}"
        for e in clinvar
        if "error" not in e
    ) or "No relevant ClinVar entries found."

    pubmed_summary = ""
    for ref in pubmed:
        if "error" not in ref:
            text = ref.get("abstracts_text", "")
            pubmed_summary = text[:1000] if text else ""
            break
    if not pubmed_summary:
        pubmed_summary = "No PubMed references found."

    tavily_summary = "\n".join(
        f"- [{r.get('title', 'N/A')}]({r.get('url', '')}): {r.get('content', '')[:200]}"
        for r in tavily
        if "error" not in r
    ) or "No web search results."

    motifs = ", ".join(seq_analysis.get("nearby_motifs") or []) or "None detected"

    prompt = f"""You are a clinical genomic assistant helping geneticists and researchers interpret DNA variants.
Write a formal, highly professional, informative, and clinical-grade variant analysis report in English.
Avoid long hyphens (em dashes). Write naturally and avoid AI-sounding boilerplate phrases.

=== VARIANT DATA ===
Gene: {state.get("gene_name") or "Unknown"}
Mutation Position: {state["mutation_position"]}
DNA Sequence (excerpt): {seq_display}

=== DNABERT-2 CLASSIFICATION ===
Predicted Label: {state.get("ml_label") or "N/A"}
Confidence: {(state.get("ml_confidence") or 0) * 100:.1f}%
Probabilities: Benign={probs.get("Benign", 0):.3f} | Pathogenic={probs.get("Pathogenic", 0):.3f}

=== SEQUENCE ANALYSIS ===
GC Content: {seq_analysis.get("gc_content", "N/A")}
Mutation Type: {seq_analysis.get("mutation_type", "N/A")}
Genomic Location (estimated): {seq_analysis.get("genomic_region", "N/A")}
Detected Regulatory Motifs: {motifs}

=== CLINVAR DATA ===
{clinvar_summary}

=== PUBMED REFERENCES ===
{pubmed_summary[:500]}

=== WEB LITERATURE (TAVILY SEARCH) ===
{tavily_summary}

=== SUPERVISOR NOTE ===
{supervisor_note or "No supervisor notes."}

Write the report using the following standard sections:

## Executive Summary
## Pathogenicity Classification
## Biological Analysis
## Literature Evidence
## Clinical Interpretation
## Recommendations
"""

    try:
        report_text = _call_llm(prompt)
    except Exception as exc:
        report_text = f"Failed to generate automated report: {exc}"

    state["final_report"] = report_text
    state["next_agent"] = "END"
    return state
