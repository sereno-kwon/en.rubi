# en.rubiworkshop.com

루비워크샵 영문 사이트입니다. 빌드 과정 없는 정적 사이트로, main 브랜치 루트를 그대로 배포합니다.

- `index.html` 메인 페이지
- `images/` 사진. `lookbook-*`와 `bikes-moulton.jpg`는 축소본이므로 같은 파일명의 원본으로 교체 필요
- `fonts/` Pretendard Regular 1.3.9 (SIL Open Font License)
- `mks/` MKS 상품 페이지. `data/mks.json`을 고친 뒤 `python3 tools/build_shop.py`로 다시 생성
- `data/*.json`을 푸시하면 GitHub Actions가 새 상품 이미지를 자동으로 받아 옴
- `CNAME` en.rubiworkshop.com
