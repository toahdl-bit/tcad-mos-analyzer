# TCAD-MOS Analyzer

TCAD 기반 MOSFET 전기적 특성 자동 분석 및 파라미터 추출 프로그램.

소프트웨어랩 Term Project | Python, NumPy, Pandas, Matplotlib, Streamlit

연계 강의: Ch.3 Integration and Differentiation, Ch.4-1 Eigen Library, Ch.4-2 Least Square Method, Ch.5 Random Processing, Ch.12–13 Git 및 Vibe Coding.

## 프로그램 개요
CSV 입력, 메타데이터 검증, CCM·Ion·Ioff·DIBL·gm·ELR 및 행렬 LSM 구현 완료. 합성 이론값 및 실제 TCAD 기준값 검증 코드 포함. 반복 실험 및 Streamlit UI 구현 완료. Windows에서 원본 데이터, 핵심 연산, 자동 실험, UI 백엔드, 실제 브라우저 조작 및 결과 다운로드까지 검증 완료하였다.

## 설치 및 공개 합성 데이터 검증 (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/check_env.py
.\.venv\Scripts\python.exe src/test_core.py
```

## 개발 환경 (Windows PC에서 확인)
Windows 11 / VS Code, Python 3.15.2, NumPy 2.5.5, Pandas 3.1.2, Matplotlib 3.11.2, Streamlit 1.68.0, Git 2.56.1.windows.2. `requirements.txt`는 지원 버전 범위를 지정하며, 위 버전은 실제 검증 환경이다. 핵심 코드의 별도 실행 검증은 ChatGPT Linux 환경에서도 수행하였다.

## 핵심 연산
- Ch.3: Forward Difference (왼쪽 점), Central Difference (내부점); 균일 간격만 지원.
- Ch.4-1/4-2: A=[Vgs, 1], AT=A.T, inv(AT @ A) @ AT @ y로 오차제곱합 최소화; lstsq는 기준 해 비교에만 사용.
- CCM: Iref=1e-7/L_um A/um, 인접 양수 전류의 log 보간. 기준 전류의 상향 교차가 정확히 한 번이고 시작점과 끝점에서 기준 전류를 사이에 둘 때만 추출한다.
- ELR: low Vds에서 최대 central gm 접선 또는 LSM 직선의 절편에서 Vds/2 보정. High Vds sqrt(Id)는 별도의 모델 기반 진단.
- Ion/Ioff는 지정 Vgs에서 선형 보간(범위 밖 거부). 실제 TCAD와 이상 합성 모델을 구분한다.

## 데이터
직접 수행한 Sentaurus TCAD NMOSFET 시뮬레이션 결과. 명목 L=0.18 um, Vds=0.05/1.5 V, Vgs=0–1.5 V, 0.01 V 간격, Id=A/um, 300 K. 원본 및 개별 실험 결과 파일은 공개 GitHub에 업로드하지 않는다. README에는 재현성 및 성능 설명을 위한 요약 수치만 기재한다. `data/private/`는 Git 추적에서 제외한다. PLT는 입력 데이터의 독립 검증에만 사용한다.

제출용 실행에 필요한 로컬 데이터 파일은 `data/private/`에 둔다: 실제 입력 CSV, 원본 Low/High PLT 및 기준 파라미터 JSON. 공개 저장소에서는 이 파일들을 제외하고 합성 샘플로 실행할 수 있다.

공개 합성 샘플: `data/synthetic_ideal.csv` (Vth=0.45 V, K=1e-3 A/(um V²), 이상 장채널 모델, subthreshold current 생략). 4열은 Vgs_low, Id_low, Vgs_high, Id_high 순서이며 V/A·um⁻¹ 단위이다. SVisual의 gate X / drain Y 쌍도 지원한다. 실제 원본과 기준값은 제출 ZIP에 포함하고 공개 저장소에서는 제외한다. 해당 파일이 준비된 경우 다음 명령으로 검증한다.
```powershell
.\.venv\Scripts\python.exe src/verify_source.py
.\.venv\Scripts\python.exe src/test_core.py --tcad
```

## 저장소
https://github.com/toahdl-bit/tcad-mos-analyzer

## AI 활용 내역 (도구·용도·검증 방법)

사용 도구: ChatGPT. 프로젝트의 요구사항을 바탕으로 소스코드 작성, 디버깅, 실험 자동화, 결과 분석 및 제출 문서 제작에 활용하였다. 강의의 C++ 예제를 원본 그대로 복제한 것이 아니라, 강의에서 다룬 연산 원리를 Python/NumPy로 구현하였다.

| 단계 및 관련 파일 | AI 활용 용도 | 실제 검증 방법 |
|---|---|---|
| 초기 설정, `check_env.py`, `verify_source.py` | 프로젝트 구조, 환경 확인, 원본 검증 스크립트 작성 | Windows 환경 버전 확인, CSV SHA-256, PLT의 필드·전압·전류 및 바이어스 대조 |
| `data_loader.py`, `synthetic.py` | CSV 입력 검증, 이상적 장채널 MOSFET 모델 구현 | 합성 CSV 재로딩, 해석적 모델 비교, 중복·비균일 간격·비정상 전류 및 범위 밖 입력 테스트 |
| `extraction.py`, `test_core.py` | Ch.3 차분, Ch.4-1/4-2 행렬 LSM, MOSFET 파라미터 추출 및 검증 코드 작성 | 합성 해석해, 기존 TCAD 기준값, `np.linalg.lstsq` 기준 해 비교; Windows에서 18/18 PASS |
| `experiments.py`, `plotting.py`, `run_experiments.py` | Ch.5 Gaussian Noise 생성 및 반복 통계, Sampling/Fitting 구간 실험, 그래프 작성 | 조건별 시행 수, 무잡음 RMSE, RMSE²=분산+편향², 동일 Seed 전체 재실행 비교; Windows에서 EXPERIMENT VERIFICATION: PASS |
| `app.py`, `ui_analysis.py`, `test_ui.py` | Streamlit UI, 기존 연산 모듈 연결, PNG/CSV/ZIP 저장 및 예외 처리 | 합성/TCAD 백엔드 테스트, Windows 브라우저에서 입력 변경·그래프·실험·다운로드·부적절한 Fitting 구간의 경고 확인; 다운로드 CSV와 개별 시행 기록 대조 |
| README, 발표자료, 발표대본 | 개발 과정 및 결과 정리, 그래프와 설명 구성, 문서 작성 | 실제 소스코드·실행 로그·결과 CSV·사용자 화면·GitHub 이력 및 공식 제출 규정과 대조 |

사용자는 프로젝트 주제·요구사항·성공 기준 설정, 실제 Sentaurus 시뮬레이션 데이터 제공, Windows 환경 설치·실행, UI 조작·다운로드 확인 및 GitHub Commit/Push/Merge를 수행하였다. ChatGPT는 별도의 Linux 환경에서 핵심 연산과 UI 백엔드를 검증하였으며 실제 Streamlit 브라우저 검증은 사용자 Windows 환경에서 수행하였다.

소스코드 출처: 본 프로젝트의 요구사항에 맞추어 ChatGPT를 활용해 작성한 Python 구현이다. 별도의 외부 프로젝트 소스코드를 가져오거나 복제하는 방식으로 개발하지 않았다. 수치미분·행렬 LSM·랜덤 처리의 이론은 아래 강의자료를 바탕으로 하며, CCM·ELR 및 합성 모델은 MOSFET 전기적 특성 분석에 응용한 부분이다. Python 표준 라이브러리와 명시된 외부 패키지의 공개 API를 사용한다. 관련 이론 및 API의 참고자료는 아래에 명시하였다.

## 자동 실험 및 그래프
```powershell
.\.venv\Scripts\python.exe src/run_experiments.py
.\.venv\Scripts\python.exe src/run_experiments.py --tcad
```
첫 번째 명령은 공개 합성 데이터만, 두 번째는 로컬 TCAD 원본도 포함한다. 결과는 `results/`에 저장하며 공개 저장소에는 포함하지 않는다. Streamlit UI 실행 방법은 아래에 기재한다.

- Sampling: 합성 1/5/10/20/50 mV, 실제 TCAD는 원본 10 mV 및 20/50 mV decimation만 사용. 동일 내부점의 gm 오차 RMSE를 최대 절대 해석 gm으로 정규화한다. cubic test는 순수 수치미분 비교용이다.
- Noise: 0/0.1/0.5/1/3/5%, 각 데이터 종류·조건별 1,000회, seed=370. 각 곡선에서 sigma = noise% × max(abs(clean Id))/100, 독립 표본의 Gaussian additive noise, 동일 seed로 조건 간 paired 비교. 10 mV grid 사용. 실제 측정 잡음이나 공정 변동의 모델은 아니다.
- 평균·분산·표준편차·RMSE는 유효 시행만 사용하며 분모는 유효 시행 수이다. 실패율 분모는 1,000이다. CCM 시작·끝 조건 위반/다중 상향 교차/비양수 bracket, sqrt 비양수 window, LSM 비양수 기울기 등은 추출 실패 처리한다. 잡음이 추가된 전류를 abs/clipping으로 보정하지 않는다. 유효 시행이 없으면 통계값은 NaN. DIBL은 양쪽 CCM 성공 시에만 계산한다.
- Noise RMSE 기준은 각 추출법의 noise=0 결과이며 합성 모델 자체의 Vth 정답(450 mV) 검증과 구분한다. 정상 반환된 값도 물리적으로 타당하다는 보장은 없다.
- Linux 실행 검증: 합성 high Vds의 10 mV central gm NRMSE 0.019693%, low Vds 0.579284%. 50 mV에서 low central 오차 6.5653%로 증가한다. 실제 TCAD의 50 mV CCM low는 60.261 mV, DIBL 27.446 mV/V로 원본 59.513 mV, 27.363 mV/V와 차이가 생긴다. TCAD의 0.1% noise에서 low CCM 실패율 5.6%, high CCM 84.1%, low ELR tangent RMSE 21.084 mV, LSM ELR RMSE 2.125 mV. 5%에서는 두 CCM 모두 실패, sqrt LSM 실패율 97.9%; LSM ELR도 매우 작은 양의 기울기 때문에 큰 외삽 오차가 발생한다. 높은 R²나 수치 반환만으로 물리적 타당성을 보장할 수 없다. Mesh convergence 및 실제 소자 보정 미수행. 개선 방향은 물리적으로 타당한 fitting window와 slope/품질 기준 검토 및 실제 계측 노이즈 모델 적용이다.
- 출력: `sampling_errors.csv`, `tcad_sampling.csv`, `fit_sensitivity.csv`, `noise_summary.csv`, `noise_trials.csv`와 transfer/gm/fitting/noise 그래프. `run_experiments.py`는 조건별 시행 수, 무잡음 결과, RMSE²=variance+bias² 관계 및 전체 조건의 동일 seed 재실행 일치 여부를 검증한다.

## Streamlit UI
```powershell
.\.venv\Scripts\python.exe src/test_ui.py
.\.venv\Scripts\python.exe -m streamlit run src/app.py
```
브라우저 http://localhost:8501 에서 사용한다. 왼쪽 메뉴에서 합성 모델, 로컬 TCAD 원본(있을 때만), CSV 업로드를 선택한다. CSV 업로드 시 L, low/high Vds, Ion/Ioff Vgs를 실제 데이터에 맞게 지정한다. Fitting 구간을 수정하고 Id–Vg, gm, LSM, Sampling 및 Noise 탭을 확인할 수 있다. Noise 실험은 실행 버튼을 눌러 계산한다. 각 분석 결과는 PNG/CSV 또는 ZIP으로 다운로드할 수 있다. 실제 TCAD 데이터는 공개 저장소에 포함하지 않는다.


## Git 개발 이력
- 초기 설정: `d185610`
- CSV 및 합성 모델: `ceb7240`, 파라미터 추출/LSM: `8e495a3`, Merge: `62a4608`
- Sampling/Monte Carlo: `a8eb406`, 실험/시각화: `8f54a5d`, Merge: `7f3264d`
- Streamlit UI: `4391622`, Merge: `89aa025`
- 기능 통합 시점(`89aa025`): main과 3개 기능 브랜치, 총 9개 커밋. 문서 변경 이력은 저장소의 Commit 목록에서 확인할 수 있다. 사용자 Windows에서 Commit, Push, Merge를 수행하였다.

## 성공 기준 및 결과
- 합성 모델의 low ELR LSM 및 high sqrt LSM Vth: 450.000 mV, 절대오차 1 mV 이하. 검증 Fitting 구간은 0.65–1.0 V이다. CCM은 유한한 기준 전류에서 정의되므로 이론적 Vth와 동일한 기준이 아니며, 기본 바이어스에서 무잡음 합성 CCM은 low/high 모두 약 474.051 mV이다.
- 합성 high Vds, 10 mV Central gm NRMSE: 0.019693%; low Vds는 0.579284%. 두 조건 모두 원본과 동일한 10 mV 간격에서는 목표 1% 이하를 충족한다. 모든 Sampling 간격에서 1% 이하임을 의미하지 않는다.
- TCAD 기준값 12항목과 LSM 기준 해 6항목 총 18/18 PASS. CCM/ELR, DIBL, Ion/Ioff 및 최대 gm은 계획서 허용오차 이내였다. 이는 기존 동일 추출 정의와의 수치 비교이며 실측 물리 검증은 아니다.
- 두 종류의 데이터에서 6개 Noise 조건마다 1,000회(총 12,000회, 6개 지표 기준 72,000개 추출 기록), Seed 370 재현성 PASS. 동일 Seed 재실행은 별도의 검증 반복이다.
- 자동 결과 PNG 19개와 CSV 8개(핵심 검증 3개 포함); 실제 브라우저에서 UI 다운로드 확인.
- 선택 기능인 복수 CSV 비교와 SS 추출은 구현 범위에서 제외하였다.

## 참고자료

### 강의자료
- Ch.3 Integration and Differentiation
- Ch.4-1 Eigen Library (Matrix)
- Ch.4-2 LSM with Eigen Library (Least Square Method)
- Ch.5 Random Processing
- Ch.12 Git & GitHub 입문
- Ch.13 GitHub Fork & 바이브 코딩

### 데이터 및 그림 출처
- 반도체공정 과제에서 직접 수행한 Sentaurus TCAD NMOSFET 시뮬레이션: SVisual CSV 내보내기 (`A_BASE_IdVg.csv`), 원본 PLT (`IdVg_low_n2_des.plt`, `IdVg_high_n2_des.plt`), 동일 추출 기준의 기존 검증 결과.
- 발표자료의 Sentaurus Linear/Log Id–Vg 그림: 위 시뮬레이션에서 직접 출력한 SVisual 그래프. Analyzer 그래프는 동일 CSV 또는 합성/Noise 실험 결과를 프로그램에서 생성한 것이다. GitHub와 Streamlit 화면은 실제 프로젝트의 실행·개발 화면이다.
- 합성 데이터: `src/synthetic.py`의 이상 장채널 MOSFET 식으로 생성. 외부 데이터셋을 사용하지 않았다.
- 발표자료 디자인 참고: 미리캔버스 프레젠테이션 템플릿 예시(사용자가 제공한 PPTX). 기술 그림과 수치는 본 프로젝트의 데이터 및 실행 결과를 사용하였다.

### MOSFET 이론 및 라이브러리 참고자료
MOSFET 추출법과 이상적 소자 모델의 이론적 배경, Python 라이브러리의 API 참고자료이다.
- A. Ortiz-Conde et al., “A review of recent MOSFET threshold voltage extraction methods,” Microelectronics Reliability 42(4–5), 583–596 (2002). https://doi.org/10.1016/S0026-2714(02)00027-6 — Constant Current, Linear Extrapolation 및 saturation-region sqrt(Id) 추출의 이론적 배경. 본 프로젝트의 CCM 기준 전류와 보간 및 실패 처리 규칙은 기존 TCAD 분석에서 정의한 조건이다.
- University of Michigan, MOSFET Review Sheet, https://eecs311.eecs.umich.edu/exam3/index_review.html — 이상 장채널 MOSFET의 cutoff/triode/saturation 전류식 참고.
- NumPy 공식 문서: https://numpy.org/doc/stable/ — 배열 차분, 행렬 곱, `linalg.inv`, `linalg.lstsq`, `random.default_rng`, `Generator.normal` 등.
- pandas 공식 문서: https://pandas.pydata.org/docs/ — 표 형식 데이터 및 CSV 입출력.
- Matplotlib 공식 문서: https://matplotlib.org/stable/ — 그래프와 PNG 저장.
- Streamlit 공식 문서: https://docs.streamlit.io/ — 로컬 UI, 파일 업로드, 그래프 표시 및 다운로드.
- Python 표준 라이브러리 문서: https://docs.python.org/3/library/ — CSV, 정규표현식, 해시, 파일 경로, 데이터 클래스, ZIP 등.
