"""Shared SciFact pipeline settings and paths."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCIFACT_DIR = PROJECT_ROOT / "collections" / "scifact"

ZIP_PATH = SCIFACT_DIR / "scifact.zip"
RAW_DIR = SCIFACT_DIR / "raw"
CORPUS_PATH = RAW_DIR / "scifact" / "corpus.jsonl"

CANDIDATES_DIR = SCIFACT_DIR / "candidates"
CANDIDATES_PATH = CANDIDATES_DIR / "candidates.jsonl"
CANDIDATES_MANIFEST_PATH = CANDIDATES_DIR / "candidates_manifest.json"

PYSERINI_CORPUS_DIR = SCIFACT_DIR / "pyserini_corpus"
INDEX_DIR = SCIFACT_DIR / "index" / "bm25"
INDEX_MANIFEST_PATH = SCIFACT_DIR / "index" / "bm25_manifest.json"

DATASET_A_DIR = SCIFACT_DIR / "dataset_a"
DATASET_A_PATH = DATASET_A_DIR / "dataset_a.jsonl"
DATASET_A_MANIFEST_PATH = DATASET_A_DIR / "dataset_a_manifest.json"
DATASET_A_VALIDATION_REPORT_PATH = (
    DATASET_A_DIR / "dataset_a_validation_report.json"
)
DATASET_A_REVIEW_PATH = DATASET_A_DIR / "dataset_a_review.jsonl"

PROMPT_PATH = PROJECT_ROOT / "prompts" / "dataset_a_v1.txt"

DATASET_URL = (
    "https://public.ukp.informatik.tu-darmstadt.de/"
    "thakur/BEIR/datasets/scifact.zip"
)
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"
PROMPT_VERSION = "v1"

SEED = 42
SAMPLE_SIZE = 50
TEMPERATURE = 0.7
TIMEOUT_SECONDS = 300
DOWNLOAD_TIMEOUT_SECONDS = 120
MAX_ATTEMPTS = 3
INDEX_THREADS = 4