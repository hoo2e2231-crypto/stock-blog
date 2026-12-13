# 쉬운 주식 해석 (블로그형 1단계)

국내 주식(코스피·코스닥) 관심 종목을 매일 자동으로 분석해, 주가 흐름의 방향을 쉬운 말로 풀어 주는 블로그예요.
매수·매도 시점은 알려주지 않고, "지금 분위기가 어느 쪽인지"만 보여줘요.

## 1. 화면부터 보기 (인증키 없이)
1. `demo-site/index.html` 파일을 더블클릭하면 브라우저에서 바로 열려요. (가짜 데이터)
2. 직접 만들어 보려면 아래 명령을 실행해요.
```
pip install -r requirements.txt
python src/build_site.py --demo
```
결과는 `site/index.html`에 생겨요.

## 2. 실제 데이터로 운영하기
1. 공공데이터포털(data.go.kr)에 가입하고 **'금융위원회_주식시세정보'** 활용신청을 해요. (자동 승인)
2. 마이페이지에서 **일반 인증키**를 복사해요.
3. GitHub에 새 저장소를 만들고 이 폴더 전체를 올려요.
4. 저장소 Settings → Secrets and variables → Actions → New repository secret
   - 이름: `DATA_GO_KR_KEY` / 값: 복사한 인증키
5. 저장소 Settings → Pages → Source를 **GitHub Actions**로 바꿔요.
6. Actions 탭 → '매일 분석 후 블로그 갱신' → Run workflow. 몇 분 뒤 블로그 주소가 열려요.

이후에는 평일 오후 3시(한국시간)에 자동으로 갱신돼요.

## 3. 내가 고치는 곳 (관리자 역할)
| 바꾸고 싶은 것 | 고칠 파일 |
|---|---|
| 분석할 종목 추가·삭제 | `config/watchlist.yaml` |
| 블로그 이름·소개·안내 문구 | `config/settings.yaml`의 `site` |
| 배경색·글자색·글자 크기(13pt) | `config/settings.yaml`의 `design` |
| 상승/하락 판정 기준·점수 비중 | `config/settings.yaml`의 `analysis` |
| 화면 모양 | `src/templates/` |

GitHub 웹 화면에서 파일을 열고 연필 아이콘으로 고친 뒤 저장하면, 다음 실행 때 반영돼요.

## 4. 알아둘 점
- 공공데이터는 실시간이 아니라 **영업일 종가 기준**이고, 기준일 다음 영업일 오후에 갱신돼요.
- 색은 한국 증시 관례를 따랐어요. 상승·호재는 빨강, 하락·악재는 파랑이에요.
- 지금은 **주가 흐름만** 분석해요. 뉴스·공시 기반 호재/악재 해석은 2단계에서 붙여요.
- `site/data/latest.json`은 나중에 앱으로 확장할 때 그대로 쓸 수 있는 분석 결과예요.

## 폴더 구조
```
config/      watchlist.yaml, settings.yaml   ← 여기만 고치면 돼요
src/         data_source.py (시세 수집) · analyzer.py (점수 계산) · build_site.py (사이트 생성) · templates/
tests/       분석 로직 자동 테스트 (python -m pytest)
.github/     매일 자동 실행 설정
demo-site/   인증키 없이 바로 볼 수 있는 미리보기
```
