from typing import TypedDict, List, Dict, Any, Optional
import os

from langgraph.graph import StateGraph, END

from mrna import download_mrna_by_accessions
from protein import download_protein_by_accessions
from analysis import analyze_all


class DownloadState(TypedDict, total=False):
    # Inputs
    mrna_accessions: List[str]
    protein_accessions: List[str]
    out_dir_mrna: str
    out_dir_protein: str
    use_llm: bool

    # Outputs
    mrna_records: List[Dict[str, Any]]
    protein_records: List[Dict[str, Any]]
    analysis: Dict[str, Any]


def node_plan(state: DownloadState) -> DownloadState:
    # Validate inputs and set defaults
    mrna_accs = state.get("mrna_accessions") or []
    protein_accs = state.get("protein_accessions") or []
    if not mrna_accs and not protein_accs:
        raise ValueError("请提供至少一个 mRNA 或 protein accession。")

    state.setdefault("out_dir_mrna", "data/mrna")
    state.setdefault("out_dir_protein", "data/protein")
    state.setdefault("use_llm", bool(os.getenv("OPENAI_API_KEY")))
    return state


def node_download_mrna(state: DownloadState) -> DownloadState:
    accs = state.get("mrna_accessions") or []
    if not accs:
        state["mrna_records"] = []
        return state

    api_key = os.getenv("NCBI_API_KEY")
    records = download_mrna_by_accessions(accs, out_dir=state["out_dir_mrna"], api_key=api_key)
    state["mrna_records"] = records
    return state


def node_download_protein(state: DownloadState) -> DownloadState:
    accs = state.get("protein_accessions") or []
    if not accs:
        state["protein_records"] = []
        return state

    api_key = os.getenv("NCBI_API_KEY")
    records = download_protein_by_accessions(accs, out_dir=state["out_dir_protein"], api_key=api_key)
    state["protein_records"] = records
    return state


def node_analyze(state: DownloadState) -> DownloadState:
    mrna_records = state.get("mrna_records", [])
    protein_records = state.get("protein_records", [])
    use_llm = state.get("use_llm", False)

    analysis = analyze_all(mrna_records, protein_records, use_llm=use_llm)
    state["analysis"] = analysis
    return state


def build_graph():
    graph = StateGraph(DownloadState)
    graph.add_node("plan", node_plan)
    graph.add_node("download_mrna", node_download_mrna)
    graph.add_node("download_protein", node_download_protein)
    graph.add_node("analyze", node_analyze)

    graph.set_entry_point("plan")
    graph.add_edge("plan", "download_mrna")
    graph.add_edge("download_mrna", "download_protein")
    graph.add_edge("download_protein", "analyze")
    graph.add_edge("analyze", END)

    return graph.compile()


def run_agent(
    mrna_accessions: Optional[List[str]] = None,
    protein_accessions: Optional[List[str]] = None,
    out_dir_mrna: str = "data/mrna",
    out_dir_protein: str = "data/protein",
    use_llm: Optional[bool] = None
) -> Dict[str, Any]:
    app = build_graph()
    state: DownloadState = {
        "mrna_accessions": mrna_accessions or [],
        "protein_accessions": protein_accessions or [],
        "out_dir_mrna": out_dir_mrna,
        "out_dir_protein": out_dir_protein,
    }
    if use_llm is not None:
        state["use_llm"] = use_llm

    final = app.invoke(state)
    return final


if __name__ == "__main__":
    # Example run
    final_state = run_agent(
        mrna_accessions=["NM_000546"],
        protein_accessions=["NP_000537"],
        use_llm=True,  # Requires OPENAI_API_KEY
    )
    print("Analysis:")
    print(final_state.get("analysis"))