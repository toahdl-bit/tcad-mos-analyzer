"""Reproduce experiment CSVs/PNGs; use --tcad for private real data."""
import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from data_loader import ROOT,load_csv
from synthetic import ideal_data
from experiments import (sampling_experiment,tcad_sampling,monte_carlo,fitting_experiment,IDEAL_WINDOWS,TCAD_WINDOWS,SEED,TRIALS)
from plotting import (transfer_plot,gm_plot,fit_plot,sampling_plot,noise_plot,noise_histogram,window_plot)


def save(fig,path):
    fig.savefig(path,dpi=180,bbox_inches='tight'); plt.close(fig)


def check_mc(summary,raw):
    assert (summary.valid+summary.failed==TRIALS).all()
    assert (summary[summary.noise_pct==0].failed==0).all()
    assert np.allclose(summary[summary.noise_pct==0].rmse,0,atol=1e-10)
    assert len(raw)==len(summary)*TRIALS
    assert raw.value.isna().sum()==summary.failed.sum()
    ok=summary.dropna(subset=['rmse'])
    np.testing.assert_allclose(ok.rmse**2,ok.variance+(ok['mean']-ok.clean_reference)**2,atol=1e-8,rtol=1e-8)


def run(tcad=False):
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    sampling=sampling_experiment(); sampling.to_csv(out/'sampling_errors.csv',index=False)
    assert sampling[(sampling.model=='ideal high')&(sampling.step_mV==10)].central_nrmse_pct.iloc[0]<=1
    cubic=sampling[sampling.model=='cubic test']; assert (cubic.central_nrmse_pct<cubic.forward_nrmse_pct).all()
    for model in ('ideal low','ideal high','cubic test'):
        save(sampling_plot(sampling,model),out/f'gm_error_{model.replace(" ","_")}.png')
    datasets=[('Synthetic',ideal_data(),IDEAL_WINDOWS)]
    if tcad:
        d=load_csv(ROOT/'data/private/A_BASE_IdVg.csv',label='TCAD NMOSFET'); datasets.append(('TCAD',d,TCAD_WINDOWS))
        tcad_sampling(d).to_csv(out/'tcad_sampling.csv',index=False)
        fit=fitting_experiment(d); fit.to_csv(out/'fit_sensitivity.csv',index=False)
        for method in ('elr','sqrt'): save(window_plot(fit,method),out/f'fit_window_{method}.png')
    stats=[]; trials=[]
    for name,d,windows in datasets:
        tag=name.lower()
        for log in (False,True): save(transfer_plot(d,log),out/f'{tag}_transfer_{"log" if log else "linear"}.png')
        save(gm_plot(d),out/f'{tag}_gm.png'); save(fit_plot(d,windows),out/f'{tag}_vth_methods.png')
        s,r=monte_carlo(d,windows,dataset=name); check_mc(s,r)
        # 같은 seed의 전체 조건을 독립적으로 재실행하여 일치 여부를 확인한다.
        s2,r2=monte_carlo(d,windows,dataset=name)
        pd.testing.assert_frame_equal(s,s2); pd.testing.assert_frame_equal(r,r2)
        stats.append(s); trials.append(r)
        for field in ('rmse','failure_pct'): save(noise_plot(s,field,name),out/f'{tag}_noise_{field}.png')
        save(noise_histogram(r,name),out/f'{tag}_noise_histogram.png')
        print(f'{name}: {len(s)} metric conditions, {len(r)} metric trials, fixed seed {SEED} REPRODUCIBILITY PASS')
        print(s[s.noise_pct==5][['metric','valid','rmse','failure_pct']].to_string(index=False))
    pd.concat(stats,ignore_index=True).to_csv(out/'noise_summary.csv',index=False)
    pd.concat(trials,ignore_index=True).to_csv(out/'noise_trials.csv',index=False)
    print('EXPERIMENT VERIFICATION: PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--tcad',action='store_true'); run(p.parse_args().tcad)
