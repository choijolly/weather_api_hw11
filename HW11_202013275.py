import requests
from datetime import datetime, timedelta
import json

BASE_URL = "https://apis.data.go.kr/1360000/AsosHourlyInfoService/getWthrDataList"

# ★ 발급받은 서비스키 그대로 넣기
SERVICE_KEY = "046c8c1033cba9d9254ea2600275f3a2fb84f6d097a495247e95e24ea7d7d3c2"

STN_ID = "108"  # 서울 관측소 번호

def fetch_asos(start_dt, start_hh, end_dt, end_hh, filename):
    params = {
        "serviceKey": SERVICE_KEY,
        "dataType": "JSON",
        "dataCd": "ASOS",
        "dateCd": "HR",
        "pageNo": "1",
        "numOfRows": "200",
        "startDt": start_dt,
        "startHh": start_hh,
        "endDt": end_dt,      # ← 여기 수정됨
        "endHh": end_hh,
        "stnIds": STN_ID,
    }

    resp = requests.get(BASE_URL, params=params)
    resp.raise_for_status()
    data = resp.json()

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f">>> {filename} 저장 완료!")



def main():
    # 1. 2024년 12월 4일 15~18시
    fetch_asos("20241204", "15", "20241204", "18", "asos_20241204_15_18.json")

    # 2. 2025년 6월 4일 12~16시
    fetch_asos("20250604", "12", "20250604", "16", "asos_20250604_12_16.json")

    # 3. 숙제 제출일 기준 2일 전 00~03시
    HW_DUE = "20251117"   # ← 여기만 수정!
    due = datetime.strptime(HW_DUE, "%Y%m%d")
    target = (due - timedelta(days=2)).strftime("%Y%m%d")

    fetch_asos(target, "00", target, "03", f"asos_{target}_00_03.json")


if __name__ == "__main__":
    main()
