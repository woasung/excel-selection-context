# Excel Selection Context for Codex

이 프로젝트는 Windows Excel에서 현재 선택 범위를 읽어 Codex에 전달하는 보조 MCP와, 실제 Excel 작업을 수행하는 **hybrid Excel runtime** 번들입니다.

최종 구조는 아래와 같습니다.

- `excel_selection_context_mcp`: 현재 또는 마지막으로 포커스된 Excel의 `workbook/sheet/range`를 읽는 MCP
- `selection_daemon`: Excel 상태를 추적하는 로컬 백그라운드 프로세스
- `mcp-excel.exe`: 분석, 탐색, 요약, 구조 파악을 위한 Excel MCP 엔진
- `excelcli.exe`: 명시적 수정, batch, bulk write, 성능 민감 작업을 위한 Excel CLI 엔진

기본 라우팅 규칙:

- **분석/탐색/읽기/요약/구조 질문**: `excel` MCP
- **selection 기반 explicit write**, **명시적 path/range write**, **10+ 명령**, **batch**, **bulk write**: `excelcli`
- **현재 선택 범위 문맥**: `excel_selection_context_mcp`

## 빠른 배포

일반 사용자 배포 형식은 Python 없는 번들 zip입니다.

번들에는 아래가 포함됩니다.

- `bin\excel-selection-context-mcp.exe`
- `bin\excel-selection-daemon.exe`
- `third_party\excel-mcp\mcp-excel.exe`
- `third_party\excel-cli\excelcli.exe`
- `skills\excel-mcp\...`
- `skills\excel-cli\...`
- `AGENTS.bundle.md`
- `install.ps1`
- `update.ps1`
- `uninstall.ps1`
- `README.bundle.md`

번들 생성:

```powershell
conda activate excel_selection_context
pip install -e .[dev,packaging]
$env:PYTHON = (Get-Command python).Source
powershell -ExecutionPolicy Bypass -File .\scripts\build_bundle.ps1
```

빌드 시 `excel-selection-context-mcp.exe`는 현재 활성 Python 환경의 `libcrypto-3-x64.dll` / `libssl-3-x64.dll`을 명시적으로 함께 번들링합니다.
즉, 번들 빌드는 active build environment의 Python/OpenSSL 조합이 정상이어야 합니다.

생성 위치:

```text
artifacts\excel-selection-context-bundle-v<version>.zip
```

## 개발 환경 설치

### 요구사항

- Windows 10/11
- Microsoft Excel Desktop
- Python 3.12+

Python 3.10은 지원하지 않습니다.

### 1. ExcelMcp 바이너리 준비

개발 환경에서는 upstream standalone executables를 `vendor` 아래에 둡니다.

- GitHub Releases: `https://github.com/sbroenne/mcp-server-excel/releases/latest`
- 공식 문서: `https://excelmcpserver.dev/`

권장 배치:

1. latest release에서 `ExcelMcp-MCP-Server-{version}-windows.zip` 다운로드
2. `mcp-excel.exe`를 `<repo>\vendor\excel-mcp\mcp-excel.exe`에 배치
3. latest release에서 `ExcelMcp-CLI-{version}-windows.zip` 다운로드
4. `excelcli.exe`를 `<repo>\vendor\excel-cli\excelcli.exe`에 배치

로컬 확인:

```powershell
& .\vendor\excel-mcp\mcp-excel.exe --help
& .\vendor\excel-cli\excelcli.exe --version
```

필요하면 개발 셸에서 `excelcli`만 임시 PATH에 추가할 수 있습니다.

```powershell
$env:PATH = "$PWD\vendor\excel-cli;$env:PATH"
excelcli --version
```

### 2. Python 환경 설치

```powershell
conda create -n excel_selection_context python=3.12 -y
conda activate excel_selection_context
pip install -e .[dev]
```

### 3. Codex 설정

개발 환경에서 Codex에 등록하는 MCP는 아래 두 개입니다.

```toml
[mcp_servers.excel_selection_context_mcp]
command = 'C:\Path\To\python.exe'
args = ['-m', 'excel_selection_context.mcp.server']

[mcp_servers.excel]
command = 'C:\Path\To\repo\vendor\excel-mcp\mcp-excel.exe'
args = []
```

Python 경로 확인:

```powershell
conda activate excel_selection_context
(Get-Command python).Source
```

`excelcli.exe`는 MCP가 아니라 PATH에 있는 CLI 명령으로 사용합니다.

