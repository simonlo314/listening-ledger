# Listening Ledger

A reference CLI for app developers testing how interval-based listening totals handle duplicates, overlap, and local day boundaries. The example data is entirely synthetic. The code is standalone; it reads a local CSV, not Apple Health, and sends nothing over the network.

## Run

Python 3.11+ and the system IANA time-zone database are required.

```sh
python3 listening_ledger.py fixtures/sample.csv --zone Asia/Taipei
python3 -m unittest -v
```

The synthetic example has 1,800 raw device-seconds and 1,080 after merging. It splits Demo A into 300 seconds on Jan 1 and 660 seconds on Jan 2; Demo B has 120 seconds on Jan 2.

## Contract

- CSV columns: `device,start,end`. Use a stable, anonymized headset identifier (not a source phone name) and ISO 8601 timestamps with offsets.
- Treat sessions as half-open intervals. Exact duplicate rows and overlapping or touching intervals for the same identifier are merged. Different devices remain separate; summed device time is not a person's elapsed listening time.
- Measure elapsed duration in UTC, then assign it to local calendar days. A gap between two intervals is unobserved time, not proof of missing data.
- This is not a HealthKit importer, exposure/noise calculator, or source-of-truth for billing or compliance. Use synthetic or anonymized inputs; never share personal listening history in an issue.

## 繁體中文

給做耳機或其他區間式紀錄的開發者使用：用合成資料檢查跨裝置重複、區間重疊、跨午夜和夏令時間。不同耳機的時間不會互相抵銷，紀錄空白也不等於漏資料。上面的指令可跑示例與測試。
