"""Ch.3 sampling experiment and Ch.5 Gaussian Monte Carlo."""
from dataclasses import asdict
import numpy as np
import pandas as pd
from data_loader import Curve, TransferData
from extraction import differences, ccm, elr_tangent, fit_vth, peak_gm
from synthetic import ideal_data, ideal_gm

STEPS_MV = (1, 5, 10, 20, 50)
NOISE_PCT = (0, .1, .5, 1, 3, 5)
SEED = 370
TRIALS = 1000
TCAD_WINDOWS = ((.25, .33), (.15, .45))
IDEAL_WINDOWS = ((.65, 1.), (.65, 1.))
FIT_WINDOWS_HIGH = ((.15,.45),(.30,.60),(.50,.80),(.80,1.10),(1.,1.4))
FIT_WINDOWS_LOW = ((.15,.23),(.20,.28),(.25,.33),(.30,.38),(.35,.43))
VTH_METRICS = ('CCM low', 'CCM high', 'ELR tangent', 'ELR LSM', 'sqrt LSM')


def nrmse(value, truth):
    return float(np.sqrt(np.mean((value-truth)**2))/np.max(np.abs(truth))*100)


def sampling_experiment():
    rows=[]
    for step in STEPS_MV:
        d=ideal_data(step/1000)
        for label,c,vd in [('ideal low',d.low,d.meta.vds_low),('ideal high',d.high,d.meta.vds_high),('cubic test',Curve(d.high.v,d.high.v**3),None)]:
            _,gf,x,gc=differences(c)
            # 동일한 내부점에서 두 차분의 오차를 비교한다.
            truth=3*x*x if vd is None else ideal_gm(x,vd)
            rows.append(dict(model=label,step_mV=step,points=len(x),forward_nrmse_pct=nrmse(gf[1:],truth),central_nrmse_pct=nrmse(gc,truth)))
    return pd.DataFrame(rows)


def tcad_sampling(data):
    """Original 10 mV grid: decimate only, no invented data."""
    rows=[]; m=data.meta
    for stride in (1,2,5):
        lo,hi=(Curve(c.v[::stride],c.i[::stride]) for c in (data.low,data.high))
        vl,vh=ccm(lo,m.iref),ccm(hi,m.iref)
        rows.append(dict(step_mV=(lo.v[1]-lo.v[0])*1000,points=len(lo.v),ccm_low_mV=vl*1000,ccm_high_mV=vh*1000,dibl_mV_V=(vl-vh)/(m.vds_high-m.vds_low)*1000,elr_tangent_mV=elr_tangent(lo,m.vds_low)*1000,gm_low_S_um=peak_gm(lo)[2],gm_high_S_um=peak_gm(hi)[2]))
    return pd.DataFrame(rows)


def noisy_curve(curve,pct,rng):
    # Ch.5 p.17: Gaussian RV, mean=0, sigma=percent of peak clean current.
    sigma=pct/100*np.max(np.abs(curve.i))
    return Curve(curve.v,curve.i+rng.normal(0,sigma,size=curve.i.shape))


def extract_metrics(data,windows):
    m=data.meta; lo,hi=data.low,data.high
    funcs={'CCM low':lambda:ccm(lo,m.iref)*1000,'CCM high':lambda:ccm(hi,m.iref)*1000,
           'ELR tangent':lambda:elr_tangent(lo,m.vds_low)*1000,
           'ELR LSM':lambda:fit_vth(lo,*windows[0],'elr',m.vds_low).vth*1000,
           'sqrt LSM':lambda:fit_vth(hi,*windows[1],'sqrt').vth*1000}
    values={}; errors={}
    for key,fn in funcs.items():
        try:
            val=fn()
            if not np.isfinite(val): raise ValueError('Nonfinite result')
            values[key]=float(val); errors[key]=''
        except (ValueError,np.linalg.LinAlgError) as exc:
            values[key]=np.nan; errors[key]=str(exc)
    values['DIBL']=(values['CCM low']-values['CCM high'])/(m.vds_high-m.vds_low)
    errors['DIBL']='' if np.isfinite(values['DIBL']) else 'One or both CCM extractions failed'
    return values,errors


def monte_carlo(data,windows,levels=NOISE_PCT,trials=TRIALS,seed=SEED,dataset='TCAD'):
    if not isinstance(trials,int) or not 1<=trials<=10000 or not isinstance(seed,int) or seed<0:
        raise ValueError('Trials must be 1–10000 and seed nonnegative integer.')
    levels=tuple(levels)
    if not levels or any(not np.isfinite(p) or not 0<=p<=5 for p in levels):
        raise ValueError('Noise must be 0–5%.')
    clean,_=extract_metrics(data,windows)
    rows=[]; summary=[]
    for pct in levels:
        # 같은 seed로 동일한 표준정규 난수를 조건마다 사용 (paired comparison).
        rng=np.random.default_rng(seed); condition=[]
        for n in range(trials):
            d=TransferData(noisy_curve(data.low,pct,rng),noisy_curve(data.high,pct,rng),data.meta,data.label+' + Gaussian noise')
            vals,errs=extract_metrics(d,windows)
            for key,val in vals.items():
                condition.append(dict(dataset=dataset,noise_pct=pct,seed=seed,trial=n+1,metric=key,unit='mV/V' if key=='DIBL' else 'mV',value=val,clean_reference=clean[key],failure=errs[key]))
        rows.extend(condition)
        for key in clean:
            a=np.array([r['value'] for r in condition if r['metric']==key]); a=a[np.isfinite(a)]
            # Ch.5 pp.8–9: E[X], Var[X]=E[(X-E[X])^2], N_valid 분모.
            mean=float(np.sum(a)/len(a)) if len(a) else np.nan
            variance=float(np.sum((a-mean)**2)/len(a)) if len(a) else np.nan
            rmse=float(np.sqrt(np.sum((a-clean[key])**2)/len(a))) if len(a) and np.isfinite(clean[key]) else np.nan
            summary.append(dict(dataset=dataset,noise_pct=pct,seed=seed,trials=trials,metric=key,unit='mV/V' if key=='DIBL' else 'mV',clean_reference=clean[key],valid=len(a),failed=trials-len(a),failure_pct=100*(trials-len(a))/trials,mean=mean,variance=variance,std=np.sqrt(variance),rmse=rmse))
    return pd.DataFrame(summary),pd.DataFrame(rows)


def fitting_experiment(data):
    rows=[]
    for method,c,windows,vd in [('elr',data.low,FIT_WINDOWS_LOW,data.meta.vds_low),('sqrt',data.high,FIT_WINDOWS_HIGH,None)]:
        for a,b in windows:
            rows.append(asdict(fit_vth(c,a,b,method,vd)))
    return pd.DataFrame(rows)
