"""UI와 독립적인 분석·다운로드 계층. 기존 핵심 함수 재사용."""
from dataclasses import asdict
from io import BytesIO
import zipfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from extraction import current_at, peak_gm, ccm, differences, elr_tangent, fit_vth
from plotting import transfer_plot, gm_plot, fit_plot, noise_plot, noise_histogram


def analyze(data, windows):
    m = data.meta
    rows, errors, fits, gm_frames = [], [], [], []
    def attempt(name, fn):
        try:
            return fn()
        except (ValueError, np.linalg.LinAlgError) as exc:
            errors.append(f'{name}: {exc}')
            return np.nan
    for name, c, vd in [('low', data.low, m.vds_low), ('high', data.high, m.vds_high)]:
        on, off = current_at(c,m.von), current_at(c,m.voff)
        peak = attempt(name+' peak gm', lambda: peak_gm(c))
        x, gm = (peak[0], peak[2]) if isinstance(peak, tuple) else (np.nan,np.nan)
        rows.append(dict(bias=name, Vds_V=vd, CCM_Vth_mV=1000*attempt(name+' CCM',lambda:ccm(c,m.iref)),
                         Ion_A_um=on,Ioff_A_um=off,Ion_Ioff=on/off if off>0 else np.nan,
                         peak_gm_S_um=gm,peak_gm_Vgs_V=x))
        vf,gf,vc,gc=differences(c)
        gm_frames.extend([pd.DataFrame(dict(bias=name, method=method,Vgs_V=v,gm_S_um=g)) for method,v,g in [('forward',vf,gf),('central',vc,gc)]])
    dibl=(rows[0]['CCM_Vth_mV']-rows[1]['CCM_Vth_mV'])/(m.vds_high-m.vds_low)
    tangent=1000*attempt('ELR tangent',lambda:elr_tangent(data.low,m.vds_low))
    for method,c,w,vd in [('elr',data.low,windows[0],m.vds_low),('sqrt',data.high,windows[1],None)]:
        f=attempt(method+' LSM',lambda:fit_vth(c,*w,method,vd))
        if not isinstance(f,float):
            row=asdict(f); row['Vth_mV']=1000*f.vth; row['reference_delta_V']=abs(f.vth-f.reference_vth); fits.append(row)
    return pd.DataFrame(rows),dibl,tangent,pd.DataFrame(fits),pd.concat(gm_frames,ignore_index=True),errors


def figure_bytes(fig):
    buffer=BytesIO()
    try:
        fig.savefig(buffer,format='png',dpi=150,bbox_inches='tight')
        return buffer.getvalue()
    finally:
        plt.close(fig)


def analysis_files(data,windows,result):
    params,dibl,tangent,fits,gm,errors=result
    files={'parameters.csv':params.to_csv(index=False).encode(),
           'summary.csv':pd.DataFrame([dict(dataset=data.label,**asdict(data.meta),Iref_A_um=data.meta.iref,DIBL_mV_V=dibl,ELR_tangent_mV=tangent)]).to_csv(index=False).encode(),
           'fits.csv':fits.to_csv(index=False).encode(),'gm.csv':gm.to_csv(index=False).encode(),
           'warnings.txt':('\n'.join(errors) or 'No extraction errors').encode(),
           'transfer_linear.png':figure_bytes(transfer_plot(data)),
           'transfer_log.png':figure_bytes(transfer_plot(data,True)),
           'gm.png':figure_bytes(gm_plot(data))}
    if len(fits)==2 and np.isfinite(tangent):
        files['fitting.png']=figure_bytes(fit_plot(data,windows))
    return files


def noise_files(summary,raw,dataset,metric,pct):
    return {'noise_summary.csv':summary.to_csv(index=False).encode(),
            'noise_trials.csv':raw.to_csv(index=False).encode(),
            'noise_rmse.png':figure_bytes(noise_plot(summary,'rmse',dataset)),
            'noise_failure.png':figure_bytes(noise_plot(summary,'failure_pct',dataset)),
            'noise_histogram.png':figure_bytes(noise_histogram(raw,dataset,metric,pct))}


def zip_bytes(files):
    buf=BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,content in files.items(): z.writestr(name,content)
    return buf.getvalue()
