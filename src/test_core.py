"""실행 검증: 공개 합성 테스트 + 로컬 TCAD 기준값 독립 비교."""
import argparse
import json
from dataclasses import asdict
import numpy as np
import pandas as pd
from data_loader import ROOT, Curve, Metadata, load_csv
from extraction import ccm, differences, parameters, fit_vth, elr_tangent, current_at, line_fit
from synthetic import ideal_data, ideal_gm, TRUE_VTH


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Invalid input unexpectedly accepted')


def synthetic_checks():
    d = ideal_data()
    loaded = load_csv(ROOT/'data'/'synthetic_ideal.csv', label='Synthetic sample')
    np.testing.assert_allclose(loaded.high.i, d.high.i, atol=1e-15, rtol=1e-10)
    f = fit_vth(d.high, .65, 1., 'sqrt')
    err = abs(f.vth-TRUE_VTH)
    assert err <= .001 and abs(f.vth-f.reference_vth) <= 1e-6
    lo = fit_vth(d.low, .65, 1., 'elr', d.meta.vds_low)
    assert abs(lo.vth-TRUE_VTH) <= .001
    _, _, x, gm = differences(d.high)
    truth = ideal_gm(x, d.meta.vds_high)
    nrmse = np.sqrt(np.mean((gm-truth)**2))/np.max(np.abs(truth))
    assert nrmse <= .01
    print(f'Synthetic sqrt Vth={f.vth:.9f} V, error={err*1000:.6g} mV, LSM reference delta={abs(f.vth-f.reference_vth):.3e} V')
    print(f'Synthetic linear LSM Vth={lo.vth:.9f} V, central gm NRMSE={nrmse*100:.6f}% (all interior points; max analytic gm normalization)')
    x = np.array([0.,.1,.2,.3]); y = x**3
    vf, gf, vc, gc = differences(Curve(x,y))
    np.testing.assert_allclose(gf, (y[1:]-y[:-1])/.1)
    np.testing.assert_allclose(gc, (y[2:]-y[:-2])/.2)
    header = b'Vgs_low,Id_low,Vgs_high,Id_high\n'
    for rows in [b'0,1,0,1\n0,2,0,2\n1.5,3,1.5,3', b'0,1,0,1\n.5,2,.5,2\n1.5,3,1.5,3', b'0,1,0,1\n.75,nan,.75,2\n1.5,3,1.5,3', b'0,1,0,1\n.75,2,.75,2,9\n1.5,3,1.5,3', b'0,1,0,1\n.75,-2,.75,2\n1.5,3,1.5,3', b'0,1,0,1\n,,,\n.75,2,.75,2\n1.5,3,1.5,3']:
        reject(lambda: load_csv(header+rows))
    reject(lambda: load_csv(b'bad,header\n1,2'))
    reject(lambda: Metadata(vds_low=1.5,vds_high=.05))
    reject(lambda: current_at(d.high, 1.6))
    reject(lambda: ccm(d.high, 1.))
    reject(lambda: ccm(Curve(x,[-1.,-1.,2.,3.]),1.))
    reject(lambda: ccm(Curve(x,[.1,2.,.1,3.]),1.))
    reject(lambda: fit_vth(d.high, .1, .3, 'sqrt'))
    reject(lambda: fit_vth(d.high, .7, 1.6, 'sqrt'))
    reject(lambda: line_fit(np.ones(3), np.arange(3)))
    print('Synthetic and invalid-input tests: PASS')


def tcad_checks():
    folder = ROOT/'data'/'private'
    d = load_csv(folder/'A_BASE_IdVg.csv', label='TCAD NMOSFET')
    expected = json.loads((folder/'reference_parameters.json').read_text(encoding='utf-8'))
    out, dibl, elr = parameters(d)
    results = ROOT/'results'; results.mkdir(exist_ok=True)
    checks = []
    def check(name, actual, ref, tolerance, relative=False):
        error = abs(actual-ref)/(abs(ref) if relative else 1.)
        checks.append(dict(metric=name, actual=actual, reference=ref, error=error, tolerance=tolerance, error_type='relative' if relative else 'absolute', passed=error <= tolerance))
    for row in out:
        for key, ref in expected[row['bias']].items():
            relative = key in ('ion_A_um','ioff_A_um','gm_max_S_um')
            check(row['bias']+'_'+key, row[key], ref, 1e-5 if relative else 1e-6, relative)
    check('DIBL_mV_V', dibl, expected['dibl_mV_V'], .001)
    check('low_ELR_V', elr, expected['elr_V'], 1e-6)
    fits = [fit_vth(d.low,.25,.33,'elr',d.meta.vds_low)] + [fit_vth(d.high,a,b,'sqrt') for a,b in [(.15,.45),(.30,.60),(.50,.80),(.80,1.10),(1.,1.4)]]
    for f in fits:
        check(f'{f.method}_{f.start}_{f.end}_LSM_reference_V', f.vth, f.reference_vth, 1e-6)
    pd.DataFrame(checks).to_csv(results/'core_validation.csv',index=False)
    pd.DataFrame(out).assign(dibl_mV_V=dibl,low_elr_V=elr).to_csv(results/'parameters.csv',index=False)
    pd.DataFrame([asdict(f) for f in fits]).to_csv(results/'fit_windows.csv',index=False)
    for row in out:
        print(f"{row['bias']}: CCM={row['vth_ccm_V']*1000:.6f} mV, Ion={row['ion_A_um']:.8g}, Ioff={row['ioff_A_um']:.8g} A/um, max gm={row['gm_max_S_um']:.8g} S/um")
    print(f'DIBL={dibl:.6f} mV/V; low tangent ELR={elr*1000:.6f} mV')
    for f in fits:
        print(f'{f.method} fit {f.start:.2f}–{f.end:.2f} V: Vth={f.vth*1000:.3f} mV; R2={f.r2:.6f}')
    assert all(c['passed'] for c in checks), 'TCAD validation failed; see core_validation.csv'
    print(f'TCAD validation: {len(checks)}/{len(checks)} PASS')

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--tcad',action='store_true'); args=p.parse_args()
    synthetic_checks()
    if args.tcad: tcad_checks()
    print('CORE VERIFICATION: PASS')
