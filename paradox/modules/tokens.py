"""TokenZero accounting: what PARADOX contributed to context, cache efficiency, files avoided.
All token figures are ESTIMATES (chars/4) of PARADOX output; host-model usage is not visible here."""
from ..engine.core import result

CAP = "tokens"
CACHEABLE = False


def stats(ctx):
    r = ctx.store.q("select count(*), coalesce(sum(cache_hit),0), coalesce(sum(est_tokens),0), coalesce(sum(raw_tokens),0), "
                    "coalesce(sum(files_total),0), coalesce(sum(files_reparsed),0), coalesce(sum(duration),0) from runs")[0]
    src_bytes = ctx.store.q("select coalesce(sum(size),0) from files where lang is not null")[0][0]
    return {"runs": r[0], "cache_hits": r[1], "cache_misses": r[0] - r[1],
            "cache_hit_rate": f"{100 * r[1] / r[0]:.1f}%" if r[0] else "Not Measured",
            "est_tokens_emitted": r[2], "est_tokens_before_compression": r[3],
            "est_tokens_saved_by_compression": max(0, r[3] - r[2]),
            "files_seen": r[4], "files_reparsed": r[5], "files_reused_from_index": r[4] - r[5],
            "est_tokens_full_source_once": src_bytes // 4,
            "total_duration_s": round(r[6], 2), "host_model_tokens": "Not Measured (not exposed to local tools)"}


def run(ctx, **_):
    s = stats(ctx)
    return result(CAP, "verified", f"{s['runs']} runs, cache hit rate {s['cache_hit_rate']}, ~{s['est_tokens_emitted']} est. tokens emitted "
                  f"vs ~{s['est_tokens_full_source_once']} to read all source once.", **s)
