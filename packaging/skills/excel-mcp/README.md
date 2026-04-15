# Excel MCP Skill

이 스킬은 이 번들의 Codex 환경에서 `mcp-excel.exe`를 **분석/탐색/요약** 경로로 쓰기 위한 가이드입니다.

주요 역할:

- workbook 구조 탐색
- sheet / table / Power Query / Pivot 구조 파악
- 읽기 중심 질문과 대화형 분석
- current selection 문맥이 필요하면 `excel_selection_context_mcp` 먼저 사용

수정 경로 원칙:

- 명시적 쓰기, 대량 수정, 반복 작업, 성능 민감 작업은 `excelcli.exe` 경로를 우선 사용
- 이 스킬은 MCP 도구 탐색과 분석에 더 적합합니다

포함 항목:

- `SKILL.md`: Codex용 메인 규칙
- `references/`: MCP 분석/탐색 가이드와 제약 문서

설치 위치:

- 번들 설치 시 자동으로 `~/.codex/skills/excel-mcp/`에 복사됩니다.

관련 실행 파일:

- `third_party\excel-mcp\mcp-excel.exe`

관련 MCP:

- `excel`
- `excel_selection_context_mcp`
