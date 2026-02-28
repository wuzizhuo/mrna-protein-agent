import argparse
import json
from agent_graph import run_agent

def main():
    parser = argparse.ArgumentParser(description="Run mRNA & Protein download + analysis agent")
    parser.add_argument("--mrna", nargs="*", default=[], help="mRNA accessions (space-separated)")
    parser.add_argument("--protein", nargs="*", default=[], help="Protein accessions (space-separated)")
    parser.add_argument("--use-llm", action="store_true", help="Enable LLM-based summary if OPENAI_API_KEY is set")
    args = parser.parse_args()

    final = run_agent(
        mrna_accessions=args.mrna,
        protein_accessions=args.protein,
        use_llm=args.use_llm
    )
    print(json.dumps(final.get("analysis", {}), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()