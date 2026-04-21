# Excel Hybrid Runtime for Codex

이 환경에는 역할이 다른 세 가지 Excel 경로가 함께 설치되어 있다.

- 현재 선택 범위, 현재 시트, 현재 workbook 문맥이 필요하면 먼저 `excel_selection_context_mcp.get_active_selection(...)`를 호출해 실제 대상 정보를 확인한다.
- 구조 파악, 읽기, 탐색, 요약, 목록 확인, workbook/sheet/table/query 분석은 `excel` MCP를 우선 사용하고 `excel-mcp` skill을 따른다.
- 명시적 수정, 명시적 file path/sheet/range 업데이트, batch, bulk write, 같은 workbook에 대한 10개 이상의 관련 작업은 `excelcli`를 우선 사용하고 `excel-cli` skill을 따른다.

기본 가드레일:

- 현재 선택에서 발견한 workbook이 저장되지 않았으면 수정하지 않는다. `workbook_saved = false` 이거나 `workbook_path`가 없으면 read-only로 유지하고 사용자가 저장할 때까지 write를 진행하지 않는다.
- workbook path, sheet name, range address, session id를 추측하지 않는다.
- discovery로 실제 대상이나 파괴적 의도를 확정할 수 없을 때만 질문한다.
- 가능하면 번들에 포함된 `excel_selection_context_mcp`, `excel`, `excelcli`, `excel-mcp` skill, `excel-cli` skill을 우선 사용하고, 이 경로로 처리할 수 없는 경우에만 ad-hoc Python, `openpyxl`, OpenXML 같은 우회 경로를 사용한다.

워크플로 기본값:

- 이미 열려 있는 기존 workbook에 대한 상호작용 작업은 기본적으로 저장 후 열린 상태를 유지한다. 보통 `excelcli -q session save --session <id>`를 사용한다.
- workbook 닫기는 사용자가 명시적으로 요청했을 때, 새 workbook을 일회성으로 만들었을 때, background/batch 작업일 때, 또는 cleanup이 필요한 경우에만 수행한다.
- 사용자가 지켜보길 원하거나, 시각 검증이 필요하거나, 인증 프롬프트 때문에 visible Excel이 필요한 경우가 아니면 현재 Excel visibility 상태를 유지한다.
- 대량 쓰기에서는 `excelcli -q calculationmode set-mode --session <id> --mode manual`로 시작하고, write 후 `excelcli -q calculationmode calculate --session <id> --scope workbook`를 호출한 다음 `excelcli -q calculationmode set-mode --session <id> --mode automatic`로 복구한다.

선택 기반 요청의 기본 순서:

1. `excel_selection_context_mcp.get_active_selection(...)`
2. `workbook_path`, `sheet_name`, `range_a1`, `workbook_saved` 확인
3. 읽기/탐색이면 `excel` MCP로 계속 진행
4. 실제 수정이면 명시적 대상을 확정한 뒤 `excelcli`로 handoff
