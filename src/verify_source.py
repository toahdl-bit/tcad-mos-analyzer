"""Sentaurus 원본 데이터 독립 검증. 앱의 PLT 입력 기능이 아님."""
import hashlib
import re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'private'
CSV = 'A_BASE_IdVg.csv'
HASH = '07d4989a4a11632b877bc4d433ba822c20a6699e34066e25c18a4207dbb5802c'


def read_plt(path):
    # 헤더의 dataset 이름에 따라 열을 찾고, 실제 줄바꿈과 무관하게 reshape.
    text = path.read_text(encoding='ascii')
    names = re.findall(r'"([^"\n]+)"', re.search(r'datasets\s*=\s*\[(.*?)\]', text, re.S).group(1))
    values = np.array(re.search(r'Data\s*\{(.*?)\}', text, re.S).group(1).split(), dtype=float)
    if len(set(names)) != len(names) or not np.isfinite(values).all():
        raise ValueError('Invalid PLT fields')
    return pd.DataFrame(values.reshape(-1, len(names)), columns=names)


def main():
    raw = DATA / CSV
    actual_hash = hashlib.sha256(raw.read_bytes()).hexdigest()
    if actual_hash != HASH:
        raise ValueError('CSV SHA-256 mismatch')
    print('CSV SHA-256: PASS')
    df = pd.read_csv(raw)
    names = [f'{field}({tag}) {axis}' for tag in ('IdVg_low_n2_des', 'IdVg_high_n2_des') for field, axis in [('gate OuterVoltage', 'X'), ('drain TotalCurrent', 'Y')]]
    if list(df.columns) != names or df.shape != (151, 4) or not np.isfinite(df.to_numpy()).all():
        raise ValueError('Invalid CSV shape/header/data')
    for idx, (label, vds) in enumerate([('low', .05), ('high', 1.5)]):
        x, y = df.iloc[:, 2*idx].to_numpy(), df.iloc[:, 2*idx+1].to_numpy()
        plt = read_plt(DATA / f'IdVg_{label}_n2_des.plt')
        if plt.shape != (151, 33) or not np.allclose(x, np.linspace(0, 1.5, 151), rtol=0, atol=1e-12) or np.any(y <= 0):
            raise ValueError('Invalid grid/current')
        xv, yi = plt['gate OuterVoltage'].to_numpy(), plt['drain TotalCurrent'].to_numpy()
        dv = np.max(np.abs(x-xv))
        rel = np.max(np.abs(y-yi)/np.abs(yi))
        if dv > 1e-12 or rel > 1e-6:
            raise ValueError('CSV/PLT mismatch')
        for field, expected in [('drain OuterVoltage', vds), ('source OuterVoltage', 0), ('substrate OuterVoltage', 0)]:
            if not np.allclose(plt[field], expected, rtol=0, atol=1e-10):
                raise ValueError(f'Unexpected {field}')
        print(f'{label}: {len(x)} rows, Vds={vds} V, max Vgs difference={dv:.3e} V, max Id relative difference={rel:.3e}, PASS')
    print('SOURCE VERIFICATION: PASS')


if __name__ == '__main__':
    main()
