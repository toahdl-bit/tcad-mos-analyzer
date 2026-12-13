"""Matplotlib figures shared by offline experiments and the UI."""
import matplotlib.pyplot as plt
import numpy as np
from extraction import differences, peak_gm, fit_vth


def figure(title,xlabel,ylabel):
    fig,ax=plt.subplots(figsize=(8,4.6),layout='constrained')
    ax.set(title=title,xlabel=xlabel,ylabel=ylabel); ax.grid(alpha=.25)
    return fig,ax


def transfer_plot(data,log=False):
    fig,ax=figure(data.label+' | '+('log' if log else 'linear')+' transfer','Vgs (V)','Id (A/um)')
    for c,vd in [(data.low,data.meta.vds_low),(data.high,data.meta.vds_high)]:
        y=np.where(c.i>0,c.i,np.nan) if log else c.i
        ax.plot(c.v,y,label=f'Vds={vd:g} V')
    ax.axhline(data.meta.iref,ls='--',label='CCM Iref',color='gray')
    if log: ax.set_yscale('log')
    ax.legend(); return fig


def gm_plot(data):
    fig,ax=figure(data.label+' | gm','Vgs (V)','gm (S/um)')
    for c,vd in [(data.low,data.meta.vds_low),(data.high,data.meta.vds_high)]:
        x,f,v,g=differences(c)
        line=ax.plot(v,g,label=f'Central, {vd:g} V')[0]
        ax.plot(x,f,'--',alpha=.75,color=line.get_color(),label=f'Forward, {vd:g} V')
    ax.legend(); return fig


def fit_plot(data,windows):
    fig,axes=plt.subplots(1,2,figsize=(10,4.3),layout='constrained')
    for ax,method,c,window,vd in [(axes[0],'elr',data.low,windows[0],data.meta.vds_low),(axes[1],'sqrt',data.high,windows[1],None)]:
        f=fit_vth(c,*window,method,vd)
        y=c.i if method=='elr' else np.sqrt(np.where(c.i>=0,c.i,np.nan))
        ax.plot(c.v,y,label='Original'); ax.axvspan(*window,alpha=.15,label='Fit window')
        x=np.array([min(-f.intercept/f.slope,window[0]),window[1]])
        ax.plot(x,f.slope*x+f.intercept,'--',label=f'LSM (R²={f.r2:.6f})')
        ax.axvline(f.vth,ls=':',color='gray',label=f'Vth={f.vth*1000:.2f} mV')
        if method=='elr':
            vx,i,gm=peak_gm(c); tx=np.array([vx-i/gm,min(c.v[-1],vx+.12)])
            ax.plot(tx,i+gm*(tx-vx),':',label='Max gm tangent')
        ax.set(title=method+' fit',xlabel='Vgs (V)',ylabel='Id (A/um)' if method=='elr' else 'sqrt(Id) (A/um)^0.5'); ax.grid(alpha=.25); ax.legend(fontsize=8)
    fig.suptitle(data.label+' | Vth fitting'); return fig


def sampling_plot(df,model):
    fig,ax=figure('Sampling error | '+model,'Sampling interval (mV)','gm NRMSE (%)')
    sub=df[df.model==model]
    for k,label in [('forward_nrmse_pct','Forward'),('central_nrmse_pct','Central')]:
        ax.plot(sub.step_mV,np.maximum(sub[k].to_numpy(),1e-12),'o-',label=label)
    ax.set(xscale='log',yscale='log'); ax.legend(); return fig


def noise_plot(df,field,dataset):
    fig,ax=figure(dataset+' | Gaussian noise sensitivity','Noise sigma (% of peak clean Id)','Failure rate (%)' if field=='failure_pct' else 'Vth RMSE (mV), valid trials only')
    for metric in ('CCM low','CCM high','ELR tangent','ELR LSM','sqrt LSM'):
        sub=df[(df.dataset==dataset)&(df.metric==metric)]
        ax.plot(sub.noise_pct,sub[field],'o-',label=metric)
    if field=='rmse': ax.set_yscale('symlog',linthresh=1)
    ax.legend(fontsize=8); return fig


def noise_histogram(raw,dataset,metric='sqrt LSM',pct=3):
    sub=raw[(raw.dataset==dataset)&(raw.metric==metric)&(raw.noise_pct==pct)]
    a=sub.value.dropna(); fig,ax=figure(f'{dataset} | {metric}, noise={pct:g}%','Vth (mV)','Count')
    if len(a): ax.hist(a,bins=35,alpha=.8,label=f'Valid {len(a)}/{len(sub)}')
    if len(sub) and np.isfinite(sub.clean_reference.iloc[0]): ax.axvline(sub.clean_reference.iloc[0],color='black',ls='--',label='Clean reference')
    if ax.get_legend_handles_labels()[0]: ax.legend()
    return fig


def window_plot(df,method):
    sub=df[df.method==method]; fig,ax=figure('TCAD | '+method+' fitting window sensitivity','Fit window (V)','Extracted Vth (mV)')
    labels=[f'{a:.2f}–{b:.2f}' for a,b in zip(sub.start,sub.end)]; pos=np.arange(len(sub))
    line=ax.plot(pos,sub.vth*1000,'o-',label='Vth')[0]; ax.set_xticks(pos,labels,rotation=15)
    other=ax.twinx(); other.plot(pos,sub.r2,'s--',color='tab:orange',label='R²'); other.set_ylabel('R²'); other.grid(False)
    ax.legend([line,other.lines[0]],['Vth','R²'],loc='best'); return fig
