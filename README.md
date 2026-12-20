# RA Watch 설치 방법 (처음 하는 분용, 약 20분)

1. github.com 가입 후 오른쪽 위 + → New repository. 이름 `ra-watch`, Public 선택, Create.
2. 새 저장소 화면에서 "uploading an existing file" 링크 클릭 → 압축을 푼 폴더 안의 파일 전체를 드래그해 올립니다.
   (`.github` 폴더는 숨김 폴더라 안 보이면 저장소의 Add file → Create new file 에서
   파일명에 `.github/workflows/update.yml` 을 입력하고 내용을 붙여넣으세요.) Commit changes.
3. Settings → Pages → Branch: `main` / `/ (root)` → Save. 1~2분 뒤 사이트 주소가 표시됩니다.
4. Actions 탭 → update-feed → Run workflow 로 첫 수집을 실행합니다. 이후 매일 오전 7시(KST) 자동 실행됩니다.
5. 수집 실패 출처가 있으면 사이트 상단에 표시됩니다. Actions 실행 로그에서 어느 출처인지 확인하고 sources.json 의 URL을 고치세요.

## 날짜(달력·D-day)가 채워지는 방식
- FDA 규칙(Federal Register)은 의견 마감일·시행일이 구조화되어 있어 자동으로 채워집니다.
- 식약처는 RSS 제목·요약에서 "의견 ~까지", "시행" 근처 날짜를 찾습니다. 못 찾으면 비어 있으므로
  `data/manual.json` 에 해당 규정을 직접 추가하세요(링크가 같으면 자동 수집 항목을 덮어씀).
- 날짜는 참고용입니다. 반드시 링크의 원문(공고문, 부칙)으로 확인하세요.

## 출처 추가·변경
`sources.json` 에 한 줄 추가하면 됩니다. 식약처 RSS 목록: https://mfds.go.kr/www/rss/list.do ,
EMA: https://www.ema.europa.eu/en/news-event/rss-feeds
