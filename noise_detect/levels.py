import numpy as np
from .config import CALIB_OFFSET_DB, MAX_DB


def rms_dbfs(x: np.ndarray) -> float:
    """Niveau RMS en dBFS (0 dBFS = pleine échelle, valeurs négatives)."""
    x = np.asarray(x, dtype=np.float64)
    rms = np.sqrt(np.mean(x ** 2)) if x.size else 0.0
    return 20.0 * np.log10(max(rms, 1e-9))


def to_db(x: np.ndarray, offset: float = CALIB_OFFSET_DB) -> float:
    """Niveau estimé en dB, borné entre 0 et MAX_DB."""
    return float(min(max(rms_dbfs(x) + offset, 0.0), MAX_DB))
