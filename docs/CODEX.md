# Codex(GPT) 병용 메모

Claude Code와 Codex를 같은 폴더·저장소에서 함께 쓸 때 도구 쪽에서 알아야 할 사실 (2026-12-15 공식 문서 확인). 두 에이전트 검토 규칙(작성자 · 검토자 · 사람 판정)의 정본은 Vault `Projects/Self-Cancellation/AGENTS.md` — 여기엔 규칙을 옮기지 않는다.

## 지시 파일이 읽히는 조건

| | 자동으로 읽는 것 | 안 읽는 것 |
|---|---|---|
| Claude Code (2.1.277+) | `CLAUDE.md` 전부. `AGENTS.md`는 cwd와 그 위에 `CLAUDE.md`가 **하나도 없을 때만** | 둘 다 있으면 `AGENTS.md` · `AGENTS.override.md` · `.agents/` |
| Codex | `~/.codex/AGENTS.md` + 프로젝트 루트(보통 git 루트)에서 cwd까지 디렉토리당 하나. 합쳐 32 KiB(`project_doc_max_bytes`)까지 | cwd보다 아래 폴더의 것. **프로젝트 루트를 못 찾으면 cwd 것만** |

- `CLAUDE.md`가 있는 곳에서 `AGENTS.md`를 같이 쓰려면 `CLAUDE.md`에 `@AGENTS.md` 한 줄 + 그 아래 Claude 전용 내용 — [공식 권장 꼴](https://code.claude.com/docs/en/memory). `CLAUDE.local.md`를 두면 `AGENTS.md` 자동 읽기가 꺼진다
- Vault는 git 저장소가 아니다 → Codex를 Vault 루트에서 열면 `Projects/<폴더>/AGENTS.md`는 자동으로 안 읽힌다 (2026-11-30에 겪은 것의 원인). 대응은 둘 중 하나: 호출문 첫 줄에 `AGENTS.md` 경로를 적는다(현행 — 어디서 열어도 통함), 또는 그 폴더를 cwd로 연다(자동으로 읽히지만 호출문의 Vault 루트 기준 경로를 바꿔야 함)
- `project_root_markers` 설정 키는 루트 판정만 바꾼다 (문서 요약으로만 확인 · 기본값 미확인). cwd 아래 폴더는 여전히 안 읽으므로 위 문제의 해결책이 아니다
- 출처: [Codex AGENTS.md 문서](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

## 공식 플러그인 `openai/codex-plugin-cc`

Claude Code 세션 안에서 로컬 Codex CLI를 부른다 ([README](https://github.com/openai/codex-plugin-cc)). **미설치 · 도입 결정 없음.**

```
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

- `/codex:review` — 미커밋 변경 또는 `--base <ref>` 대비 diff. 초점 문구를 받지 않는다
- `/codex:adversarial-review` — 같은 대상 + 초점 문구 (설계 선택·트레이드오프를 따지는 검토). 둘 다 읽기 전용
- `/codex:rescue` 작업 위임 · `/codex:transfer` 현재 세션을 Codex 스레드로 넘김 · `/codex:status`·`result`·`cancel` 백그라운드 작업 관리
- 검토 대상이 git diff뿐이다 → **Vault 노트 검토에는 못 쓴다.** 맞는 자리는 실험 저장소 dev 세션의 커밋 전 코드 검토
- 결과가 Claude 세션으로 바로 들어온다 — `review.md`를 사람이 읽고 수용할 지적을 고르는 구조와 다르다
- review gate(`/codex:setup --enable-review-gate`)는 Stop hook으로 응답마다 Codex 검토를 돌리고 지적이 있으면 종료를 막는다. README가 긴 왕복과 한도 소진을 경고한다. 에이전트끼리 왕복시키지 않는다는 원칙과 반대 방향

## 비대화 실행

`codex exec "<지시>"` — 기본 읽기 전용 샌드박스 · `--sandbox workspace-write` · `-o <파일>`(마지막 메시지 저장) · `--json` · git 밖에서는 `--skip-git-repo-check` ([문서](https://learn.chatgpt.com/docs/non-interactive-mode) — 플래그는 요약으로만 확인, 쓰기 전에 `codex exec --help`로 대조).
