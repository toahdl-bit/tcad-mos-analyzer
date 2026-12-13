"""TCAD-MOS Analyzer: 로컬 Streamlit UI."""
import hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import streamlit as st
from data_loader import ROOT, Metadata, load_csv
from synthetic import ideal_data
from experiments import (IDEAL_WINDOWS,TCAD_WINDOWS,NOISE_PCT,SEED,TRIALS,
                         FIT_WINDOWS_LOW,FIT_WINDOWS_HIGH,monte_carlo,sampling_experiment)
from extraction import fit_vth
from plotting import sampling_plot
from ui_analysis import analyze,analysis_files,noise_files,figure_bytes,zip_bytes

st.set_page_config(page_title='TCAD-MOS Analyzer',layout='wide')
st.title('TCAD-MOS Analyzer')
st.caption('MOSFET 전기적 특성 자동 분석 · EE370 Software Lab | V, A/μm, S/μm')
private=ROOT/'data/private/A_BASE_IdVg.csv'
options=['이상적 합성 모델','CSV 업로드']
if private.is_file(): options.insert(0,'실제 TCAD NMOSFET')
mode=st.sidebar.radio('입력 데이터',options)
is_ideal=mode=='이상적 합성 모델'
is_tcad=mode=='실제 TCAD NMOSFET'
with st.sidebar:
    st.subheader('소자 및 바이어스')
    L=st.number_input('Gate length (μm)',min_value=0.000001,value=.18,format='%.6f',disabled=is_tcad)
    low=st.number_input('Low Vds (V)',min_value=.000001,value=.05,format='%.6f',disabled=is_tcad)
    high=st.number_input('High Vds (V)',min_value=.000001,value=1.5,format='%.6f',disabled=is_tcad)
    off=st.number_input('Ioff Vgs (V)',value=0.,format='%.4f')
    on=st.number_input('Ion Vgs (V)',value=1.5,format='%.4f')
    step=st.selectbox('합성 Sampling 간격 (mV)',[1,5,10,20,50],index=2) if is_ideal else 10
    upload=st.file_uploader('4열 CSV (low Vgs/Id, high Vgs/Id)',type=['csv']) if mode=='CSV 업로드' else None
    st.caption('원본 Id는 A/μm 단위. 균일 Vgs 간격만 지원. 입력 파일은 GitHub로 전송하지 않습니다.')
try:
    meta=Metadata(.18,.05,1.5,off,on) if is_tcad else Metadata(L,low,high,off,on)
    if is_ideal:
        data=ideal_data(step/1000,meta)
    elif is_tcad:
        data=load_csv(private,meta,'TCAD NMOSFET')
    elif upload is not None:
        data=load_csv(upload.getvalue(),meta,'Uploaded CSV: '+upload.name)
    else:
        st.info('왼쪽에서 CSV 파일을 선택하세요.'); st.stop()
except (ValueError,OSError) as exc:
    st.error(f'입력 오류: {exc}'); st.stop()

st.success(f'{data.label} | Low {len(data.low.v)}점 · High {len(data.high.v)}점 | CCM Iref = {meta.iref:.6g} A/μm')
if is_ideal:
    st.caption('이상 장채널 모델: Vth=450 mV, subthreshold 전류 생략. CCM은 모델의 물리적 Vth와 다른 기준입니다.')
else:
    st.caption('입력 곡선 기반 분석. Mesh convergence 및 실측 보정은 확인하지 않았습니다.')

# 구간 변경을 데이터 종류별 위젯 상태로 분리한다.
def window_input(c, title, default, key):
    a,b=float(c.v[0]),float(c.v[-1]); w=default
    if not a<=w[0]<w[1]<=b: w=(a+(b-a)*.3,a+(b-a)*.7)
    col1,col2=st.columns(2)
    with col1: start=st.number_input(title+' 시작 (V)',value=float(w[0]),format='%.4f',key=key+'a')
    with col2: end=st.number_input(title+' 끝 (V)',value=float(w[1]),format='%.4f',key=key+'b')
    return start,end

with st.sidebar:
    st.subheader('LSM Fitting 구간')
    defaults=IDEAL_WINDOWS if is_ideal else TCAD_WINDOWS
    wk=mode+str((data.low.v[0],data.low.v[-1],data.high.v[0],data.high.v[-1]))
    windows=(window_input(data.low,'ELR',defaults[0],wk+'elr'),window_input(data.high,'sqrt(Id)',defaults[1],wk+'sqrt'))

fingerprint=hashlib.sha256()
for curve in (data.low,data.high):
    fingerprint.update(curve.v.tobytes()); fingerprint.update(curve.i.tobytes())
fingerprint.update(repr((data.label,meta,windows)).encode())
key=fingerprint.hexdigest()
result=analyze(data,windows)
params,dibl,tangent,fits,gm,errors=result
files=analysis_files(data,windows,result)
for error in errors: st.warning('미추출: '+error)
def fmt(v,unit): return f'{v:.3f} {unit}' if np.isfinite(v) else '미추출'
a,b,c,d=st.columns(4)
a.metric('Low CCM Vth',fmt(params.CCM_Vth_mV.iloc[0],'mV'))
b.metric('High CCM Vth',fmt(params.CCM_Vth_mV.iloc[1],'mV'))
c.metric('DIBL (CCM)',fmt(dibl,'mV/V'))
d.metric('Low ELR (접선)',fmt(tangent,'mV'))

