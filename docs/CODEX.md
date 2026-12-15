# Codex(GPT) 병용

Claude Code와 Codex를 함께 쓰는 방식과 워크스테이션 세팅 (2026-12-15 확정 · 이 날 Mac에 적용).

## 역할

- **Claude = 작성자**: 파일을 쓰고 고치고 커밋한다.
- **GPT(Codex) = 검토자 · 논의 상대**: 읽고, 문제를 짚고, 아이디어를 함께 따진다. 파일을 고치지 않는다.
- Vault와 저장소 모두 같다. 다른 것은 도구뿐이다.

| 자리 | GPT를 쓰는 방법 | 도구 |
|---|---|---|
| 저장소 — 커밋 전 검토 | Claude Code에서 `/codex:review` · `/codex:adversarial-review` | 플러그인 |
| 저장소 — 아이디어 논의 | 그 저장소에서 Codex를 직접 열어 대화 (VSCode 확장 또는 `codex`) | 없음 |
| Vault | 폴더의 `AGENTS.md` 규칙 + 호출문 복사 (정본: Vault `Projects/Self-Cancellation/AGENTS.md`) | 없음 — 플러그인 끔 |

규칙이 사는 곳: Claude 쪽은 유저 `CLAUDE.md` 「GPT(Codex) 병용」 절(`templates/user/CLAUDE.md`), GPT 쪽은 `~/.codex/AGENTS.md`(`templates/codex/AGENTS.md`).

## 워크스테이션 세팅

dev 세션을 돌리는 기기에만 한다. Node 18.18 이상이 필요해 mrg 클러스터(node v10)는 대상이 아니다. 로그인이 대화형이라 `setup-workstation.sh`에는 넣지 않았다 — 아래를 손으로 한 번.

```bash
# 1. Codex CLI + 로그인 (VSCode Codex 확장으로 이미 로그인했으면 ~/.codex/auth.json을 같이 써서 login 불필요)
npm install -g @openai/codex
codex login status || codex login

# 2. Claude Code 플러그인 (유저 스코프)
claude plugin marketplace add openai/codex-plugin-cc
claude plugin install codex@openai-codex

# 3. GPT 쪽 역할 규칙 (이미 있으면 덮지 말고 diff)
cp templates/codex/AGENTS.md ~/.codex/AGENTS.md
```

4. `~/.claude/settings.json`의 `permissions.deny`에 `"Agent(codex:codex-rescue)"` 추가 (이유는 아래 「막아 둔 것」)
5. `~/.claude/CLAUDE.md`에 템플릿의 「GPT(Codex) 병용」 절 반영
6. Vault가 있는 기기는 Vault 폴더에서 `claude plugin disable codex@openai-codex --scope local` — Vault는 git 저장소가 아니라 플러그인을 쓸 수 없고, 켜 두면 매 턴 Stop hook만 돈다

확인:

```bash
node ~/.claude/plugins/cache/openai-codex/codex/*/scripts/codex-companion.mjs setup --json   # ready: true · reviewGateEnabled: false
codex exec --skip-git-repo-check "네 전역 규칙상 역할을 한 줄로"                              # "검토자 · 논의 상대"가 나오면 AGENTS.md가 읽힌 것
```

**적용 현황**: Mac (2026-12-15 · Codex CLI 0.177.4 · 플러그인 1.0.6 · 위 확인 둘 다 통과 · `/codex:review` 실사용은 아직) · ETRI camera PC (2026-12-15 · Codex CLI 0.177.4 · 플러그인 1.0.6 · 위 확인 둘 다 통과 — CLI는 nvm 경로에 설치, root 소유의 깨진 `/usr/local/bin/codex`가 남아 있어 nvm이 안 잡히는 셸에서는 그쪽이 실행됨 · `codex exec` 확인은 터미널 밖(Claude Code의 Bash 등)에서 stdin을 기다리며 멈춤 → `</dev/null`을 붙일 것). · Windows PC (2026-12-16 · Codex CLI 0.177.4 · 플러그인 1.0.6 · 위 확인 둘 다 통과 — VSCode Codex 확장의 로그인을 그대로 써서 `codex login` 불필요 · Vault 폴더에서 플러그인 끔).

## 플러그인 (`openai/codex-plugin-cc`)

