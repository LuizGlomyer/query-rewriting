
#!/usr/bin/env python3
"""Prepare the SciFact corpus and build a Pyserini BM25 index."""

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone

from config import (
    CORPUS_PATH,
    INDEX_THREADS,
    INDEX_DIR,
    INDEX_MANIFEST_PATH,
    PROJECT_ROOT,
    PYSERINI_CORPUS_DIR,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a BM25 index for the SciFact corpus using Pyserini."
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=INDEX_THREADS,
        help=(
            "Number of indexing threads "
            f"(default: {INDEX_THREADS})."
        ),
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite an existing index."
    )

    return parser.parse_args()


def prepare_corpus() -> dict[str, int | str]:
    if not CORPUS_PATH.is_file():
        raise FileNotFoundError(
            f"SciFact corpus not found: {CORPUS_PATH}"
        )

    PYSERINI_CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    output_path = PYSERINI_CORPUS_DIR / "corpus.jsonl"

    total_documents = 0
    indexed_documents = 0
    skipped_documents = 0
    document_ids = set()

    with CORPUS_PATH.open(encoding="utf-8") as source, output_path.open(
        "w", encoding="utf-8"
    ) as destination:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue

            try:
                document = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {CORPUS_PATH}, line {line_number}"
                ) from exc

            if not isinstance(document, dict):
                raise ValueError(
                    f"Expected a JSON object in {CORPUS_PATH}, "
                    f"line {line_number}"
                )

            total_documents += 1

            document_id = document.get("_id")
            title = document.get("title")
            text = document.get("text")

            if not isinstance(document_id, str) or not document_id.strip():
                raise ValueError(
                    f"Missing or invalid document ID at line {line_number}."
                )

            if document_id in document_ids:
                raise ValueError(
                    f"Duplicate document ID: {document_id}"
                )

            document_ids.add(document_id)

            if not isinstance(title, str) or not isinstance(text, str):
                skipped_documents += 1
                continue

            title = title.strip()
            text = text.strip()

            if not title and not text:
                skipped_documents += 1
                continue

            # Combine title and abstract into a single searchable field.
            contents = f"{title}\n{text}".strip()

            pyserini_document = {
                "id": document_id,
                "contents": contents,
            }

            destination.write(
                json.dumps(pyserini_document, ensure_ascii=False) + "\n"
            )

            indexed_documents += 1

    if indexed_documents == 0:
        raise ValueError("No valid documents available for indexing.")

    return {
        "total_documents": total_documents,
        "indexed_documents": indexed_documents,
        "skipped_documents": skipped_documents,
        "input_path": str(CORPUS_PATH.relative_to(PROJECT_ROOT)),
        "output_path": str(output_path.relative_to(PROJECT_ROOT)),
    }


def build_index(threads: int, overwrite: bool) -> None:
    if INDEX_DIR.exists():
        if not overwrite:
            raise FileExistsError(
                f"Index already exists: {INDEX_DIR}\n"
                "Use --overwrite to rebuild it."
            )

        print(f"Removing existing index: {INDEX_DIR}")
        shutil.rmtree(INDEX_DIR)

    INDEX_DIR.parent.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "pyserini.index.lucene",
        "--collection",
        "JsonCollection",
        "--input",
        str(PYSERINI_CORPUS_DIR),
        "--index",
        str(INDEX_DIR),
        "--generator",
        "DefaultLuceneDocumentGenerator",
        "--threads",
        str(threads),
        "--storePositions",
        "--storeDocvectors",
        "--storeRaw"
    ]

    print("\nStarting Pyserini indexing...")
    print(f"Index directory: {INDEX_DIR}")
    print(f"Threads: {threads}\n")

    subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        check=True
    )


def save_manifest(
    corpus_stats: dict[str, int | str],
    threads: int,
) -> None:
    manifest = {
        "dataset": "SciFact",
        "index_type": "BM25",
        "index_library": "Pyserini / Lucene",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": corpus_stats["input_path"],
        "converted_corpus": corpus_stats["output_path"],
        "index_path": str(INDEX_DIR.relative_to(PROJECT_ROOT)),
        "documents": {
            "total": corpus_stats["total_documents"],
            "indexed": corpus_stats["indexed_documents"],
            "skipped": corpus_stats["skipped_documents"]
        },
        "configuration": {
            "collection": "JsonCollection",
            "generator": "DefaultLuceneDocumentGenerator",
            "threads": threads,
            "store_positions": True,
            "store_docvectors": True,
            "store_raw": True,
        },
    }

    INDEX_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"\nManifest saved: {INDEX_MANIFEST_PATH}")


def main() -> None:
    args = parse_args()

    if args.threads < 1:
        raise ValueError("--threads must be greater than zero.")

    print("=" * 60)
    print("SciFact BM25 Index Builder")
    print("=" * 60)

    print(f"Corpus: {CORPUS_PATH}")
    print("\nPreparing corpus...")
    corpus_stats = prepare_corpus()

    print(f"Total documents: {corpus_stats['total_documents']}")
    print(f"Valid documents: {corpus_stats['indexed_documents']}")
    print(f"Skipped documents: {corpus_stats['skipped_documents']}")

    build_index(
        threads=args.threads,
        overwrite=args.overwrite
    )

    save_manifest(
        corpus_stats=corpus_stats,
        threads=args.threads
    )

    print("\n" + "=" * 60)
    print("Indexing completed successfully.")
    print(f"Index: {INDEX_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
