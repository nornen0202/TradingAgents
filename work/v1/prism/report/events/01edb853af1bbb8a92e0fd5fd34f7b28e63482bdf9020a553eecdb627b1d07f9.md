# 12월 5일 PRISM 리서치 델타

**정제 소스 정상.** 생산기 성공 07:51:04 KST. 검증 범위는 12월 5일 02:41:37–07:41:36 KST이며, 주식 신호는 12월 4일 미국장 관찰을 포함합니다. 24건 전송, 신규 24건, 수정 0건, 중복 제외 0건, 생략 0건.

- **ETON** 당일 장중 강세 관찰 → 관심 → 미국주식 신규 매수 표기 → 같은 채널 모의 보유. 12월 4일(ET) 확정 종가·거래량과 SEC 공시, 제품 매출 추세를 우선 대조. (stock_ai_agent:18406, stock_ai_agent:18412, stock_ai_agent:18414, stock_ai_agent:18417, stock_ai_agent:18421)
- **VRSN** 05:46 KST 비중 확대 문구와 정규화 UNKNOWN이 엇갈림. 이후 모의 보유와 함께 읽고, 조정 일봉으로 눌림과 지지 회복 조건을 확인. (stock_ai_agent:18417, stock_ai_agent:18420, stock_ai_agent:18421)
- **MRNA** 관심·장중 상승 관찰 뒤 모멘텀과 기본 요건 미충족으로 미진입. 확정 종가·거래량 및 SEC 공시와 기업 IR의 임상·상업화 일정 확인. (stock_ai_agent:18404, stock_ai_agent:18405, stock_ai_agent:18411, stock_ai_agent:18415)
- **INGM** 관심과 장중 거래량 증가 관찰 뒤 점수 부족·채널 내 기술주 집중으로 미진입. 확정 거래량과 거래소·기업 공시를 확인하고 자체 섹터 한도는 별도로 적용. (stock_ai_agent:18404, stock_ai_agent:18407, stock_ai_agent:18413, stock_ai_agent:18416)

## 자료별 반영

- **미국 주식 채널 표기** ETON 신규 매수, MRNA·INGM 미진입, VRSN 비중 확대 문구를 공식 근거 확인 순서에만 반영합니다. 같은 채널의 얼럿·차트·스냅샷은 하나의 출처입니다. 게시물 점수와 장중 가격 및 채널 슬롯을 자체 확신도·주문 가격·운용 비중으로 옮기지 않습니다.
- **시뮬레이션** 18404는 세 종목 관심 얼럿, 18417·18421은 8개 모의 종목의 보유 스냅샷입니다. ETON·VRSN 외 PANW·AAPL·COST·INFY·AS·JMKE는 이번 두 스냅샷에서 보유 상태가 반복됩니다. BTC 데모 8건(18401–18403, 18418–18419, 18422–18424)은 주식 평가에서 제외합니다. 18403의 종료 정산은 데모 기록이며 이후 부분청산 메시지의 비용 정산은 미확정입니다.
- **기타 자료** PDF 3건(18408–18410)은 패킷에 본문이 없어 근거에서 제외했습니다. 동종업체 언급을 개별 신규 신호로 집계하지 않았습니다.

**다음 확인** 12월 7일 22:30 KST에 US 브리핑용 일봉·확정 거래량과 SEC 공시·기업 IR을 대조합니다. KR에 직접 매핑되는 근거는 없었습니다. 이번 가중치 LOW_LABELED는 검증 우선순위에만 적용하며, 순위·확신도·비중을 조정할 독립 근거는 확인되지 않았습니다. 시장·계좌·위험 관문을 유지합니다.

최근 24시간 커버리지와 별도로 정본 631개 중 이번 패킷 밖 미처리 149건, 수정 45건이 남아 있습니다. 현재 prepare는 이력 패킷을 발급하지 않습니다.

COVERAGE_RECEIPT {"event_id":"prism:f4b2df100ec5cd382880d22145389489","status":"COMPLETE","window_events":24,"transmitted_events":24,"truncated":false,"new_events":24,"revised_events":0}
MOBILE_HANDOFF {"owner":"external_github_notification_pipeline","status":"PENDING_EXTERNAL_VERIFICATION","work_sent_notification":false}