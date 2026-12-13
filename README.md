# TCAD-MOS Analyzer

TCAD 기반 MOSFET 전기적 특성 자동 분석 및 파라미터 추출 프로그램.

소프트웨어랩 Term Project | Python, NumPy, Pandas, Matplotlib, Streamlit

연계 강의: Ch.3 Integration and Differentiation, Ch.4-1 Eigen Library, Ch.4-2 Least Square Method, Ch.5 Random Processing, Ch.12–13 Git 및 Vibe Coding.

## 현재 상태
초기 환경 및 원본 데이터 독립 검증 단계. 분석 앱과 반복 실험은 아직 구현되지 않았다.

## 설치 및 원본 데이터 검증 (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/verify_source.py
.\.venv\Scripts\python.exe src/check_env.py
```

## 데이터
직접 수행한 Sentaurus TCAD NMOSFET 시뮬레이션 결과. 명목 L=0.18 um, Vds=0.05/1.5 V, Vgs=0–1.5 V, 0.01 V 간격, Id=A/um, 300 K. 데이터 공유 허용이 확인되기 전에는 원본 및 파생 결과를 GitHub에 업로드하지 않는다. `data/private/`는 Git 추적에서 제외한다. PLT는 입력 데이터의 독립 검증에만 사용한다.

## 저장소
예정: https://github.com/toahdl-bit/tcad-mos-analyzer (실제 생성 및 push 확인 전)

## AI 활용
ChatGPT: 초기 파일 구성, 원본 CSV/PLT 대조 검증 스크립트 작성. 검증은 실제 파일의 해시, 필드명, 전압 및 전류 비교로 수행한다. 후속 구현 및 검증 내역은 실제 수행 후 추가한다.
