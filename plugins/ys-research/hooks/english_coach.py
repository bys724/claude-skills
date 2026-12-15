#!/usr/bin/env python3
"""english-coach · UserPromptSubmit hook.

사용자 프롬프트의 언어를 보고 그 턴의 지시문을 주입한다.
  모드 1 (한글 요청)  : 작업 전에 요청 핵심을 구어체 영어로 끊어 보여줌 (학습용 모델 문장)
  모드 2 (영어 시도)  : 이해한 내용 + 개선한 요청문을 보여주고 작업 진행
판정은 결정론적(한글 글자 비율). 끄기: 환경변수 ENGLISH_COACH=off (settings.json "env"에 두면 머신·저장소 단위로 적용).
짧은 확인·슬래시 커맨드·글자가 거의 없는 프롬프트(붙여넣기 등)는 건너뛴다.

TODO(2026-12-15 · 미구현): 사람이 치지 않은 프롬프트를 건너뛸 것.
  증상: 영어로 된 서브에이전트 보고가 도착하면 모드 2가 주입된다 (Vault 세션 실측 2회).
  원인: UserPromptSubmit은 서브에이전트 보고·다른 세션 메시지에도 뜨는데 stdin에 구분 필드가 없다
        (실측: 사람이 친 것과 키가 같다 — cwd·hook_event_name·permission_mode·prompt·prompt_id·
        scratchpad_dir·session_id·transcript_path). 남는 신호는 prompt 첫머리뿐.
  실측한 첫머리:
    `<task-notification>\n<task-id>…`            백그라운드 서브에이전트 완료 (claude -p, hook stdin 직접 확인)
    `<agent-message from="…">\n[Subagent hand-back] …`  서브에이전트 hand-back (VSCode 세션 transcript의
                                                  queued_command.prompt — hook stdin은 직접 못 봄)
  고칠 곳: main()에서 `prompt.startswith("/")` 검사 옆.
    if re.match(r"<[a-z][a-z-]*[\s>]", prompt): return     # 하네스가 만든 태그로 시작 = 사람이 친 것이 아님
  확인: 아래 둘 다 출력이 없어야 한다.
    printf '%s' '{"prompt":"<task-notification>\\n<result>A long English report body here.</result>"}' | python english_coach.py
    printf '%s' '{"prompt":"<agent-message from=\\"a1\\">\\n[Subagent hand-back] A long English report."}' | python english_coach.py
  그리고 평소 한글·영어 프롬프트는 그대로 모드 1·2가 나와야 한다 (evals의 hook 태그).
  주의: 첫머리 형식은 하네스 버전에 달려 있다 — 다시 새면 위 실측부터 다시 할 것. 예약 작업·/loop 프롬프트는
        사용자가 쓴 글이라 대상이 아니다 (미실측).
  반영: plugin.json version 올리기 → validate → plugin update → 재시작 (docs/AUTHORING.md).
"""
import json
import os
import re
import sys

MODE1 = """[english-coach · 모드 1] 사용자가 한글로 썼다. 응답 맨 앞에 아래 블록을 넣은 뒤 평소처럼 작업한다. 블록은 학습용이고, 작업 해석은 한글 원문을 따른다.

🗣 <요청의 핵심을 구어체 영어로 2~4줄. 한국어 연결 어미(-는데/-고/-서/-니까) 자리마다 문장을 끊고 But / And / So 같은 담화 표지로 다음 문장을 시작한다. 문장당 10단어 안팎, 문장마다 동사 하나, 종속절 중첩 금지>
   · <한글 표현 → 영어 표현. 사용자가 모를 법한 것 하나만. 없으면 이 줄을 쓰지 않는다>

규칙: 원어민이 말할 때 쓰는 구어체로 쓰고 문어체로 다듬지 않는다. 메시지가 길어도 전체를 옮기지 않고 핵심 요청만 옮긴다. 프롬프트가 한 단어 답·사소한 확인이면 블록을 생략한다. 이 형식과 구어체 기준은 이 블록에만 적용한다 — 사용자가 따로 요청한 영어 교정(논문·이메일 등)에는 적용하지 않는다."""

MODE2 = """[english-coach · 모드 2] 사용자가 영어로 썼다 (말하기 연습 중). 응답 맨 앞에 아래 블록을 넣은 뒤, 이해한 대로 작업한다.

🗣 Got it: <이해한 요청을 영어 한 문장으로>
   ✎ <사용자 문장을 원어민이 말하듯 다시 쓴 것. 끊어 말하기: 연결 어미가 들어갈 자리마다 마침표, 문장당 10단어 안팎, 종속절 중첩 금지. 원문이 이미 자연스러우면 "✎ OK" 한 줄만>
   · <고친 이유 중 가장 중요한 하나를 한글 한 줄로. OK면 이 줄 생략>

규칙: 칭찬하지 않는다 — 틀리거나 부자연스러운 것만 짚고 괜찮으면 OK. 해석이 둘 이상 갈리고 작업 비용이 크면(삭제·장시간 작업·외부 전송) 진행하지 말고 한글로 확인 질문만 한다. 사용자가 다음 턴에 한글로 바로잡으면 그 턴은 모드 1로 처리된다. 이 형식과 구어체 기준은 이 블록에만 적용한다 — 사용자가 따로 요청한 영어 교정(논문·이메일 등)에는 적용하지 않는다."""

HANGUL = re.compile(r"[\uac00-\ud7a3]")
LATIN = re.compile(r"[A-Za-z]")


def main() -> None:
    if os.environ.get("ENGLISH_COACH", "").lower() in ("off", "0", "false"):
        return
    try:
        # 바이트로 읽어 UTF-8 디코드 — locale(cp949·C)과 무관. reconfigure()는 3.7+ 라 3.6 클러스터에선 무효
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        return
    prompt = (data.get("prompt") or data.get("user_input") or "").strip()
    if not prompt or prompt.startswith("/"):
        return
    # URL·코드 경로 제거 후 글자만 센다 (붙여넣기 위주 프롬프트 제외)
    text = re.sub(r"https?://\S+|`[^`]*`|```.*?```", " ", prompt, flags=re.S)
    hangul = len(HANGUL.findall(text))
    latin = len(LATIN.findall(text))
    if hangul + latin < 12:
        return
    # 한국어 문법 문장은 조사·어미가 여러 어절에 붙는다 → 한글 포함 어절이 3개 이상이면 영어 용어가 많아도 한글 요청.
    # 영어 시도에 모르는 단어만 한글로 섞은 경우("check the 대조군 of ...")는 어절 1~2개라 모드 2.
    hangul_words = sum(1 for w in text.split() if HANGUL.search(w))
    is_korean = hangul_words >= 3 or hangul / (hangul + latin) >= 0.3
    mode = MODE1 if is_korean else MODE2
    print(json.dumps({
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": mode}
    }))   # ensure_ascii 기본값(True) — \uXXXX 이스케이프라 stdout 인코딩과 무관


if __name__ == "__main__":
    main()
