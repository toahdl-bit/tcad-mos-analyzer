# TCAD-MOS Analyzer

TCAD 기반 MOSFET 전기적 특성 자동 분석 및 파라미터 추출 프로그램.

소프트웨어랩 Term Project | Python, NumPy, Pandas, Matplotlib, Streamlit

연계 강의: Ch.3 Integration and Differentiation, Ch.4-1 Eigen Library, Ch.4-2 Least Square Method, Ch.5 Random Processing, Ch.12–13 Git 및 Vibe Coding.

## 현재 상태
CSV 입력, 메타데이터 검증, CCM·Ion·Ioff·DIBL·gm·ELR 및 행렬 LSM 구현 완료. 합성 이론값 및 실제 TCAD 기준값 검증 코드 포함. 반복 실험 및 Streamlit UI 구현 완료. Windows에서 핵심 및 자동 실험 검증을 통과했으며, UI 브라우저 실행은 확인 예정이다.

## 설치 및 원본 데이터 검증 (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/check_env.py
.\.venv\Scripts\python.exe src/test_core.py
```

## 개발 환경 (Windows PC에서 확인)
Windows 11, Python 3.15.2, NumPy 2.5.5, Pandas 3.1.2, Matplotlib 3.11.2, Streamlit 1.68.0, Git 2.56.1.windows.2. 핵심 코드의 별도 실행 검증은 ChatGPT Linux 환경에서도 수행하였다.

## 핵심 연산
- Ch.3: Forward Difference (왼쪽 점), Central Difference (내부점); 균일 간격만 지원.
- Ch.4-1/4-2: A=[Vgs, 1], AT=A.T, inv(AT @ A) @ AT @ y로 오차제곱합 최소화; lstsq는 기준 해 비교에만 사용.
- CCM: Iref=1e-7/L_um A/um, 인접 양수 전류의 log 보간. 모호한 다중 crossing은 실패 처리.
- ELR: low Vds에서 최대 central gm 접선 또는 LSM 직선의 절편에서 Vds/2 보정. High Vds sqrt(Id)는 별도의 모델 기반 진단.
- Ion/Ioff는 지정 Vgs에서 선형 보간(범위 밖 거부). 실제 TCAD와 이상 합성 모델을 구분한다.

## 데이터
직접 수행한 Sentaurus TCAD NMOSFET 시뮬레이션 결과. 명목 L=0.18 um, Vds=0.05/1.5 V, Vgs=0–1.5 V, 0.01 V 간격, Id=A/um, 300 K. 데이터 공유 허용이 확인되기 전에는 원본 및 파생 결과를 GitHub에 업로드하지 않는다. `data/private/`는 Git 추적에서 제외한다. PLT는 입력 데이터의 독립 검증에만 사용한다.

공개 합성 샘플: `data/synthetic_ideal.csv` (Vth=0.45 V, K=1e-3 A/(um V²), 이상 장채널 모델, subthreshold current 생략). 4열은 Vgs_low, Id_low, Vgs_high, Id_high 순서이며 V/A·um⁻¹ 단위이다. SVisual의 gate X / drain Y 쌍도 지원한다. 실제 원본과 기준값은 로컬 전용이다. 해당 파일이 준비된 경우 다음 명령으로 검증한다.
```powershell
.\.venv\Scripts\python.exe src/verify_source.py
.\.venv\Scripts\python.exe src/test_core.py --tcad
```

## 저장소
https://github.com/toahdl-bit/tcad-mos-analyzer

## AI 활용
ChatGPT: 초기 파일 구성, 원본 CSV/PLT 대조 검증 스크립트 작성. 검증은 실제 파일의 해시, 필드명, 전압 및 전류 비교로 수행한다. 후속 구현 및 검증 내역은 실제 수행 후 추가한다.

ChatGPT: CSV 입력·검증 및 차분/LSM/파라미터 추출 모듈 작성, 합성 해석값 및 기존 TCAD 추출 기준값과 비교, 비정상 입력 테스트. 사용자는 Windows에서 환경·원본 검증 및 GitHub 초기 Push를 수행했다.

## 자동 실험 및 그래프
```powershell
.\.venv\Scripts\python.exe src/run_experiments.py
.\.venv\Scripts\python.exe src/run_experiments.py --tcad
```
첫 번째 명령은 공개 합성 데이터만, 두 번째는 로컬 TCAD 원본도 포함한다. 결과는 `results/`에 저장하며 공개 저장소에는 포함하지 않는다. Streamlit UI 실행 방법은 아래에 기재한다.

- Sampling: 합성 1/5/10/20/50 mV, 실제 TCAD는 원본 10 mV 및 20/50 mV decimation만 사용. 동일 내부점의 gm 오차 RMSE를 최대 절대 해석 gm으로 정규화한다. cubic test는 순수 수치미분 비교용이다.
- Noise: 0/0.1/0.5/1/3/5%, 각 데이터 종류·조건별 1,000회, seed=370. 각 곡선에서 sigma = noise% × max(abs(clean Id))/100, 독립 표본의 Gaussian additive noise, 동일 seed로 조건 간 paired 비교. 10 mV grid 사용. 실제 측정 잡음이나 공정 변동의 모델은 아니다.
- 평균·분산·표준편차·RMSE는 유효 시행만 사용하며 분모는 유효 시행 수이다. 실패율 분모는 1,000이다. CCM 다중 교차/비양수 bracket, sqrt 비양수 window, LSM 비양수 기울기 등은 추출 실패 처리한다. 원본 전류를 abs/clipping으로 보정하지 않는다. 유효 시행이 없으면 통계값은 NaN. DIBL은 양쪽 CCM 성공 시에만 계산한다.
- Noise RMSE 기준은 각 추출법의 noise=0 결과이며 합성 모델 자체의 Vth 정답(450 mV) 검증과 구분한다. 정상 반환된 값도 물리적으로 타당하다는 보장은 없다.
- Linux 실행 검증: 합성 high Vds의 10 mV central gm NRMSE 0.019693%, low Vds 0.579284%. 50 mV에서 low central 오차 6.5653%로 증가한다. 실제 TCAD의 50 mV CCM low는 60.261 mV, DIBL 27.446 mV/V로 원본 59.513 mV, 27.363 mV/V와 차이가 생긴다. TCAD의 0.1% noise에서 low CCM 실패율 5.6%, high CCM 84.1%, low ELR tangent RMSE 21.084 mV, LSM ELR RMSE 2.125 mV. 5%에서는 두 CCM 모두 실패, sqrt LSM 실패율 97.9%; LSM ELR도 매우 작은 양의 기울기 때문에 큰 외삽 오차가 발생한다. 높은 R²나 수치 반환만으로 물리적 타당성을 보장할 수 없다. Mesh convergence 및 실제 소자 보정 미수행. 개선 방향은 물리적으로 타당한 fitting window와 slope/품질 기준 검토 및 실제 계측 노이즈 모델 적용이다.
- 출력: `sampling_errors.csv`, `tcad_sampling.csv`, `fit_sensitivity.csv`, `noise_summary.csv`, `noise_trials.csv`와 transfer/gm/fitting/noise 그래프. `run_experiments.py`는 조건별 시행 수, 무잡음 결과, RMSE²=variance+bias² 관계 및 전체 조건의 동일 seed 재실행 일치 여부를 검증한다.
- AI 활용: ChatGPT가 Ch.3 차분 및 Ch.5 Gaussian RV(p.17), E[X]/Var[X](pp.8–9)를 바탕으로 반복 실험 및 시각화 코드를 작성하고 실행하였다. 실제 TCAD와 합성 데이터를 분리하고 기준값 및 고정 seed 재현성으로 검증하였다. Windows에서 핵심 기능 Git 브랜치의 실제 commit/push/merge가 완료되었다. 사용자 Windows에서 test_core.py --tcad (18/18 PASS) 및 run_experiments.py --tcad (EXPERIMENT VERIFICATION: PASS)를 실행해 확인하였다.

## Streamlit UI
```powershell
.\.venv\Scripts\python.exe src/test_ui.py
.\.venv\Scripts\python.exe -m streamlit run src/app.py
```
브라우저 http://localhost:8501 에서 사용한다. 왼쪽 메뉴에서 합성 모델, 로컬 TCAD 원본(있을 때만), CSV 업로드를 선택한다. CSV 업로드 시 L, low/high Vds, Ion/Ioff Vgs를 실제 데이터에 맞게 지정한다. Fitting 구간을 수정하고 Id–Vg, gm, LSM, Sampling 및 Noise 탭을 확인할 수 있다. Noise 실험은 실행 버튼을 눌러 계산한다. 각 분석 결과는 PNG/CSV 또는 ZIP으로 다운로드할 수 있다. 실제 TCAD 데이터는 공개 저장소에 포함하지 않는다.

ChatGPT가 기존 분석 모듈을 재사용하는 Streamlit UI와 내보내기 계층을 작성하였다. 합성 및 실제 TCAD에 대한 UI 분석·PNG/CSV 내보내기·Noise·잘못된 입력 처리를 Linux에서 test_ui.py로 검증했으며, Streamlit 브라우저 실행은 Windows에서 별도 확인한다.
