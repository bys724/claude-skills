# Workstation Setup Guide

> 새 워크스테이션에서 "claude-skills 세팅해줘"라고 요청받았을 때 Claude가 따르는 가이드.

## 원칙

- **사용자 계정 레벨 우선**: 플러그인·MCP는 `-s user`. 프로젝트 레벨은 그 저장소에서만 필요한 것만.
- **`~/.claude/CLAUDE.md`는 템플릿 복사본**. 심링크 금지 — 워크스테이션 실경로가 저장소 템플릿으로 역류함.
- **스킬·에이전트는 `~/.claude/skills`에 복사하지 않는다.** 플러그인으로 설치되고 갱신은 `claude plugin update`.

## 1. 저장소

```bash
git clone --recurse-submodules https://github.com/bys724/claude-skills.git
```

`vendor/mcp/nanobanana`는 MCP 서버 소스. 이미지 생성을 안 쓰는 워크스테이션은 `--recurse-submodules` 생략.

## 2. 스크립트 실행

```bash
bash scripts/setup-workstation.sh
```

하는 일 (재실행 안전):
1. CLI 확인 — PATH에 없으면 VSCode 확장 번들(`~/.vscode*/extensions/anthropic.claude-code-*/resources/native-binary`)을 찾아 씀. 2.1.2xx 미만이면 `claude update` 먼저
2. 마켓플레이스를 이 저장소 경로로 등록 → `ys-research` 플러그인 설치 (이미 있으면 update)
3. `~/.claude/skills/`·`agents/`의 옛 복사본 중 플러그인과 겹치는 것 삭제
4. `~/.claude/CLAUDE.md` 없으면 템플릿 복사
5. `~/.claude/settings.json`에 `outputStyle: ys-research:discuss` 병합 (다른 키 유지). `autoMemoryDirectory`는 템플릿에 `<Vault root>/Meta/claude-memory` placeholder로만 있어 스크립트가 건너뜀 → §3에서 수동 설정
6. MCP 등록 — arxiv-mcp-server(`uvx` 있을 때), claude-mermaid(Node 22+ 있을 때). 전제 도구가 없으면 등록하지 않고 알려줌 — 깨진 서버를 등록하면 매 세션 연결 실패

Python은 `plugins/ys-research/hooks/python.sh`가 고른다 (hook과 공용). Windows의 `python`/`python3`는 Microsoft Store 별칭이라 찾아지지만 실행이 안 되는 경우가 있어서, 실제로 실행되는 해석기(uv가 깐 `~/.local/bin/python3.X` 포함)를 찾는다.

## 3. 수동 마무리

- `~/.claude/CLAUDE.md` 맨 아래 "주요 경로" 기기별 표에서 이 기기 행 확인 (없는 기기면 템플릿 표에 행 추가 후 커밋)
- nanobanana MCP: API 키·빌드 → [docs/mcp-servers.md](docs/mcp-servers.md)
- Vault가 있으면 `~/.claude/settings.json`의 `permissions.additionalDirectories`에 Vault 경로 추가, `autoMemoryDirectory`를 `<Vault root>/Meta/claude-memory`로 (메모리는 Vault 안에 있어 Obsidian Sync로 기기 간 이동 — [docs/CROSS_DEVICE.md](docs/CROSS_DEVICE.md)) (`~/.claude.json`이 아님). **filesystem MCP 서버를 만들지 말 것** (권한 충돌·중복 — [docs/MCP_FILESYSTEM_SOLUTION.md](docs/MCP_FILESYSTEM_SOLUTION.md))
- 샌드박스: macOS(Seatbelt)·Linux(bubblewrap)는 `~/.claude/settings.json`의 `sandbox.filesystem.allowWrite`에 Vault 경로. Windows는 불필요
- Claude Code 재시작 → `/output-style`에 `ys-research:discuss`·`ys-research:research-dev`가 보이면 정상
- 영어 코치(플러그인 hook)는 설치만으로 켜진다. 한글 요청 앞에 `🗣` 블록이 뜨면 정상. 끄려면 `~/.claude/settings.json`에 `"env": {"ENGLISH_COACH": "off"}` (저장소만 끄려면 그 저장소 `.claude/settings.json`). 음성 입력은 내장 `/voice`

## 4. 실험 저장소 (프로젝트 층)

```bash
bash scripts/apply-project-dev.sh <repo-path>
```

- `.claude/settings.json`: `outputStyle: ys-research:research-dev` 병합
- `docs/STATUS.md`: 없을 때만 템플릿 생성 → **현재 상태로 채우고 커밋**
- `CLAUDE.md`: `@docs/STATUS.md` 한 줄 추가 (매 세션 상태 자동 로드)

문서·설정만 건드리므로 Vault 세션에서 여러 저장소에 일괄 적용 가능. 다른 워크스테이션은 그 저장소를 pull하면 따라온다.

**적용 현황**: source-field-alternation · action-agnostic-visual-rl (2026-09-23 적용·커밋 완료) · imitation-policy-lab (2026-11-26 olaf에서 적용·커밋 완료). 논문 저장소·Vault는 대상 아님 — 유저 기본(discuss)만 받는다.

**갱신 경로 고정**: 두 저장소의 프로젝트 층(settings.json의 스타일, STATUS.md 양식)을 바꿀 때는 **저장소에서 직접 고치지 말고** `templates/project-dev/`를 고친 뒤 이 스크립트를 재실행한다. `docs/STATUS.md` 본문만 저장소 세션이 직접 갱신한다. `.claude/`가 gitignore된 저장소는 스크립트가 경고한다 (`.claude/*` + `!.claude/settings.json`으로 풀 것).

