# 과제2 · 에이전트와 함께 만드는 URL 단축기

2026-2 **고급알고리즘**(SIT2001-01) 과제2의 **시작 저장소**입니다.
채팅창에 묻고 복사·붙여넣기 하던 방식에서 벗어나, Codespace 안의 에이전트가
저장소를 읽고, 파일을 고치고, 테스트를 직접 돌리게 하는 방법을 익힙니다.

- 과제 안내: [lec-algorithm.github.io/lecture/article/hw2-2026](https://lec-algorithm.github.io/lecture/article/hw2-2026/)
- 수업 슬라이드: [lec-algorithm.github.io/lecture/slides/hw2-2026](https://lec-algorithm.github.io/lecture/slides/hw2-2026/)
- 해시 테이블 복습: [주제 08 해시 테이블](https://lec-algorithm.github.io/lecture/course/topic-08-hashing/)

## 시작하기

1. 이 저장소 상단의 **Use this template** → **Create a new repository**
2. 저장소 이름은 `algorithms-hw2`처럼 정합니다. 공개(Public)로 만듭니다.
3. 만들어진 **내 저장소**에서 **Code** → **Codespaces** 탭 → **Create codespace on main**
4. 왼쪽 막대의 Copilot 아이콘을 눌러 채팅 창을 열고, 창 아래쪽에서 **Agent** 모드를 고릅니다.

## 들어 있는 것

| 파일 | 하는 일 |
| --- | --- |
| `SPEC.md` | 명세 틀. 에이전트가 초안을 쓰고 **본인이 고칩니다** |
| `src/` · `tests/` · `experiments/` | 비어 있습니다. 수업에서 채웁니다 |
| `tools/catchup.sh` | 수업 중 놓친 단계를 따라잡는 스크립트 |
| `Makefile` | `make test` · `make serve` · `make experiment` |

정답 코드는 들어 있지 않습니다. 에이전트는 작업 공간의 파일을 읽으므로, 정답이
옆에 있으면 그대로 베껴 와서 연습이 되지 않습니다.

## 명령

컨테이너 안(Codespaces 터미널)에서 실행합니다.

| 하고 싶은 것 | 명령 |
| --- | --- |
| 테스트 | `make test` |
| 웹 서버 (포트 8000) | `make serve` |
| 체이닝·선형 탐지 비교 실험 | `make experiment` |
| 놓친 단계 따라잡기 | `sh tools/catchup.sh <단계 번호>` |

외부 라이브러리는 쓰지 않습니다. Python 표준 모듈만으로 충분합니다.

## URL 단축 웹 서비스

`make serve`를 실행하면 기존 개별 체이닝 방식으로 포트 8000에서 서비스를
시작합니다. 선형 탐지 방식은 `make serve METHOD=linear`로 실행합니다.
`/`에서 URL을 입력해 단축하고, 만들어진 링크를 열면 원래 URL로 이동합니다.
`/table`에는 선택한 방식의 내부 구조와 펼쳐 볼 수 있는 호너 해시 계산 과정이
표시됩니다. 선형 탐지 화면은 모든 칸과 최초 해시 인덱스, 실제 탐색 순서·횟수,
최종 저장 위치를 보여 줍니다. 프록시를 통과하는 경우
`X-Forwarded-Host`와 `X-Forwarded-Proto`를 사용해 외부에서 열 수 있는 링크를
만듭니다.

`make experiment`는 6단계 개별 체이닝 실험과 추가 과제의 체이닝·선형 탐지
비교를 모두 실행합니다. 기존 결과는 `experiments/results.csv`와
`experiments/results.svg`에, 비교 결과는 `experiments/comparison.csv`와
`experiments/comparison.svg`에 저장됩니다.

## 로컬에서 하기

```sh
git clone https://github.com/<본인 계정>/<내 저장소>.git
cd <내 저장소>
docker compose up -d
docker compose exec lab bash
```

**이후 모든 `docker compose` 명령은 이 폴더에서 칩니다.**
