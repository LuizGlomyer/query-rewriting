# SciFact Dataset A

This folder contains scripts for creating **Dataset A**: a reproducible set of 50 synthetic search queries for SciFact scientific documents.

The pipeline downloads the SciFact collection, randomly selects documents, asks a local Ollama model to generate one query per document, and validates the final output for completeness and quality issues.

## Pipeline overview

Run the scripts in this order:

```text
1. 1_download_dataset.py
2. 2_select_documents.py
3. 3_generate_dataset_a.py
4. 4_validate_dataset_a.py
5. 5_build_index.py
6. 6_test_index_retrieval.py
```

Run all commands from the repository root.

Shared paths and experiment settings are defined in `scripts/scifact/config.py`. Change values such as `SEED`, `SAMPLE_SIZE`, `TEMPERATURE`, `TIMEOUT_SECONDS`, and `MAX_ATTEMPTS` there before running the pipeline.

## 1. Download the SciFact collection

```bash
python scripts/scifact/1_download_dataset.py
```

`1_download_dataset.py`:

- Downloads the BEIR SciFact archive to `collections/scifact/scifact.zip` if it is not already present.
- Extracts the archive under `collections/scifact/raw/`.
- Expects the corpus at `collections/scifact/raw/scifact/corpus.jsonl`.
- Rejects unsafe archive paths and checks the corpus's `_id`, `title`, and `text` fields.
- Reports the document count and the number of documents with empty text.

Extraction does not overwrite an existing extracted corpus. Download and extraction can therefore be rerun safely. Reuse of the ZIP is also allowed through the existing-file check.

## 2. Select documents for Dataset A

```bash
python scripts/scifact/2_select_documents.py
```

`2_select_documents.py`:

- Reads `collections/scifact/raw/scifact/corpus.jsonl`.
- Keeps documents with a present `_id`, non-empty title, and non-empty text.
- Rejects duplicate document IDs.
- Randomly selects up to 50 documents without replacement.
- Uses seed `42`, making the selection reproducible.

It creates:

- `collections/scifact/candidates/candidates.jsonl`: the selected source documents.
- `collections/scifact/candidates/candidates_manifest.json`: selection settings and counts.

Each input record has these fields:

```json
{
  "document_id": "...",
  "title": "...",
  "text": "..."
}
```

The script overwrites the input dataset and manifest whenever it runs. If the corpus contains fewer than 50 valid documents, it selects the full eligible set.

## 3. Generate synthetic queries

Before running the generator, Ollama must be available locally:

```bash
ollama serve
```

The model `qwen3.5:9b` must also be installed:

```bash
ollama pull qwen3.5:9b
```

Then run:

```bash
python scripts/scifact/3_generate_dataset_a.py
```

`3_generate_dataset_a.py`:

- Reads the selected documents from `candidates.jsonl`.
- Reads the instructions from `prompts/dataset_a_v1.txt`.
- Sends each title and abstract to Ollama's chat endpoint at `http://localhost:11434/api/chat`.
- Requests JSON output, disables thinking, and uses temperature `0.7` and seed `42`.
- Validates that the response contains a non-empty `query` string.
- Normalizes whitespace in the generated query.
- Appends successful and failed records to `dataset_a.jsonl`.
- Writes generation statistics to `dataset_a_manifest.json`.

A successful output record has this shape:

```json
{
  "query_id": "synthetic_<document_id>",
  "source_doc_id": "<document_id>",
  "query": "A generated search query",
  "generator": "qwen3.5:9b",
  "prompt_version": "v1",
  "status": "success"
}
```

Failures are appended as records with `status: "error"` and an error message. The generator makes up to three attempts per document, with 1-second and 2-second delays before retries.

The script supports resuming:

- Existing successful records are detected by `source_doc_id`.
- Successfully generated documents are skipped on later runs.
- Failed documents remain eligible for retry.
- A retry appends a new record rather than deleting historical records.