def show_image(name): st.image(files[name])

tab1,tab2,tab3,tab4=st.tabs(['Id–Vg / 파라미터','gm / LSM Fitting','Sampling / Noise 실험','결과 다운로드'])
with tab1:
    st.dataframe(params,hide_index=True)
    l,r=st.columns(2)
    with l: show_image('transfer_linear.png')
    with r: show_image('transfer_log.png')
    st.caption('로그 그래프에서 0 이하의 전류는 표시하지 않습니다. 임의 보정은 하지 않습니다.')
with tab2:
    st.subheader('Forward / Central Difference')
    show_image('gm.png')
    st.caption('Forward는 왼쪽 점, Central은 내부점의 차분값. ELR 접선은 최대 central gm 사용.')
    st.subheader('행렬 LSM')
    if not fits.empty: st.dataframe(fits[['method','start','end','count','Vth_mV','r2','slope','intercept','reference_delta_V']],hide_index=True)
    if 'fitting.png' in files: show_image('fitting.png')
    st.caption('Low ELR: −b/a − Vds/2. High sqrt(Id): −b/a. 높은 R²는 물리적 정확도를 보장하지 않습니다.')
    if st.button('Fitting 구간별 결과 비교'):
        records=[]
        for method,curve,ws,vd in [('elr',data.low,FIT_WINDOWS_LOW,meta.vds_low),('sqrt',data.high,FIT_WINDOWS_HIGH,None)]:
            # 합성 모델은 strong inversion 범위도 포함하여 비교.
            if is_ideal: ws=((.50,.70),(.65,1.),(.8,1.1),(1.,1.4))
            for start,end in ws:
                row=dict(method=method,start=start,end=end)
                try:
                    fit=fit_vth(curve,start,end,method,vd); row.update(Vth_mV=1000*fit.vth,R2=fit.r2,status='OK')
                except (ValueError,np.linalg.LinAlgError) as exc: row.update(Vth_mV=np.nan,R2=np.nan,status=str(exc))
                records.append(row)
        windows_df=pd.DataFrame(records)
        st.session_state['window_compare']=(key,windows_df)
    wc=st.session_state.get('window_compare')
    if wc is not None and wc[0]==key:
        st.dataframe(wc[1],hide_index=True)
        st.download_button('Fitting 구간 비교 CSV',wc[1].to_csv(index=False),'fit_window_comparison.csv','text/csv')
with tab3:
    st.subheader('합성 모델 Sampling 오차')
    sample=sampling_experiment()
    st.image(figure_bytes(sampling_plot(sample,'ideal high')))
    st.download_button('Sampling CSV',sample.to_csv(index=False),'sampling_errors.csv','text/csv')
    st.subheader('Gaussian Noise Monte Carlo')
    st.caption('σ = Noise(%) × max(|원본 Id|) / 100. 각 조건 1,000회 기본. 통계는 유효 시행 기준, 실패율은 전체 시행 기준.')
    with st.form('noise_form'):
        levels=st.multiselect('Noise 조건 (%)',list(NOISE_PCT),default=list(NOISE_PCT))
        trials=st.number_input('조건별 시행 횟수',min_value=1,max_value=10000,value=TRIALS,step=100)
        seed=st.number_input('Random Seed',min_value=0,max_value=2**32-1,value=SEED,step=1)
        go=st.form_submit_button('Noise 반복 실험 실행')
    if go:
        try:
            with st.spinner('반복 실험 계산 중...'):
                summary,raw=monte_carlo(data,windows,levels,int(trials),int(seed),dataset=data.label)
            st.session_state['noise_result']=(key,summary,raw)
        except (ValueError,np.linalg.LinAlgError) as exc:
            st.session_state.pop('noise_result',None);st.error(str(exc))
    nr=st.session_state.get('noise_result')
    if nr is not None and nr[0]==key:
        _,summary,raw=nr
        st.success(f'완료: {len(summary.noise_pct.unique())}조건 × {int(summary.trials.iloc[0])}회 | seed={int(summary.seed.iloc[0])}')
        st.dataframe(summary,hide_index=True)
        metric=st.selectbox('Histogram 추출법',['CCM low','CCM high','ELR tangent','ELR LSM','sqrt LSM'])
        pct=st.selectbox('Histogram Noise (%)',sorted(summary.noise_pct.unique()))
        nf=noise_files(summary,raw,data.label,metric,pct)
        l,r=st.columns(2)
        with l: st.image(nf['noise_rmse.png'])
        with r: st.image(nf['noise_failure.png'])
        st.image(nf['noise_histogram.png'])
        st.caption('유효 결과가 없으면 NaN(미추출)입니다. RMSE 기준은 각 방식의 무잡음 추출값입니다.')
        st.download_button('Noise 결과 ZIP 다운로드',zip_bytes(nf),'noise_results.zip','application/zip')
    elif nr is not None: st.info('입력 또는 fitting 조건이 변경되었습니다. Noise 실험을 다시 실행하세요.')
with tab4:
    st.caption('현재 분석의 PNG 및 CSV를 한 번에 다운로드합니다. Noise 결과는 실험 탭에서 별도 저장합니다.')
    st.download_button('분석 결과 ZIP 다운로드',zip_bytes(files),'analysis_results.zip','application/zip')
    for name,content in files.items():
        st.download_button(name,content,name,'image/png' if name.endswith('.png') else 'text/plain' if name.endswith('.txt') else 'text/csv',key='dl_'+name)
