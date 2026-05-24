# Nidana — DNA Variant Pathogenicity Analyzer

End-to-end system for classifying the pathogenicity of DNA variants using a genomic language model and a multi-agent LLM pipeline.


---

## System Overview

Every human has millions of genetic variants compared to the reference genome. Manually classifying whether a variant is pathogenic or benign is time-consuming and requires deep expertise. This system automates that process.

**ML Component:** DNABERT-2 (117M parameters) fine-tuned on the ClinVar dataset. The model accepts two sequences (reference + alternative) and produces a binary prediction: **Benign** or **Pathogenic**.

**Multi-Agent Component:** A four-node LangGraph pipeline that analyzes sequences, searches clinical literature, validates consistency, and generates a structured clinical report.

```
Input: ALT Sequence (with mutation) + REF Sequence (reference) + mutation position
              |
        DNABERT-2 Encoder
          /           \
    mean_pool(alt)  mean_pool(ref)
          \           /
    concat[alt || ref || (alt-ref)]  ← 2304-dim
              |
    Classification Head → Benign / Pathogenic + confidence
              |
        LangGraph Pipeline
          ├── Sequence Analyst   — GC content, regulatory motifs, genomic location
          ├── Literature Agent   — query ClinVar and PubMed (NCBI E-utilities)
          ├── Supervisor Agent   — validate consistency of ML vs ClinVar via LLM
          └── Report Synthesizer — clinical report in English via LLM
               |
Output: Structured Clinical Report
```

---

## Technology Stack

| Component               | Technology                                           |
| ---------------------- | --------------------------------------------------- |
| Genomic Language Model | DNABERT-2 (`zhihan1996/DNABERT-2-117M`)             |
| ML Framework           | PyTorch + HuggingFace Transformers                  |
| Agent Framework        | LangGraph                                           |
| LLM (development)      | Groq API (`llama-3.3-70b-versatile`)                |
| LLM (production)       | Anthropic Claude API (`claude-sonnet-4-6`)          |
| Web Search             | Tavily Search API (latest clinical literature)      |
| Backend API            | FastAPI                                             |
| Frontend               | Next.js 14 App Router + shadcn/ui                   |
| PDF Export             | jsPDF (2015 ACMG/AMP standards)                       |
| Dataset                | InstaDeepAI/genomics-long-range-benchmark (ClinVar) |

---

## Prerequisites

