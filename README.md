# en.rubiworkshop.com

루비워크샵 영문 사이트입니다. 빌드 과정 없는 정적 사이트로, main 브랜치 루트를 그대로 배포합니다.

- `index.html` 메인 페이지
- `images/` 사진. `lookbook-*`와 `bikes-moulton.jpg`는 축소본이므로 같은 파일명의 원본으로 교체 필요
- `fonts/` Pretendard Regular 1.3.9 (SIL Open Font License)
- `mks/` MKS 상품 페이지. `data/mks.json`을 고친 뒤 `python3 tools/build_shop.py`로 다시 생성
- `data/*.json`을 푸시하면 GitHub Actions가 새 상품 이미지를 자동으로 받아 옴
- `CNAME` en.rubiworkshop.com

## 온라인 판매
- `data/shop.json` 판매 설정: `open`(판매 켜기), 환율, 배송 국가, 배송비 표, 상품별 국내가와 재고. 고친 뒤 `python3 tools/build_shop.py`
- 달러 가격 = 국내가 / 1.1 / 환율, 1달러 단위 올림
- `worker/` 주문 서버(Cloudflare Worker). 금액은 모두 서버에서 계산. 확인: `cd worker && node --test`
- `worker/catalog.json`은 자동 생성 파일. 가격이나 재고를 바꾸면 Worker도 다시 배포해야 함
- `ratesArePlaceholder`가 `true`이면 실제 결제가 막힘. FedEx 계약 요금으로 바꾼 뒤 `false`
- PayPal 키와 FedEx 고객번호는 저장소에 넣지 않음 (공개 저장소)