It creates or updates:

- `collections/scifact/dataset_a/dataset_a.jsonl`: append-only successful and failed generation records.
- `collections/scifact/dataset_a/dataset_a_manifest.json`: run settings and success/failure counts.

If generation is interrupted, rerunning the script will continue with documents that do not already have a successful record.

## 4. Validate Dataset A

```bash
python scripts/scifact/4_validate_dataset_a.py
```

`4_validate_dataset_a.py`:

- Reads the selected candidates and all generation records.
- Indexes input documents by `document_id`.
- Uses the most recent record for each source document, supporting retries after failures.
- Treats a latest record as successful only when `status` is `success`, `query` is a string, and the query is not empty.
- Detects input IDs that have no output and output IDs that do not correspond to an input.
- Checks for normalized duplicate queries.
- Checks whether a normalized query exactly matches its source document title.
- Calculates minimum, median, and maximum generated query lengths in words.
- Preserves the original input order in the human-review file.

It creates:

- `collections/scifact/dataset_a/dataset_a_validation_report.json`: machine-readable validation results.
- `collections/scifact/dataset_a/dataset_a_review.jsonl`: one record per successful query, linked to its source title and text.

A review record has this shape:

```json
{
  "query_id": "synthetic_<document_id>",
  "source_doc_id": "<document_id>",
  "query": "A generated search query",
  "title": "Source document title",
  "text": "Source document text"
}
```

## 5. Build the SciFact BM25 index

```bash
python scripts/scifact/5_build_index.py
```

The index builder reads the full corpus from `collections/scifact/raw/scifact/corpus.jsonl`, converts it to Pyserini's JSONL format under `collections/scifact/pyserini_corpus/`, and builds the BM25 index under `collections/scifact/index/bm25/`. The manifest is written to `collections/scifact/index/bm25_manifest.json`. Use `--threads` to change the indexing thread count or `--overwrite` to replace an existing index.

`pyserini_corpus/` exists because the BEIR source corpus uses `_id`, `title`, and `text` fields, while Pyserini's `JsonCollection` expects each JSONL record to have an `id` and searchable `contents` field. The index builder creates this converted copy by combining each document's title and text. Pyserini reads that directory to build the Lucene index; the original corpus remains unchanged. The converted corpus can also be inspected or reused when rebuilding the index.

## 6. Test BM25 retrieval

```bash
python scripts/scifact/6_test_index_retrieval.py
```

`6_test_index_retrieval.py` runs a sample query against the configured BM25 index and prints the top 10 document IDs, scores, and content previews (up to 500 characters). Run `5_build_index.py` first to create the index.

## Generated files

After a complete run, the candidates directory should contain:

```text
collections/scifact/candidates/
├── candidates.jsonl
└── candidates_manifest.json
collections/scifact/dataset_a/
├── dataset_a.jsonl
├── dataset_a_manifest.json
├── dataset_a_validation_report.json
└── dataset_a_review.jsonl
```

The first two files describe the selected candidates. `dataset_a.jsonl` contains generation results. The final report and review file are derived validation artifacts.

## Important rerun behavior

- Rerunning `1_download_dataset.py` safely reuses the existing ZIP and corpus.
- Rerunning `2_select_documents.py` regenerates the same 50-document sample with seed `42`, overwriting the candidate dataset and its manifest.
- Rerunning `3_generate_dataset_a.py` skips document IDs that already have a successful query and retries only missing or failed IDs.
- Rerunning `4_validate_dataset_a.py` replaces the validation report and review file with the latest results.
- Run `5_build_index.py` to prepare the full raw SciFact corpus and build the Pyserini BM25 index. It refuses to overwrite an existing index unless `--overwrite` is supplied.

If document selection is rerun after successful generation, old IDs in `dataset_a/dataset_a.jsonl` are preserved. The validator will mark documents outside the new candidate set as unexpected IDs and skip them in the review file.
