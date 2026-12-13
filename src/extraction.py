"""수치미분(Ch.3), 행렬/LSM(Ch.4) 및 MOSFET 전공 응용."""
from dataclasses import dataclass
import numpy as np
from data_loader import Curve


def differences(curve):
    v, i = curve.v, curve.i
    # Forward: 왼쪽 점에 배치. Central: 양쪽 점 사이 내부점에 배치.
    forward = (i[1:] - i[:-1]) / (v[1:] - v[:-1])
    central = (i[2:] - i[:-2]) / (v[2:] - v[:-2])
    return v[:-1], forward, v[1:-1], central


def current_at(curve, voltage):
    if not np.isfinite(voltage) or not curve.v[0]-1e-10 <= voltage <= curve.v[-1]+1e-10:
        raise ValueError('Requested voltage is outside input range.')
    return float(np.interp(voltage, curve.v, curve.i))


def ccm(curve, iref):
    if not np.isfinite(iref) or iref <= 0:
        raise ValueError('Iref must be positive.')
    x, y = curve.v, curve.i
    if not y[0] < iref <= y[-1]:
        raise ValueError('CCM reference not bracketed from off to on.')
    # 잡음으로 여러 번 crossing하면 모호한 추출로 간주한다.
    hits = np.flatnonzero((y[:-1] < iref) & (y[1:] >= iref))
    if len(hits) != 1:
        raise ValueError('CCM requires exactly one upward crossing.')
    j = hits[0]
    if y[j] <= 0:
        raise ValueError('Nonpositive CCM bracket; log interpolation undefined.')
    return float(x[j] + (np.log(iref)-np.log(y[j]))/(np.log(y[j+1])-np.log(y[j]))*(x[j+1]-x[j]))


def peak_gm(curve):
    _, _, x, gm = differences(curve)
    j = int(np.argmax(gm))
    if gm[j] <= 0:
        raise ValueError('No positive central gm.')
    return float(x[j]), float(curve.i[j+1]), float(gm[j])


def elr_tangent(curve, vds):
    if not np.isfinite(vds) or vds <= 0:
        raise ValueError('ELR requires positive low Vds.')
    x, i, gm = peak_gm(curve)
    return x-i/gm-vds/2

@dataclass(frozen=True)
class Fit:
    slope: float
    intercept: float
    r2: float
    sse: float
    vth: float
    reference_vth: float
    count: int
    condition: float
    start: float
    end: float
    method: str


def line_fit(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.ndim != 1 or y.shape != x.shape or len(x) < 3 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('LSM requires at least three finite pairs.')
    # Ch.4-2: Error function SSE = sum((a*x+b-y)^2).
    # Design matrix A=[x, 1], 전치행렬, 역행렬, 행렬 곱을 직접 사용.
    A = np.column_stack((x, np.ones(len(x))))
    AT = A.T
    ATA = AT @ A
    condition = float(np.linalg.cond(ATA))
    if np.linalg.matrix_rank(A) != 2 or not np.isfinite(condition) or condition > 1e12:
        raise ValueError('Singular or ill-conditioned LSM matrix.')
    theta = np.linalg.inv(ATA) @ AT @ y
    # 기준 해는 독립적인 lstsq; 실제 추출에는 사용하지 않는다.
    ref = np.linalg.lstsq(A, y, rcond=None)[0]
    sse = float(np.sum((A @ theta - y)**2))
    sst = float(np.sum((y - np.mean(y))**2))
    if theta[0] <= 0 or ref[0] <= 0 or sst <= 0:
        raise ValueError('Fit requires positive slope and nonconstant response.')
    return theta, ref, 1-sse/sst, sse, condition


def fit_vth(curve, start, end, method, vds=None):
    if not np.isfinite([start, end]).all() or not curve.v[0]-1e-10 <= start < end <= curve.v[-1]+1e-10:
        raise ValueError('Fitting window outside measured range or reversed.')
    mask = (curve.v >= start-1e-10) & (curve.v <= end+1e-10)
    x, y = curve.v[mask], curve.i[mask]
    if method == 'sqrt':
        if np.any(y <= 0):
            raise ValueError('sqrt fitting requires positive current throughout window.')
        y = np.sqrt(y)
        offset = 0.
    elif method == 'elr':
        if vds is None or not np.isfinite(vds) or vds <= 0 or np.any(y < 0):
            raise ValueError('ELR fit requires positive low Vds and nonnegative current.')
        offset = vds/2
    else:
        raise ValueError('Unknown fitting method.')
    t, ref, r2, sse, condition = line_fit(x, y)
    return Fit(float(t[0]), float(t[1]), r2, sse, float(-t[1]/t[0]-offset), float(-ref[1]/ref[0]-offset), len(x), condition, start, end, method)


def parameters(data):
    m = data.meta
    out = []
    for label, c, vd in [('low', data.low, m.vds_low), ('high', data.high, m.vds_high)]:
        on, off = current_at(c, m.von), current_at(c, m.voff)
        x, _, gm = peak_gm(c)
        out.append(dict(bias=label, vds_V=vd, vth_ccm_V=ccm(c, m.iref), ion_A_um=on, ioff_A_um=off,
                        on_off_ratio=on/off if off > 0 else None, gm_max_S_um=gm, gm_peak_vgs_V=x))
    dibl = (out[0]['vth_ccm_V']-out[1]['vth_ccm_V'])/(m.vds_high-m.vds_low)*1000
    return out, dibl, elr_tangent(data.low, m.vds_low)
