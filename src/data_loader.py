"""CSV 입력 계약 및 명시적 소자/바이어스 메타데이터."""
from dataclasses import dataclass
import csv
import io
import re
from pathlib import Path
import numpy as np

CANONICAL = ('Vgs_low', 'Id_low', 'Vgs_high', 'Id_high')
ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Metadata:
    length_um: float = .18
    vds_low: float = .05
    vds_high: float = 1.5
    voff: float = 0.
    von: float = 1.5

    def __post_init__(self):
        vals = [self.length_um, self.vds_low, self.vds_high, self.voff, self.von]
        if not np.isfinite(vals).all() or not (self.length_um > 0 and 0 < self.vds_low < self.vds_high and self.voff < self.von):
            raise ValueError('Require L > 0, 0 < Vds_low < Vds_high, Voff < Von, finite values.')

    @property
    def iref(self):
        return 1e-7 / self.length_um

@dataclass(frozen=True)
class Curve:
    v: np.ndarray
    i: np.ndarray

    def __post_init__(self):
        v, i = np.asarray(self.v, dtype=float), np.asarray(self.i, dtype=float)
        if v.ndim != 1 or v.shape != i.shape or len(v) < 3:
            raise ValueError('At least three paired points required.')
        if not np.isfinite(v).all() or not np.isfinite(i).all():
            raise ValueError('NaN or infinite sample.')
        if np.any(np.diff(v) <= 0):
            raise ValueError('Vgs must strictly increase; duplicates prohibited.')
        # Ch.3 균일 간격 차분만 지원; 비균일 간격은 명시적으로 거부.
        if not np.allclose(np.diff(v), np.diff(v)[0], rtol=1e-5, atol=1e-10):
            raise ValueError('Non-uniform Vgs grid is not supported.')
        v, i = v.copy(), i.copy()
        v.setflags(write=False); i.setflags(write=False)
        object.__setattr__(self, 'v', v); object.__setattr__(self, 'i', i)

@dataclass(frozen=True)
class TransferData:
    low: Curve
    high: Curve
    meta: Metadata
    label: str

    def __post_init__(self):
        for c in (self.low, self.high):
            if self.meta.voff < c.v[0]-1e-10 or self.meta.von > c.v[-1]+1e-10:
                raise ValueError('Requested Ion/Ioff bias outside measured range.')


def header_valid(header):
    if tuple(header) == CANONICAL:
        return True
    # SVisual 내보내기: 동일 tag의 gate X/drain Y를 한 쌍으로 확인.
    if len(header) != 4:
        return False
    tags = []
    for j in (0, 2):
        x = re.fullmatch(r'gate OuterVoltage\((.+)\) X', header[j])
        y = re.fullmatch(r'drain TotalCurrent\((.+)\) Y', header[j+1])
        if not x or not y or x.group(1) != y.group(1):
            return False
        tags.append(x.group(1))
    # low/high가 명시적으로 반대로 된 헤더는 거부. 그 외 순서는 입력 계약에 따름.
    return tags[0] != tags[1] and not re.search(r'(^|_)high(_|$)', tags[0], re.I) and not re.search(r'(^|_)low(_|$)', tags[1], re.I)


def load_csv(source, meta=Metadata(), label='Uploaded CSV'):
    """Path 또는 bytes; 4열 순서 low Vgs/Id, high Vgs/Id (V, A/um)."""
    raw = source if isinstance(source, bytes) else Path(source).read_bytes()
    try:
        rows = [r for r in csv.reader(io.StringIO(raw.decode('utf-8-sig')), strict=True) if r and not (len(r) == 1 and not r[0].strip())]
        if not rows or not header_valid([s.strip() for s in rows[0]]):
            raise ValueError('Unsupported header: expected canonical or paired SVisual columns (low first).')
        if any(len(r) != 4 for r in rows[1:]):
            raise ValueError('Every data row must contain four values.')
        a = np.array([[float(s) for s in r] for r in rows[1:]], dtype=float)
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid CSV encoding/format.') from exc
    if a.ndim != 2 or a.shape[1] != 4 or not np.isfinite(a).all():
        raise ValueError('Invalid numeric CSV.')
    if np.any(a[:, [1, 3]] < 0):
        raise ValueError('Raw NMOS input requires nonnegative signed drain current; no abs/clipping.')
    return TransferData(Curve(a[:, 0], a[:, 1]), Curve(a[:, 2], a[:, 3]), meta, label)