- Python 3.10+
- Node.js 18+
- API key [Groq](https://console.groq.com) (free) or Anthropic (paid)
- GPU with at least 8 GB VRAM for training (not required for mock mode)

---

## Installation

### 1. Set up Python environment

```bash
conda create -n nidana python=3.10
conda activate nidana
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
copy .env.example .env
```

Edit `.env`:

```env
PRODUCTION=false        # false → Groq | true → Anthropic Claude
GROQ_API_KEY=gsk_...    # required if PRODUCTION=false
# ANTHROPIC_API_KEY=sk-ant-...  # required if PRODUCTION=true
TAVILY_API_KEY=tvly-... # optional — enables web search in the Literature tab

MOCK_ML=true            # true → skip model, use deterministic predictions (for dev)
```

### 3. Install frontend dependencies

```bash
cd web && npm install && cd ..
```

---

## Running the Application

### Windows — Quick Start

Two script options are available depending on how Python is installed:

| Script             | When to use                                                     |
| ------------------ | ----------------------------------------------------------------- |
| `start_novenv.bat` | Python is already in the global PATH (conda, system Python, pyenv) |
| `start.bat`        | Using a virtual environment (`venv/`) inside the project folder  |

```bat
# If Python is in the global PATH (conda, system install, etc.)
start_novenv.bat

# If using venv in the project folder
start.bat
```

Both scripts open two terminals: the API server (port 8000) and the web server (port 3000).

### Manual

> **Important — PYTHONPATH:** uvicorn uses `multiprocessing.spawn` on Windows for `--reload` mode, which starts a new subprocess without inheriting the working directory. Without `PYTHONPATH`, the subprocess cannot find the `api` module and will crash with `ModuleNotFoundError: No module named 'api'`. Always set `PYTHONPATH` before running uvicorn manually.

```bat
# Terminal 1 — API server (from the Nidana/ folder)
set PYTHONPATH=%CD%
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Web server
cd web && npm run dev
```

Access:

- **Web:** http://localhost:3000
- **API Docs (Swagger):** http://localhost:8000/docs

---

## Web Usage

The input form requires two sequences:

| Field             | Description                                                                |
| ----------------- | ------------------------------------------------------------------------ |
| **ALT Sequence**   | DNA sequence _with_ the mutation (from the dataset's `alt_forward_sequence` column)  |
| **REF Sequence**   | Reference DNA sequence _without_ the mutation (from the `ref_forward_sequence` column) |
| **Mutation Position** | Mutation position index in the ALT sequence (0-indexed)                          |
| **Gene Name**      | Optional, e.g., `BRCA1`, `TP53`                                        |

Click **"Load BRCA1 Example"** to automatically populate the form with a sample sequence pair.

---

## Model Training

It is recommended to download the pre-trained model.

### Option 1: Download Trained Model (Recommended)

```bash
https://drive.google.com/drive/folders/1ei9ulpXymL507Ht-ztsdrcRFIlUGxKV5?usp=sharing
```

### Option 2: Kaggle

```bash
# From the project root folder:
# Output: notebooks/fine-tune-notebook.ipynb
```

1. Upload `notebooks/fine-tune-notebook.ipynb` to [kaggle.com/code](https://kaggle.com/code)
2. Enable GPU: **Settings > Accelerator > GPU T4 x2 or P100**
3. Run all cells (**Run All**)
4. Download the model from the **Output** tab

Output files in Kaggle:

```
/kaggle/working/models/
├── dnabert2_finetuned.pt      ← this is used by the system
├── dnabert2_encoder_hf/       ← HuggingFace format encoder
├── metrics.json               ← accuracy, F1, AUC-ROC
├── training_config.json       ← full configuration + methodology
├── learning_curve.png
├── confusion_matrix.png
└── class_distribution.png
```

5. Place `dnabert2_finetuned.pt` in the `models/` folder (project root)
6. Set `MOCK_ML=false` in `.env`
7. Restart the API server

### Option 3: Local Training (GPU required)

```bash
python scripts/train.py
```

### Model Evaluation

```bash
python scripts/evaluate.py
# Output: results/metrics/eval_metrics.json + confusion_matrix.png
```

---

## Tavily Web Search

If `TAVILY_API_KEY` is configured in `.env`, the system will automatically search the web for the latest clinical literature for each analysis. Results appear in the **Literature** tab under "Web Search (Tavily)" and are also used by the LLM when synthesizing the clinical report.

Prioritized domains: `ncbi.nlm.nih.gov`, `omim.org`, `gnomad.broadinstitute.org`, `nature.com`, `nejm.org`, `jamanetwork.com`.

Register for an API key at [app.tavily.com](https://app.tavily.com) (free plan available).

---

## Exporting Clinical Report to PDF

An **Export PDF** button is available on the Clinical Report tab. The PDF is generated directly in the browser (without uploading to the server) using `jsPDF`.

**The format follows the 2015 ACMG/AMP standards** — _Standards and Guidelines for the Interpretation of Sequence Variants_ (Richards et al., Genetics in Medicine, 2015. doi:10.1038/gim.2015.30):

| Section                    | Content                                     |
| ------------------------- | ------------------------------------------ |
| Specimen Information      | Target gene, mutation position, analysis method |
| Pathogenicity Classification | DNABERT-2 label, confidence, probabilities  |
| Sequence Analysis          | GC content, mutation type, regulatory motifs  |
| ClinVar Evidence          | Clinical significance and entries from NCBI    |
| PubMed References          | Relevant literature abstracts                  |
| Web Literature             | Tavily search results (if available)        |
| Clinical Interpretation   | LLM-synthesized narrative report           |
| Disclaimer                | Non-clinical use warning                   |

---

## Terminal Demo

```bash
python scripts/run_pipeline.py
# Output: results/reports/variant_report.txt
```

---

## API Reference

### POST `/api/analyze`

**Request:**

```json
{
  "dna_sequence": "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAG...",
  "ref_sequence": "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTGATGCTATGCAG...",
  "mutation_position": 45,
  "gene_name": "BRCA1"
}
```

`dna_sequence` = alt sequence (with mutation), `ref_sequence` = reference sequence (without mutation).

**Response:**

```json
{
  "gene_name": "BRCA1",
  "mutation_position": 45,
  "ml_prediction": {
    "label": "Pathogenic",
    "confidence": 0.87,
    "probabilities": { "Benign": 0.13, "Pathogenic": 0.87 }
  },
  "sequence_analysis": {
    "gc_content": 0.42,
    "mutation_type": "missense_variant",
    "genomic_region": "exon",
    "nearby_motifs": ["Kozak_sequence"],
    "context_sequence": "GCGTTGAAGAAGTACAAAAT..."
  },
  "clinvar_entries": [...],
  "pubmed_refs": [...],
  "supervisor_note": "CONSISTENT. Model prediction aligns with ClinVar data...",
  "final_report": "## Executive Summary\n...",
  "errors": []
}
```

### GET `/api/status`

```json
{
  "production_mode": false,
  "llm_provider": "groq",
  "llm_model": "llama-3.3-70b-versatile",
  "mock_ml": true,
  "model_loaded": false
}
```

### GET `/api/health`

```json
{ "status": "ok" }
```

---

## Model Architecture

**Embedding Strategy (Feng et al., Nature Communications 2025):**

For an SNV (Single Nucleotide Variant) on a 512 bp sequence, a difference of only 1 nucleotide yields `alt_emb - ref_emb ≈ 0`. A model receiving only near-zero signals will collapse to the majority class. The concatenation strategy addresses this:

```
ref_forward_sequence → DNABERT-2 → mean_pool → ref_emb  [768]
alt_forward_sequence → DNABERT-2 → mean_pool → alt_emb  [768]
                                                    ↓
                    concat[alt_emb || ref_emb || (alt_emb - ref_emb)]  [2304]
                                                    ↓
                            Linear(2304 → 512) → ReLU → Dropout(0.1)
                                                    ↓
                                       Linear(512 → 2) → Benign / Pathogenic
```

**Training:**

- Phase 1 (1 epoch): Frozen encoder, only the classifier head is trained
- Phase 2 (5 epochs): Full fine-tuning of the entire model
- Loss: CrossEntropyLoss with class weights `[2.5, 1.0]` (Benign is prioritized)
- Optimizer: AdamW, lr=2e-5, weight_decay=0.01

---

## Dataset

**InstaDeepAI/genomics-long-range-benchmark** — `variant_effect_pathogenic_clinvar` task

|                 |                                                            |
| --------------- | ---------------------------------------------------------- |
| Source          | HuggingFace Hub                                            |
| Data origin     | ClinVar (NIH) + gnomAD v3.1.2                              |
| Genome assembly | GRCh38                                                     |
| Train split     | ~38,634 samples (chromosomes 1–7, 9–22, X, Y)              |
| Test split      | ~1,018 samples (chromosome 8)                              |
| Label           | `0` = Benign (gnomAD MAF > 5%), `1` = Pathogenic (ClinVar) |
| Input columns   | `ref_forward_sequence`, `alt_forward_sequence`             |
| Sequence length | 512 bp (default, configured during dataset loading)        |

---

## Code Structure

```
Nidana/
├── src/
│   ├── config.py                   ← single source of env vars and global constants
│   ├── data/
│   │   ├── dataset.py              ← DNAVariantDataset (PyTorch Dataset)
│   │   └── preprocessing.py        ← sequence preprocessing utilities
│   ├── models/
│   │   └── classifier.py           ← DNAVariantClassifier (DNABERT-2 + concat head)
│   ├── agents/
│   │   ├── sequence_analyst.py     ← GC content, motifs, genomic location
│   │   ├── literature.py           ← ClinVar + PubMed via NCBI E-utilities
│   │   ├── supervisor.py           ← LLM-based consistency validation
│   │   └── report_synthesizer.py   ← LLM-based clinical report generation
│   ├── graph/
│   │   ├── state.py                ← AnalysisState TypedDict
│   │   └── pipeline.py             ← LangGraph StateGraph
│   └── utils/
│       ├── clinvar_api.py          ← NCBI E-utilities wrapper
│       └── pubmed_api.py           ← PubMed API wrapper
├── api/
│   ├── main.py                     ← FastAPI app + ML inference
│   └── models.py                   ← Pydantic request/response schemas
├── scripts/
│   ├── train.py                    ← local training loop
│   ├── evaluate.py                 ← evaluation + confusion matrix
│   └── run_pipeline.py             ← terminal end-to-end demo
├── web/
│   ├── app/                        ← Next.js App Router
│   ├── components/
│   │   ├── ui/                     ← shadcn/ui components (manually written)
│   │   ├── sequence-input.tsx      ← ALT + REF sequence input form
│   │   ├── analysis-result.tsx     ← ML prediction card + confidence bar
│   │   ├── sequence-analysis-panel.tsx
│   │   ├── literature-panel.tsx
│   │   └── clinical-report.tsx
│   └── lib/
│       ├── api.ts                  ← typed fetch wrappers to FastAPI
│       └── utils.ts                ← cn() utility
├── .env.example
├── requirements.txt
├── start.bat             ← run with venv
└── start_novenv.bat      ← run without venv (Python in global PATH)
```

---

## References

1. Feng et al. (2025). Benchmarking DNA foundation models for genomic and genetic tasks. _Nature Communications_, 16, 10780. https://doi.org/10.1038/s41467-025-65823-8
2. Zhou et al. (2024). DNABERT-2: Efficient Foundation Model and Benchmark For Multi-Species Genome. _ICLR 2024_. https://arxiv.org/abs/2306.15006
3. Landrum et al. (2018). ClinVar: improving access to variant interpretations and supporting evidence. _Nucleic Acids Research_.

---

> Academic project for personal portfolio.
