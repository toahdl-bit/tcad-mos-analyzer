"""이상 장채널 MOSFET 모델 (실제 TCAD와 별개인 합성 데이터)."""
from pathlib import Path
import numpy as np
from data_loader import Curve, Metadata, TransferData, ROOT, CANONICAL

TRUE_VTH = .45
K = 1e-3  # A/(um V^2), beta/2


def ideal_current(v, vds):
    u = np.maximum(np.asarray(v)-TRUE_VTH, 0.)
    return np.where(u <= vds, K*u**2, K*(2*u*vds-vds**2))


def ideal_gm(v, vds):
    return 2*K*np.minimum(np.maximum(np.asarray(v)-TRUE_VTH, 0.), vds)


def ideal_data(step=.01, meta=Metadata()):
    if not np.isfinite(step) or not .001-1e-12 <= step <= .05+1e-12:
        raise ValueError('Sampling step must be 1–50 mV.')
    n = int(round(1.5/step))
    if not np.isclose(n*step, 1.5, rtol=0, atol=1e-10):
        raise ValueError('Sampling step must divide 1.5 V exactly.')
    v = np.linspace(0, 1.5, n+1)
    return TransferData(Curve(v, ideal_current(v, meta.vds_low)), Curve(v, ideal_current(v, meta.vds_high)), meta, 'Synthetic ideal MOSFET')


def save_sample(path=ROOT/'data'/'synthetic_ideal.csv'):
    d = ideal_data()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(path, np.column_stack((d.low.v,d.low.i,d.high.v,d.high.i)), delimiter=',', header=','.join(CANONICAL), comments='', fmt='%.12g')

if __name__ == '__main__':
    save_sample()
