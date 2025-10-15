import requests
import csv
import pandas as pd
from datetime import datetime
import json

KEY = '6252437647796d6739325153725547'
BASE_URL = "http://openapi.seoul.go.kr:8088/{key}/json/energyUseDataSummaryInfo/{start}/{end}/{year}/{month}"

def fetch_month(key: str, year: int, month: int, start: int = 1, end: int = 1000):
  url = BASE_URL.format(key=key, start=start, end=end, year=year, month=month)
  try:
    r = requests.get(url, timeout=15)
    if r.status_code != 200:
      return None
    data = r.json()
    result = data.get('RESULT') or data.get('energyUseDataSummaryInfo', {}).get('RESULT')
    # INFO-000: 정상, INFO-200: 데이터 없음(정상 흐름으로 간주)
    if isinstance(result, dict) and result.get('CODE') not in (None, 'INFO-000', 'INFO-200'):
      return None
    return data
  except requests.RequestException:
    return None



def get_year_months():
  year_months = []
  for year in range(2015, 2024+1):
    for month in range(1,12+1):
      year_months.append(f'{year}{month:02d}')
  return year_months

def is_personal(row):
  return str(row.get('MM_TYPE', '')).strip() == '개인'

def to_simple_row(row, year, month):
  return {
    'YEAR': row.get('YEAR', year),
    'MON': row.get('MON', f"{month:02d}"),
    'EUS': row.get('EUS'),
    'GUS': row.get('GUS'),
    'WUS': row.get('WUS'),
    'HUS': row.get('HUS')
  }

def collect_all():
  out = []
  for year_month in get_year_months():
    year = int(year_month[:4])
    month = int(year_month[4:])
    data = fetch_month(KEY, year, month, start=1, end=1000)
    if data is None:
      print(f"{year}-{month:02d} 수집 실패")
      continue
    rows = (data.get('energyUseDataSummaryInfo', {}) or {}).get('row', []) or []
    added = 0
    for row in rows:
      if is_personal(row):
        out.append(to_simple_row(row, year, month))
        added += 1
    print(f"{year}-{month:02d} 개인 데이터 {added}건")
  return out

def save_csv(records, path='energy_personal_2015_2024.csv'):
  try:
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
      writer = csv.DictWriter(f, fieldnames=['YEAR', 'MON', 'EUS', 'GUS', 'WUS', 'HUS'])
      writer.writeheader()
      for r in records:
        writer.writerow(r)
    print(f"저장 완료: {path}, 행 수 {len(records)}")
  except PermissionError:
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    alt = f"energy_personal_2015_2024_{ts}.csv"
    with open(alt, 'w', newline='', encoding='utf-8-sig') as f:
      writer = csv.DictWriter(f, fieldnames=['YEAR', 'MON', 'EUS', 'GUS', 'WUS', 'HUS'])
      writer.writeheader()
      for r in records:
        writer.writerow(r)
    print(f"기존 파일이 열려 있어 다른 이름으로 저장: {alt}, 행 수 {len(records)}")

def to_dataframe(records):
  return pd.DataFrame.from_records(records)

if __name__ == '__main__':
  # 원본 JSON을 월별로 받아 성공 여부만 출력
  results = []
  for ym in get_year_months():
    y = int(ym[:4]); m = int(ym[4:])
    data = fetch_month(KEY, y, m, start=1, end=1000)
    if data is None:
      print(f"{y}-{m:02d} 수집 실패")
      continue
    # 성공: RESULT 코드 확인
    result = data.get('RESULT') or data.get('energyUseDataSummaryInfo', {}).get('RESULT') or {}
    code = result.get('CODE') if isinstance(result, dict) else None
    print(f"{y}-{m:02d} 호출 성공 (CODE={code})")
    results.append({'year': y, 'month': m, 'data': data})

  print(f"성공 월 수: {len(results)}")
  if results:
    # 확인용으로 첫 성공 결과의 JSON 일부만 출력
    sample = results[0]['data']
    print(json.dumps(sample if isinstance(sample, dict) else {}, ensure_ascii=False)[:1000])