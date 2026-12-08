#!/usr/bin/env python3
"""Run a sample SciFact search and display document previews."""

import json

from pyserini.search.lucene import LuceneSearcher

from config import INDEX_DIR

QUERY = "Does vitamin D supplementation reduce respiratory infections?"
RESULT_COUNT = 10
PREVIEW_CHARACTERS = 500


def main() -> None:
    print(f"Query: {QUERY}\n")
    searcher = LuceneSearcher(str(INDEX_DIR))
    searcher.set_bm25(k1=0.9, b=0.4)

    hits = searcher.search(QUERY, k=RESULT_COUNT)

    for rank, hit in enumerate(hits, start=1):
        indexed_document = searcher.doc(hit.docid)
        raw_document = indexed_document.raw() if indexed_document else None

        if raw_document:
            document = json.loads(raw_document)
            contents = document.get("contents", "")
        else:
            contents = "[Document contents unavailable in the index.]"

        preview = " ".join(contents.split())
        if len(preview) > PREVIEW_CHARACTERS:
            preview = preview[:PREVIEW_CHARACTERS].rstrip() + "..."

        print(f"{rank}. Document ID: {hit.docid} | Score: {hit.score:.4f}")
        print(f"   Preview: {preview}\n")


if __name__ == "__main__":
    main()