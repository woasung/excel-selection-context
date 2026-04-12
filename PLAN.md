# `excelcli` 중심 성능 전환 계획

## Summary

- 현재 구조를 `mcp-excel.exe` 중심에서 **`excelcli.exe` 중심**으로 전면 전환한다.
- **유지하는 것**은 `excel_selection_context_mcp` 하나뿐이다. 이 MCP는 현재 선택 범위 문맥만 읽는다.
- **제거하는 것**은 메인 `excel` MCP 의존성이다. 실제 Excel 작업은 더 이상 `mcp_servers.excel`로 하지 않고, Codex가 `excelcli`를 직접 shell command로 호출한다.
- 목표는 Codex 전용 최적화다. 다른 MCP 클라이언트 호환성은 범위에서 제외한다.
- 일반 사용자 배포도 같은 방향으로 바꾼다. 번들은 `excelcli.exe`를 포함하고, `install.ps1`는 selection MCP만 등록하며 `excelcli` 실행 경로를 사용자 PATH에 추가한다.

## Key Changes

### 실행 구조

- 최종 런타임 구조를 `excel_selection_context_mcp -> explicit target 확정 -> excelcli`로 고정한다.
- 자연어에 “선택한 범위”, “지금 보고 있는 시트”가 포함되면 먼저 `excel_selection_context_mcp.get_active_selection(...)`를 호출한다.
- selection 결과가 `workbook_path`, `sheet_name`, `range_a1`를 주면 그 값을 기반으로 `excelcli session open` 후 명시적 CLI 명령을 실행한다.
- 실제 Excel 변경은 항상 `excelcli`로만 수행한다. `mcp_servers.excel`는 더 이상 설치/등록하지 않는다.

### 배포/설치

- 번들의 third-party 엔진을 `third_party/excel-mcp/mcp-excel.exe`에서 **`third_party/excel-cli/excelcli.exe`**로 교체한다.
- third-party manifest도 CLI release asset 기준으로 교체한다. pin 대상은 `ExcelMcp-CLI-{version}-windows.zip`과 `excelcli.exe`다.
- `install.ps1`는 다음만 수행한다.
  - `mcp_servers.excel_selection_context_mcp` upsert
  - `excelcli.exe`가 들어 있는 설치 디렉터리를 **user PATH**에 idempotent하게 추가
  - bundle-specific skill 설치
- `uninstall.ps1`는 다음만 제거한다.
  - 설치된 selection MCP 블록
  - bundle이 추가한 PATH 항목
  - bundle이 설치한 skill
- `update.ps1`는 process safety check 대상을 `mcp-excel`이 아니라 `excelcli`, `excel-selection-context-mcp`, `excel-selection-daemon`로 바꾼다.
- update authority는 계속 bundle `update.ps1`다. upstream CLI의 버전 알림/tray 안내는 참고 정보로만 취급한다.

### 스킬/문서

- upstream `excel-mcp` skill 설치는 중단한다.
- 대신 **CLI-first + selection-aware** 스킬을 번들에 포함한다.
  - 역할: selection MCP 먼저, 실제 작업은 `excelcli -q`, 10개 이상 명령은 `excelcli batch`, 대량 쓰기는 calculation manual/restore.
- upstream `excel-cli` skill 내용은 재사용하되, 이 번들에 맞게 아래 규칙을 추가한다.
  - selection 기반 요청은 selection MCP 먼저
  - explicit path/range가 있으면 바로 `excelcli`
  - unsaved workbook은 read-only
- `README.md`, `README.bundle.md`, `config.example.toml`를 전부 CLI 기준으로 다시 쓴다.
  - `config.example.toml`에는 `mcp_servers.excel`가 없어지고 `mcp_servers.excel_selection_context_mcp`만 남는다.
  - 사용자는 `excelcli`를 PATH로 직접 호출하는 구조를 문서에 명시한다.

### 개발 구조

- 로컬 vendor도 `vendor/excel-mcp/mcp-excel.exe`에서 **`vendor/excel-cli/excelcli.exe`** 기준으로 교체한다.
- 빌드 파이프라인은 계속 PyInstaller + zip bundle을 유지한다.
- `scripts/build_bundle.py`는 CLI asset을 내려받고 staging 구조를 `excel-cli` 기준으로 생성한다.
- selection daemon / selection MCP 코드는 유지하되, README와 smoke guidance를 CLI workflow에 맞게 바꾼다.

## Public Interfaces / Behavior

- **유지**
  - `mcp_servers.excel_selection_context_mcp`
  - `get_active_selection(include_values=true, include_formulas=false, max_cells=5000)`
- **제거**
  - 번들 설치 시 `mcp_servers.excel`
- **추가/변경**
  - installer가 user PATH에 `...\third_party\excel-cli\`를 등록
  - Codex skill은 `excelcli` 기반 워크플로우를 기본으로 사용
  - selection 기반 수정은 항상 `selection MCP -> explicit path/range -> excelcli session/batch` 흐름
- 기본 command contract:
  - 새 파일: `excelcli -q session create`
  - 기존 파일: `excelcli -q session open`
  - 다수 명령: `excelcli -q batch --input ...`
  - 종료: `excelcli -q session close --save`

## Test Plan

- 설치 검증
  - bundle 설치 후 `config.toml`에는 `excel_selection_context_mcp`만 등록되어야 한다.
  - user PATH에 `excelcli.exe` 설치 경로가 정확히 한 번만 추가되어야 한다.
  - `excelcli --version`이 새 터미널에서 동작해야 한다.
- bundle 검증
  - zip 안에 `excelcli.exe`는 있고 `mcp-excel.exe`는 없어야 한다.
  - skill은 `excel-mcp`가 아니라 새 CLI-first skill이 설치되어야 한다.
- selection + execution 검증
  - 저장된 workbook 선택 후 `get_active_selection()`이 `workbook_path`, `sheet_name`, `range_a1`를 반환해야 한다.
  - 그 값을 사용해 `excelcli session open -> range/format -> session close --save`가 성공해야 한다.
  - unsaved workbook 선택 시 selection은 읽히되 write는 차단되어야 한다.
- 성능 경로 검증
  - 10개 이상 명령 시 `excelcli batch` 경로가 문서/skill에 반영되어야 한다.
  - 대량 쓰기 시 calculation manual/calculate/automatic 복구 워크플로우가 반영되어야 한다.
- update/uninstall 검증
  - `update.ps1`가 CLI 기반 bundle을 내려받아 같은 설치 경로에 재설치해야 한다.
  - 실행 중 `excelcli`가 있으면 업데이트를 거부해야 한다.
  - `uninstall.ps1`는 selection MCP 블록, PATH 항목, installed skill만 제거하고 unrelated config는 보존해야 한다.

## Assumptions

- Codex는 shell command를 실행할 수 있는 **코딩 에이전트**로 사용된다.
- selection 문맥 수집은 작은 MCP 하나로 유지하는 편이 성능/복잡도 균형상 최적이다.
- 일반 사용자는 `zip + install.ps1`로 설치하고, 이후 `update.ps1`로 반자동 업데이트한다.
- upstream CLI의 자체 업데이트 알림은 bundle-managed update 정책을 대체하지 않는다.
- 이번 전환의 성공 기준은 “메인 Excel 작업 경로에서 MCP schema 오버헤드를 제거하고, Codex가 selection MCP + excelcli 조합으로 작업하는 것”이다.
