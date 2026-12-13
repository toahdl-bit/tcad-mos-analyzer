# TCAD-MOS Analyzer

TCAD 기반 MOSFET 전기적 특성 자동 분석 및 파라미터 추출 프로그램.

소프트웨어랩 Term Project | Python, NumPy, Pandas, Matplotlib, Streamlit

연계 강의: Ch.3 Integration and Differentiation, Ch.4-1 Eigen Library, Ch.4-2 Least Square Method, Ch.5 Random Processing, Ch.12–13 Git 및 Vibe Coding.

## 현재 상태
CSV 입력, 메타데이터 검증, CCM·Ion·Ioff·DIBL·gm·ELR 및 행렬 LSM 구현 완료. 합성 이론값 및 실제 TCAD 기준값 검증 코드 포함. 반복 실험과 Streamlit UI는 후속 단계.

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