### 4. 개발 환경 검증

```powershell
conda activate excel_selection_context
python -m compileall src tests
python -m pytest tests/unit -q
$env:PYTHON = (Get-Command python).Source
powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_daemon.ps1
codex mcp list
& .\vendor\excel-mcp\mcp-excel.exe --help
& .\vendor\excel-cli\excelcli.exe --version
```

기대 결과:

- `excel_selection_context_mcp`가 `enabled`
- `excel`이 `enabled`
- `mcp-excel.exe`와 `excelcli.exe`가 정상 실행

## Codex 사용 규칙

- 현재 선택 범위 기반 요청:
  - 먼저 `excel_selection_context_mcp.get_active_selection(...)`
  - `workbook_path`, `sheet_name`, `range_a1` 확보
  - 구조 파악, 요약, 읽기 질문이면 `excel` MCP
  - 실제 수정이면 `excelcli -q`
- 명시적 파일/시트/범위가 주어진 요청:
  - 분석/탐색이면 `excel` MCP
  - 명시적 수정이면 `excelcli`
- 저장되지 않은 workbook:
  - selection은 read-only
  - write 금지
- 긴 작업 또는 10개 이상 명령:
  - `excelcli -q batch`
- 대량 쓰기:
  - `calculationmode set-mode manual`
  - 작업 수행
  - `calculationmode calculate`
  - `calculationmode set-mode automatic`

예시:

```powershell
excelcli -q session open C:\Data\report.xlsx
excelcli -q range set-values --session <id> --sheet-name Sheet1 --range-address A1:B2 --values '[["A","B"],[1,2]]'
excelcli -q session close --session <id> --save
```

## 일반 사용자 번들 설치

일반 사용자는 Python을 설치하지 않습니다.

1. release zip 다운로드
2. 압축 해제
3. `install.ps1` 실행
4. Codex 재시작

번들 설치 시 자동으로 수행되는 일:

- `%LOCALAPPDATA%\CodexExcelBundle\excel-selection-context\`에 설치
- `CODEX_HOME`가 설정되어 있으면 그 경로, 아니면 `~/.codex/config.toml`에 `excel_selection_context_mcp`, `excel` 등록
- `CODEX_HOME`가 설정되어 있으면 그 경로, 아니면 `~/.codex/skills/excel-cli` 설치
- `CODEX_HOME`가 설정되어 있으면 그 경로, 아니면 `~/.codex/skills/excel-mcp` 설치
- `CODEX_HOME`가 설정되어 있으면 그 경로, 아니면 `~/.codex/AGENTS.md`에 bundle 관리 블록 추가
- Codex가 `selection_daemon`을 자동 시작할 때 Windows 콘솔 창 없이 백그라운드에서 실행
- `...\third_party\excel-cli\`를 user PATH에 추가

업데이트:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\CodexExcelBundle\excel-selection-context\update.ps1"
```

## 개발 메모

주요 스크립트:

- [scripts/run_daemon.ps1](./scripts/run_daemon.ps1)
- [scripts/run_mcp.ps1](./scripts/run_mcp.ps1)
- [scripts/smoke_test_daemon.ps1](./scripts/smoke_test_daemon.ps1)
- [scripts/build_bundle.ps1](./scripts/build_bundle.ps1)
- [scripts/build_bundle.py](./scripts/build_bundle.py)

디버깅 메모:

- 일반 Codex 사용에서는 `selection_daemon`이 콘솔 창 없이 자동 시작됩니다.
- 수동 디버깅이 필요하면 [scripts/run_daemon.ps1](./scripts/run_daemon.ps1)로 foreground 실행 경로를 사용합니다.

번들 템플릿:

- [packaging/install.ps1](./packaging/install.ps1)
- [packaging/app-update.json](./packaging/app-update.json)
- [packaging/update.ps1](./packaging/update.ps1)
- [packaging/uninstall.ps1](./packaging/uninstall.ps1)
- [packaging/AGENTS.bundle.md](./packaging/AGENTS.bundle.md)
- [packaging/README.bundle.md.tmpl](./packaging/README.bundle.md.tmpl)
- [packaging/THIRD_PARTY_NOTICES.md.tmpl](./packaging/THIRD_PARTY_NOTICES.md.tmpl)
- [packaging/third_party/excel-cli.json](./packaging/third_party/excel-cli.json)
- [packaging/third_party/excel-mcp.json](./packaging/third_party/excel-mcp.json)
