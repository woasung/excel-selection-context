# Excel CLI Skill

이 스킬은 이 번들의 Codex 환경을 위한 `excelcli` 가이드입니다.

핵심 역할:

- 현재 선택 범위 기반 요청이면 `excel_selection_context_mcp`를 먼저 사용
- 실제 workbook 변경은 `excelcli.exe`로 실행
- 긴 작업은 `excelcli -q batch`
- 저장되지 않은 workbook은 read-only

이 스킬은 upstream `excel-cli` skill을 기반으로 하지만, 이 번들의 selection-aware 워크플로우에 맞게 단순화되었습니다.

포함 항목:

- `SKILL.md`: Codex용 메인 규칙
- `references/`: upstream CLI 상세 참조 문서

설치 위치:

- 번들 설치 시 자동으로 `~/.codex/skills/excel-cli/`에 복사됩니다.

관련 실행 파일:

- `third_party\excel-cli\excelcli.exe`

관련 MCP:

- `excel_selection_context_mcp`