## 5. 갱신

| 층 | 방법 |
|---|---|
| 플러그인 | `git pull` → `claude plugin update ys-research@ys-skills` (또는 setup 스크립트 재실행) → 재시작. **내용을 바꿨으면 `plugin.json`의 `version`을 올려야 update가 반영됨** (같은 버전이면 캐시 유지) |
| 유저 | `setup-workstation.sh` 재실행(settings 병합) + `~/.claude/CLAUDE.md`는 diff 보고 수동 반영 |
| 프로젝트 | `apply-project-dev.sh` 재실행 (settings 갱신, STATUS.md는 건드리지 않음) |

`~/.claude/CLAUDE.md` diff 시 **의도된 차이** = "Vault 노트 양방향 편집 가드레일"의 `<Vault root>` ↔ 실경로, "주요 경로" 머리말(템플릿 안내문 ↔ "이 사본은 X 행"). 그 외는 반영 대상.

## 5-1. 기기 간 작업 (Mac ↔ Windows)

Mac 을 끄고 Windows 로 옮겨도 같은 작업을 이어가려면 Vault **양방향 동기화** + 메모리를 Vault 안(`Meta/claude-memory/`)으로 + 저장소는 git(시작 fetch·끝 push) + 인계 노트. 현황·결정 항목·실행 순서 = [docs/CROSS_DEVICE.md](docs/CROSS_DEVICE.md) (2026-11-21 작성 · Vault 는 양 기기 Obsidian Sync 로 이미 동기화 중 · **11-21 Mac·Windows·Vault 전부 완료**; 이후는 운용 규칙만 — Vault `Meta/claude/vault-guide.md` "기기 간 작업" 절).

## 6. 선택: Advisor

결정 지점(접근 확정 전·완료 선언 전)에 상위 모델이 대화 전체를 검토하는 실험 기능. `/advisor opus`로 켬, `advisorModel` 설정으로 고정. 호출마다 비용 발생 — 기본 off, 클러스터 세션처럼 판단 실수 비용이 큰 곳에서만.

## 6-1. 선택: Codex(GPT) 병용

저장소에서 커밋 전 검토를 GPT에 맡기는 세팅 — Codex CLI · Claude Code 플러그인 · 양쪽 역할 규칙. dev 세션을 돌리는 기기에만. 절차 · 확인 · 적용 현황 = [docs/CODEX.md](docs/CODEX.md) "워크스테이션 세팅" (로그인이 대화형이라 스크립트에 넣지 않음).

## 7. 워크스테이션 케이스

- **Vault 있음 (맥북)**: `permissions.additionalDirectories` + `sandbox.filesystem.allowWrite`에 Vault 경로
  - **2026-11-21 메모리를 Vault 안으로**: `autoMemoryDirectory` = `~/LocalVault/Obsidian Vault/Meta/claude-memory` (`~/.claude/memory-shared` 삭제). Obsidian Sync가 Windows로 함께 옮긴다 — [docs/CROSS_DEVICE.md](docs/CROSS_DEVICE.md)
  - **2026-11-17 플러그인 전환 적용**. Homebrew `claude`(2.0.31)는 `plugin` 명령이 없어 `brew upgrade --cask claude-code` 먼저. 환경변수(`~/.zshenv`의 `NANOBANANA_API_KEY` 등)를 바꾸면 **VSCode를 Cmd+Q로 완전 종료** 후 재실행 — 확장 재시작·창 리로드는 본체가 처음 읽은 env를 그대로 물려받아 MCP 서버에 안 보인다. `autoMemoryDirectory`를 공유 디렉토리로 바꾸면 기존 `~/.claude/projects/<slug>/memory/`는 **자동 이관되지 않는다**(공식 문서 확인) — 파일을 복사하고 MEMORY.md 인덱스를 합칠 것 (맥북은 6 프로젝트 46건 이관)
- **Vault 없음 (리눅스 클러스터 PC)**: 두 항목 비움. 설계 관찰은 저장소 `docs/VAULT_SYNC_TODO.md`에 기록 (Vault 세션이 반영)
  - **mrg 클러스터 한정**: `claude` CLI가 PATH에 없다 — VSCode 확장 번들(`~/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary`)을 PATH에 넣어야 2단계 스크립트가 돈다. node v10·`uv` 없음 → 스크립트가 `arxiv-mcp-server`·`claude-mermaid` 등록을 건너뜀 (논문·다이어그램 워크플로우는 이 워크스테이션 담당이 아니라 실무 지장 없음). Vault 없음 → `autoMemoryDirectory`는 `~/.claude/memory-shared` 유지 (2026-11-22 v1.3.1 적용)
- **Windows PC** (2026-11-15 적용): CLI는 VSCode 확장 번들만 있음 → 스크립트가 자동으로 찾음. Python은 uv 관리본(`~/.local/bin/python3.15`)만 실제 동작 — `python`/`python3`는 Store 별칭. uv·Python을 막 설치했다면 **VSCode를 완전히 재시작**해야 새 PATH가 Claude Code·MCP에 보인다 (안 하면 arxiv MCP가 `uvx`를 못 찾아 연결 실패). Node 26 LTS(winget) · nanobanana MCP 등록(키는 유저 환경변수). Vault: `C:/Users/bys72/Obsidian/vault_YS`
- **SSH로 Vault 접근**: ssh-mcp 설정, 로컬 임시 노트 `~/temp-notes/`
