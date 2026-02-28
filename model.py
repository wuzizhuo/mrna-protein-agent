import yaml
from typing import Any, Dict, Optional


def load_config(path: str = "config.yaml") -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def _get_scale(cfg: Dict[str, Any]) -> Dict[str, Any]:
    # 兼容 config.yaml 中的层级：scale.scale.{rom_t, mran_atom, mrna_velocity}
    return (cfg.get("scale") or {}).get("scale") or {}


class mrna:
    def __init__(self, rom_t: int, mran_atom: int, mrna_velocity: int):
        self.rom_t = rom_t
        self.mran_atom = mran_atom
        self.mrna_velocity = mrna_velocity

    @classmethod
    def from_config(cls, cfg: Optional[Dict[str, Any]] = None, path: str = "config.yaml") -> "mrna":
        if cfg is None:
            cfg = load_config(path)
        scale = _get_scale(cfg)
        return cls(
            rom_t=scale.get("rom_t", 0),
            mran_atom=scale.get("mran_atom", 0),
            mrna_velocity=scale.get("mrna_velocity", 0),
        )

    def __str__(self):
        return f"rom_t:{self.rom_t},mran_atom:{self.mran_atom},mrna_velocity:{self.mrna_velocity}"


class protein:
    def __init__(self, rom_t: int, mran_atom: int, mrna_velocity: int):
        self.rom_t = rom_t
        self.mran_atom = mran_atom
        self.mrna_velocity = mrna_velocity

    @classmethod
    def from_config(cls, cfg: Optional[Dict[str, Any]] = None, path: str = "config.yaml") -> "protein":
        if cfg is None:
            cfg = load_config(path)
        scale = _get_scale(cfg)
        return cls(
            rom_t=scale.get("rom_t", 0),
            mran_atom=scale.get("mran_atom", 0),
            mrna_velocity=scale.get("mrna_velocity", 0),
        )

    def __str__(self):
        return f"rom_t:{self.rom_t},mran_atom:{self.mran_atom},mrna_velocity:{self.mrna_velocity}"


class mrna_protein_extract:
    def __init__(self, cfg: Optional[Dict[str, Any]] = None, path: str = "config.yaml"):
        self.config = cfg or load_config(path)
        self.scale = _get_scale(self.config)
        self.mrna = mrna.from_config(self.config)
        self.protein = protein.from_config(self.config)
