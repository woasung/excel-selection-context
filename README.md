# Excel Selection Context MCP

Windows에서 Codex와 함께 쓰는 Excel 선택 컨텍스트 보조 MCP입니다.

- `excel` MCP는 실제 Excel 작업을 수행하는 메인 엔진입니다.
- `excel_selection_context_mcp`는 현재 또는 마지막으로 포커스된 Excel의 workbook, sheet, range를 읽어 Codex에 전달합니다.
- `selection_daemon`은 Excel 전경 상태를 추적하고, 선택 컨텍스트를 localhost HTTP로 제공합니다.

이 프로젝트는 `sbroenne/mcp-server-excel` 같은 외부 `excel` MCP를 대체하지 않습니다.  
역할은 하나입니다. Codex가 "지금 사용자가 Excel에서 어디를 보고 있는지"를 안정적으로 알게 만드는 것입니다.

## 빠른 배포

목표 배포 형태는 **Python 없는 zip 번들**입니다.

최종 번들에는 아래가 들어갑니다.

- `bin\excel-selection-context-mcp.exe`
- `bin\excel-selection-daemon.exe`
- `third_party\excel-mcp\mcp-excel.exe`
- `skills\excel-mcp\...`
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

생성 위치:

```text
artifacts\excel-selection-context-bundle-v<version>.zip
```

이 zip은 다른 PC에서 Python 없이 설치하는 용도입니다. 설치 시 `excel_selection_context_mcp`와 `excel` MCP 설정뿐 아니라 `excel-mcp` Codex 스킬도 함께 배치합니다.
설치 후에는 설치 폴더의 `update.ps1`만 실행해서 반자동 업데이트를 할 수 있습니다.

공개 배포에서 `update.ps1`를 무인으로 쓰려면, 번들을 빌드하기 전에 [packaging/app-update.json](./packaging/app-update.json)의 `github_repo`를 실제 릴리스 저장소로 채워야 합니다.

## 개발용 설치

### 요구사항

- Windows 10/11
- 데스크톱 Microsoft Excel
- Python 3.12 이상
- 외부 `excel` MCP를 Codex에 연결할 수 있어야 함

Python 3.10은 지원하지 않습니다.

### 1. 외부 `excel` MCP 설치

개발 환경에서도 외부 `excel` MCP는 필요합니다. 권장 조합은 `sbroenne/mcp-server-excel`의 standalone exe 설치입니다.

공식 참고 링크:

- GitHub Releases: `https://github.com/sbroenne/mcp-server-excel/releases/latest`
- 공식 문서: `https://excelmcpserver.dev/`

권장 설치 순서:

1. `sbroenne/mcp-server-excel` 최신 release에서 Windows용 standalone zip을 받습니다.
2. zip을 풀고 `mcp-excel.exe`를 이 저장소의 `vendor\excel-mcp\` 아래에 둡니다.

권장 로컬 관리 경로:

```text
<repo>\vendor\excel-mcp\mcp-excel.exe
```

### 2. 이 프로젝트 설치

```powershell
conda create -n excel_selection_context python=3.12 -y
conda activate excel_selection_context
pip install -e .[dev]
```

`pip install -e .[dev]`로 설치했다면 추가 `PYTHONPATH` 설정은 필요 없습니다.

### 3. Codex 설정

개발 중에는 아래처럼 Python entrypoint를 직접 등록합니다.

```toml
[mcp_servers.excel]
command = 'C:\Path\To\excel codex\vendor\excel-mcp\mcp-excel.exe'
args = []

[mcp_servers.excel_selection_context_mcp]
command = 'C:\Path\To\python.exe'
args = ['-m', 'excel_selection_context.mcp.server']
```

먼저 Python 경로를 확인합니다.

```powershell
conda activate excel_selection_context
(Get-Command python).Source
```

정상 사용 시 daemon을 수동으로 실행할 필요는 없습니다. `excel_selection_context_mcp`가 `bridge.json` 확인, health probe, daemon auto-start, selection 반환 순서로 처리합니다.

### 4. 개발 환경 검증

```powershell
conda activate excel_selection_context
python -m compileall src tests
python -m pytest tests/unit -q
$env:PYTHON = (Get-Command python).Source
powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_daemon.ps1
codex mcp list
```

기대 결과:

- `excel` MCP가 `enabled`
- `excel_selection_context_mcp`가 `enabled`
- 저장된 workbook을 Excel에서 열고 범위를 선택한 뒤 selection context를 읽을 수 있음

## 런타임 규칙

- selection 탐지는 read-only입니다.
- 실제 write 작업은 반드시 외부 `excel` MCP를 통해 수행해야 합니다.
- 저장되지 않은 workbook은 selection context만 제공하며, 수정 작업은 workbook 저장 전까지 막아야 합니다.
- daemon은 first-use 시 시작되고, idle timeout 이후 자동 종료됩니다.

## 개발 메모

이 프로젝트는 Windows + Python 3.12 이상을 기준으로 하며, 다음 패키지를 사용합니다.

- `mcp`
- `pydantic`
- `pywin32`

엔트리포인트:

- `excel-selection-daemon`
- `excel-selection-context-mcp`

유용한 스크립트:

- [scripts/run_daemon.ps1](./scripts/run_daemon.ps1)
- [scripts/run_mcp.ps1](./scripts/run_mcp.ps1)
- [scripts/smoke_test_daemon.ps1](./scripts/smoke_test_daemon.ps1)
- [scripts/build_bundle.ps1](./scripts/build_bundle.ps1)
- [scripts/build_bundle.py](./scripts/build_bundle.py)

번들 템플릿:

- [packaging/install.ps1](./packaging/install.ps1)
- [packaging/app-update.json](./packaging/app-update.json)
- [packaging/update.ps1](./packaging/update.ps1)
- [packaging/uninstall.ps1](./packaging/uninstall.ps1)
- [packaging/README.bundle.md.tmpl](./packaging/README.bundle.md.tmpl)
- [packaging/THIRD_PARTY_NOTICES.md.tmpl](./packaging/THIRD_PARTY_NOTICES.md.tmpl)
- [packaging/third_party/excel-mcp.json](./packaging/third_party/excel-mcp.json)

전체 설계는 [PLAN.md](./PLAN.md)에 정리되어 있습니다.
