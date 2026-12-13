"""Streamlit와 분리된 UI 분석/내보내기 통합 검증."""
import matplotlib
matplotlib.use('Agg')
import numpy as np
import zipfile
from io import BytesIO
from data_loader import ROOT,load_csv,Curve,TransferData
from synthetic import ideal_data
from experiments import monte_carlo,IDEAL_WINDOWS,TCAD_WINDOWS
from ui_analysis import analyze,analysis_files,noise_files,zip_bytes


def check(data,windows):
    result=analyze(data,windows)
    params,dibl,tangent,fits,gm,errors=result
    assert not errors and len(params)==2 and len(fits)==2
    assert np.isfinite([dibl,tangent]).all()
    files=analysis_files(data,windows,result)
    with zipfile.ZipFile(BytesIO(zip_bytes(files))) as z:
        assert z.testzip() is None and len(z.namelist())==9
        assert z.read('gm.png').startswith(b'\x89PNG')
    s,r=monte_carlo(data,windows,levels=[0,.1],trials=10,dataset=data.label)
    nf=noise_files(s,r,data.label,'ELR LSM',.1)
    assert len(nf)==5 and len(r)==120
    bad=analyze(data,((999,1000),windows[1]))
    assert bad[-1] and len(bad[3])==1
    assert 'fitting.png' not in analysis_files(data,((999,1000),windows[1]),bad)
    zero=TransferData(Curve(data.low.v,np.zeros_like(data.low.i)),data.high,data.meta,'invalid crossing')
    zr=analyze(zero,windows)
    assert np.isnan(zr[1]) and zr[-1]
    print(data.label+': UI analysis, PNG/CSV ZIP, noise and invalid inputs PASS')

if __name__=='__main__':
    check(ideal_data(),IDEAL_WINDOWS)
    path=ROOT/'data/private/A_BASE_IdVg.csv'
    if path.exists(): check(load_csv(path,label='TCAD NMOSFET'),TCAD_WINDOWS)
    print('UI BACKEND VERIFICATION: PASS')
