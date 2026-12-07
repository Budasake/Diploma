"""
Measure how well search finds the right page (for the thesis evaluation).

    uv run python -m app.scripts.eval_retrieval --course 6

For each question in eval/retrieval_gold.json it runs the same search the answer
router uses and checks whether a correct page is among the passages the LLM would
get (hit@k). It also reports MRR: 1/rank of the first correct passage (1.0 = first).
"""

import argparse
import json
from pathlib import Path

from app.ai.retrieval import embed_query, search_chunks, search_hybrid
from app.core.config import get_settings
from app.core.db import SessionLocal

GOLD = Path(__file__).resolve().parents[2] / "eval" / "retrieval_gold.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--course", type=int, required=True)
    parser.add_argument("--k", type=int, default=get_settings().retrieval_top_k)
    parser.add_argument("--mode", choices=["vector", "hybrid"], default="hybrid")
    parser.add_argument("--alpha", type=float, default=None, help="hybrid: weight of meaning")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    questions = json.loads(GOLD.read_text(encoding="utf-8"))["questions"]
    hits, rr_total = 0, 0.0
    with SessionLocal() as db:
        for item in questions:
            vector = embed_query(item["q"])
            if args.mode == "vector":
                results = search_chunks(db, args.course, vector, limit=args.k, include_hidden=True)
            else:
                results = search_hybrid(
                    db,
                    args.course,
                    item["q"],
                    vector,
                    limit=args.k,
                    alpha=args.alpha,
                    include_hidden=True,  # measure search, not what is published
                ).hits
            rank = next(
                (
                    i
                    for i, r in enumerate(results, start=1)
                    if r.filename.startswith(item["file"]) and r.chunk.page in item["pages"]
                ),
                None,
            )
            hits += rank is not None
            rr_total += 1 / rank if rank else 0
            mark = f"#{rank}" if rank else "MISS"
            print(f"{mark:5} {item['q']}")
            if args.verbose or rank is None:
                for r in results:
                    kw = f" kw={r.keyword_score:.1f}" if r.keyword_score else ""
                    print(f"        {r.similarity:.2f}{kw} {r.filename[:30]} p{r.chunk.page}")
    n = len(questions)
    print(f"\n[{args.mode}] hit@{args.k}: {hits}/{n} = {hits / n:.0%}   MRR: {rr_total / n:.2f}")


if __name__ == "__main__":
    main()
