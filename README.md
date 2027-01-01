# Registration week reservation server (Python)

## Context

Coursework for the Software Laboratory I (YazLab I) course, Computer Engineering, Kocaeli University - Fall 2026, project 2. Group project (2 students).

## What it does

- Processes reservation requests with a limited number of workers under four scheduling policies: FCFS, SJF, priority with aging and Round Robin
- Deterministic millisecond simulation, plus a live mode with real threads and fine-grained locks taken in one global order (no deadlock)
- Web interface with a timeline, time scrubbing, policy comparison and live mode

## Build / run

Python 3.11 or newer, standard library only.

```
calistir.bat ornek\baslangic.json ornek\talepler.jsonl > sonuclar.jsonl
./calistir.sh ornek/baslangic.json ornek/talepler.jsonl > sonuclar.jsonl
python sunucu.py
python sunucu.py test
```

Code, comments and the interface are in Turkish; run notes are in [BENIOKU.md](BENIOKU.md).

## Notes

No API keys, tokens or credentials are used or stored in this repository. The course handout, the report and built binaries are not included.

## Authors

- [Hani Ashrafi](https://github.com/H1ashrafi)
- [Hasan Hüseyin Yüksel](https://github.com/Hasan-Huseyin-Yuksel)

## License

Free for personal, educational and research use. **Commercial use (selling, publishing the app in a store, or using it in a paid product) is not allowed without written permission.** See `LICENSE` (PolyForm Noncommercial 1.0.0).
