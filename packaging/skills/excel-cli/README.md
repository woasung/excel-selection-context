# Excel CLI Skill

이 스킬은 이 번들의 Codex 환경에서 `excelcli`를 **수정 / batch / 성능 경로**로 쓰기 위한 가이드입니다.

주요 역할:

- selection 기반 explicit write
- 명시적 file/sheet/range write
- 10개 이상 명령이 필요한 반복 작업
- bulk write, batch, calculation mode 최적화

기본 원칙:

- 현재 선택 범위 기반 요청이면 `excel_selection_context_mcp`를 먼저 사용
- 구조 파악, 요약, 탐색, 읽기 질문은 `excel-mcp` 경로가 더 자연스럽다
- 실제 workbook 변경은 `excelcli.exe`로 실행
- 저장되지 않은 workbook은 read-only

포함 항목:

- `SKILL.md`: Codex용 메인 규칙
- `references/`: CLI 상세 참조 문서

설치 위치:

- 번들 설치 시 자동으로 `~/.codex/skills/excel-cli/`에 복사됩니다.

관련 실행 파일:

- `third_party\excel-cli\excelcli.exe`

관련 MCP:

- `excel_selection_context_mcp`
- `excel`