Claude Code 세션 안에서 로컬 Codex CLI를 부른다 ([README](https://github.com/openai/codex-plugin-cc)). 아래는 1.0.6의 명령 파일을 직접 읽은 내용.

- `/codex:review [--base <ref>] [--wait|--background]` — 미커밋 변경(추적 안 된 파일 포함) 또는 `--base` 대비 diff. 초점 문구를 받지 않는다
- `/codex:adversarial-review [같은 플래그] [초점 문구]` — 같은 대상에 대해 접근 · 설계 선택 · 가정을 따진다. 초점 문구를 받는다
- 두 명령 모두 **사용자만 칠 수 있다**(`disable-model-invocation`). Claude에게는 "Codex 출력을 그대로 돌려주고 고치지 말라"고 지시한다 → 결과를 사용자가 읽고, 반영할 것을 Claude에게 따로 지시하는 흐름이 된다
- `/codex:status` · `/codex:result` · `/codex:cancel` — 백그라운드 검토 관리
- 검토 대상이 git diff뿐이라 Vault 노트에는 쓸 수 없다

쓰는 때: 매 커밋이 아니라 틀리면 비싼 지점 — 긴 학습을 걸기 전, 평가 · 판정 코드를 바꾼 뒤.

### 막아 둔 것

- **`codex:codex-rescue` 에이전트** — 설명이 "사용자가 요청하지 않아도 먼저 쓰라"이고 기본이 쓰기 권한(`--write`)이다. 그대로 두면 Claude가 막혔을 때 스스로 Codex에 구현을 넘긴다. 역할 분담과 반대라 `permissions.deny`의 `Agent(codex:codex-rescue)`로 막는다 (2026-12-15 실측: 이 규칙을 주면 에이전트 목록에서 빠진다). `/codex:rescue`도 함께 막힌다. 풀려면 그 한 줄을 지운다
- **review gate** (`/codex:setup --enable-review-gate`) — Stop hook으로 응답마다 Codex 검토를 돌리고 지적이 있으면 종료를 막는다. README가 긴 왕복과 한도 소진을 경고한다. 기본이 꺼짐이고 켜지 않는다
- review gate를 켜지 않아도 플러그인은 hook 셋을 등록한다: SessionStart · SessionEnd(Codex 런타임 정리), Stop(gate가 꺼져 있으면 바로 끝남)

## 지시 파일이 읽히는 조건

| | 자동으로 읽는 것 | 안 읽는 것 |
|---|---|---|
| Claude Code (2.1.277+) | `CLAUDE.md` 전부. `AGENTS.md`는 cwd와 그 위에 `CLAUDE.md`가 **하나도 없을 때만** | 둘 다 있으면 `AGENTS.md` · `AGENTS.override.md` · `.agents/` |
| Codex | `~/.codex/AGENTS.md` + 프로젝트 루트(보통 git 루트)에서 cwd까지 디렉토리당 하나. 합쳐 32 KiB(`project_doc_max_bytes`)까지 | cwd보다 아래 폴더의 것. **프로젝트 루트를 못 찾으면 cwd 것만** |

- `~/.codex/AGENTS.md`는 git 밖에서도 읽힌다 (2026-12-15 실측) — 전역 역할 규칙을 여기 두는 이유
- `CLAUDE.md`가 있는 곳에서 `AGENTS.md`를 같이 쓰려면 `CLAUDE.md`에 `@AGENTS.md` 한 줄 + 그 아래 Claude 전용 내용 — [공식 권장 꼴](https://code.claude.com/docs/en/memory). `CLAUDE.local.md`를 두면 `AGENTS.md` 자동 읽기가 꺼진다
- Vault는 git 저장소가 아니다 → Codex를 Vault 루트에서 열면 `Projects/<폴더>/AGENTS.md`는 자동으로 안 읽힌다 (2026-11-30에 겪은 것의 원인). 그래서 호출문 첫 줄에 `AGENTS.md` 경로를 적는다
- 저장소는 git이라 루트의 `AGENTS.md`가 자동으로 읽힌다. 저장소별 검토 규칙이 필요해지면 거기에 둔다 (지금은 전역 규칙만으로 충분)
- `project_root_markers` 설정 키는 루트 판정만 바꾼다 (문서 요약으로만 확인 · 기본값 미확인). cwd 아래 폴더는 여전히 안 읽는다
- 출처: [Codex AGENTS.md 문서](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

## 비대화 실행

`codex exec "<지시>"` — 기본 읽기 전용 샌드박스 · `-o <파일>`(마지막 메시지 저장) · git 밖에서는 `--skip-git-repo-check` (셋 다 2026-12-15 실행으로 확인). `--sandbox workspace-write` · `--json`은 [문서](https://learn.chatgpt.com/docs/non-interactive-mode) 요약으로만 확인.
