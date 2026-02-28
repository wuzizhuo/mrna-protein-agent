from pathlib import Path
from typing import List, Dict, Any, Optional, Iterable, Tuple
import random

try:
    import torch
    from torch.utils.data import Dataset, DataLoader
except Exception:
    torch = None
    Dataset = object  # 类型兜底


def read_fasta(path: Path) -> Tuple[str, str]:
    """
    读取单条 FASTA（efetch 保存的一般是一条/文件）
    返回 (header, sequence)
    """
    text = path.read_text(encoding="utf-8")
    header = ""
    seq_lines: List[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            header = line[1:].strip()
        else:
            seq_lines.append(line)
    return header, "".join(seq_lines)


# 编码表：mRNA 使用 A/C/G/U(T)；Protein 使用 20 AA + X
NT_ALPHABET = {
    "A": 1, "C": 2, "G": 3, "U": 4, "T": 4, "N": 5
}
NT_PAD = 0
NT_UNK = 5

AA_ALPHABET = {
    "A": 1, "C": 2, "D": 3, "E": 4, "F": 5,
    "G": 6, "H": 7, "I": 8, "K": 9, "L": 10,
    "M": 11, "N": 12, "P": 13, "Q": 14, "R": 15,
    "S": 16, "T": 17, "V": 18, "W": 19, "Y": 20,
    "X": 21,  # unknown
}
AA_PAD = 0
AA_UNK = 21


def encode_sequence(seq: str, kind: str) -> List[int]:
    """
    将序列编码为整数列表。
    kind: 'mrna' 或 'protein'
    """
    seq = seq.upper()
    if kind == "mrna":
        table = NT_ALPHABET
        unk = NT_UNK
    elif kind == "protein":
        table = AA_ALPHABET
        unk = AA_UNK
    else:
        raise ValueError("kind 必须是 'mrna' 或 'protein'")

    return [table.get(ch, unk) for ch in seq]


class BaseSequenceDataset(Dataset):
    """
    通用序列数据集。每个样本是一个 dict:
      {
        "accession": 文件名去扩展名,
        "sequence": 原始序列（大写）,
        "tokens": 编码后的整数列表,
        "length": 序列长度
      }
    """
    def __init__(self, dir_path: str, kind: str):
        self.dir = Path(dir_path)
        if not self.dir.exists():
            raise FileNotFoundError(f"未找到目录: {dir_path}")
        self.kind = kind
        self.files = sorted([p for p in self.dir.glob("*.fasta") if p.is_file()])

    def __len__(self) -> int:
        return len(self.files)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        fp = self.files[idx]
        header, seq = read_fasta(fp)
        accession = fp.stem
        tokens = encode_sequence(seq, self.kind)
        return {
            "accession": accession,
            "sequence": seq,
            "tokens": tokens,
            "length": len(tokens),
            "path": str(fp),
            "header": header,
        }


class MRNADataset(BaseSequenceDataset):
    def __init__(self, dir_path: str = "data/mrna"):
        super().__init__(dir_path, kind="mrna")


class ProteinDataset(BaseSequenceDataset):
    def __init__(self, dir_path: str = "data/protein"):
        super().__init__(dir_path, kind="protein")


def python_batch_iter(dataset: BaseSequenceDataset, batch_size: int = 8, shuffle: bool = False) -> Iterable[List[Dict[str, Any]]]:
    """
    纯 Python 版本的批量迭代器（无需 torch）。
    返回每批样本列表（未做 padding）。
    """
    indices = list(range(len(dataset)))
    if shuffle:
        random.shuffle(indices)

    for i in range(0, len(indices), batch_size):
        batch_idx = indices[i:i + batch_size]
        yield [dataset[j] for j in batch_idx]


def collate_pad(batch: List[Dict[str, Any]], kind: str):
    """
    对 batch 做 padding。若 torch 可用，返回张量；否则返回 Python 列表。
    输出:
      - accessions: List[str]
      - lengths: torch.LongTensor 或 List[int]
      - tokens: torch.LongTensor(批次, 最大长度) 或 List[List[int]]
    """
    if kind == "mrna":
        pad_id = NT_PAD
    elif kind == "protein":
        pad_id = AA_PAD
    else:
        raise ValueError("kind 必须是 'mrna' 或 'protein'")

    lengths = [item["length"] for item in batch]
    max_len = max(lengths) if lengths else 0
    padded = []
    for item in batch:
        toks = item["tokens"]
        if len(toks) < max_len:
            toks = toks + [pad_id] * (max_len - len(toks))
        padded.append(toks)

    accessions = [item["accession"] for item in batch]

    if torch is not None:
        return {
            "accessions": accessions,
            "lengths": torch.tensor(lengths, dtype=torch.long),
            "tokens": torch.tensor(padded, dtype=torch.long),
        }
    else:
        return {
            "accessions": accessions,
            "lengths": lengths,
            "tokens": padded,
        }


def make_torch_dataloader(dataset: BaseSequenceDataset, batch_size: int = 8, shuffle: bool = True, num_workers: int = 0):
    """
    构建 PyTorch DataLoader（需要安装 torch）。
    """
    if torch is None:
        raise RuntimeError("当前环境未检测到 torch，请先安装 PyTorch 或使用 python_batch_iter。")

    kind = dataset.kind
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        collate_fn=lambda b: collate_pad(b, kind=kind),
    )