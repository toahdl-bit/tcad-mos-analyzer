"""실행 환경의 실제 버전 출력."""
import importlib.metadata as metadata
import platform
import sys
import subprocess

print('OS:', platform.platform())
print('Python:', sys.version.split()[0])
for name in ('numpy', 'pandas', 'matplotlib', 'streamlit'):
    try:
        print(f'{name}: {metadata.version(name)}')
    except metadata.PackageNotFoundError:
        print(f'{name}: NOT INSTALLED')
try:
    subprocess.run(['git', '--version'], check=True)
except (OSError, subprocess.CalledProcessError):
    print('Git: unavailable')
