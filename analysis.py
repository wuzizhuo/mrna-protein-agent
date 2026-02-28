from typing import List, Dict, Any, Optional
import math
import os

try:
    from langchain_openai import ChatOpenAI
except Exception:
    ChatOpenAI = None


def gc_content(seq: str) -> float:
    if not seq:
        return 0.0
    g = seq.upper().count("G")
    c = seq.upper().count("C")
    return (g + c) / max(len(seq), 1)


def aa_composition(seq: str) -> Dict[str, float]:
    if not seq:
        return {}
    total = len(seq)
    comp = {}
    for aa in "ACDEFGHIKLMNPQRSTVWY":
        comp[aa] = seq.upper().count(aa) / total
    return comp


def analyze_mrna(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    analyses = []
    for r in records:
        seq = r.get("sequence", "")
        analyses.append({
            "accession": r.get("accession"),
            "length": len(seq),
            "gc_content": round(gc_content(seq), 4),
        })
    return analyses


def analyze_protein(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    analyses = []
    for r in records:
        seq = r.get("sequence", "")
        analyses.append({
            "accession": r.get("accession"),
            "length": len(seq),
            "aa_comp": {k: round(v, 4) for k, v in aa_composition(seq).items()},
        })
    return analyses


def llm_summarize(mrna_stats: List[Dict[str, Any]], protein_stats: List[Dict[str, Any]]) -> Optional[str]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or ChatOpenAI is None:
        return None

    model = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
    mrna_part = "\n".join([f"- {s['accession']}: length={s['length']}, GC={s['gc_content']}" for s in mrna_stats])
    prot_part = "\n".join([f"- {s['accession']}: length={s['length']}" for s in protein_stats])

    prompt = (
        "你是分子生物信息分析助手。基于以下统计结果总结要点、可能的功能提示、"
        "并给出后续分析建议（如结构域预测或比对）：\n"
        f"mRNA:\n{mrna_part}\n\n"
        f"Protein:\n{prot_part}\n"
    )
    resp = model.invoke(prompt)
    return resp.content if hasattr(resp, "content") else str(resp)


def analyze_all(
    mrna_records: List[Dict[str, Any]],
    protein_records: List[Dict[str, Any]],
    use_llm: bool = True
) -> Dict[str, Any]:
    mrna_stats = analyze_mrna(mrna_records)
    protein_stats = analyze_protein(protein_records)

    summary = None
    if use_llm:
        summary = llm_summarize(mrna_stats, protein_stats)

    return {
        "mrna": mrna_stats,
        "protein": protein_stats,
        "summary": summary,
    }