import requests
from pathlib import Path
from typing import List, Dict, Optional

# ... existing code ...
def download_protein_by_accessions(
    accessions: List[str],
    out_dir: str = "data/protein",
    api_key: Optional[str] = None
) -> List[Dict]:
    """
    Download protein sequences from NCBI by accession IDs and save as FASTA.

    Returns a list of dicts: [{"accession": str, "path": str, "sequence": str}, ...]
    """
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    results = []
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    for acc in accessions:
        params = {
            "db": "protein",
            "id": acc,
            "rettype": "fasta",
            "retmode": "text",
        }
        if api_key:
            params["api_key"] = api_key

        resp = requests.get(base_url, params=params, timeout=30)
        resp.raise_for_status()
        fasta_text = resp.text

        out_path = Path(out_dir) / f"{acc}.fasta"
        out_path.write_text(fasta_text, encoding="utf-8")

        seq_lines = [line.strip() for line in fasta_text.splitlines() if line and not line.startswith(">")]
        sequence = "".join(seq_lines)

        results.append({"accession": acc, "path": str(out_path), "sequence": sequence})

    return results


if __name__ == "__main__":
    # Quick manual test: python protein.py
    test_accessions = ["NP_000537", "NP_000305"]
    api_key = None  # or os.getenv("NCBI_API_KEY")
    downloaded = download_protein_by_accessions(test_accessions, out_dir="data/protein", api_key=api_key)
    print(f"Downloaded {len(downloaded)} protein FASTA files to data/protein")
# ... existing code ...