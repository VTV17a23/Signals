# CryptoSignal Lab

Локальный движок технического анализа для крипто-фьючерсов. Первый MVP ориентирован на Bitunix Futures, но ядро не привязано к бирже: данные, индикаторы, market structure, свечные паттерны и scoring разделены.

## Что уже есть

- Bitunix Futures REST provider для исторических свечей.
- Локальный расчет индикаторов без внешних зависимостей.
- Multi-timeframe scoring: вероятности LONG / SHORT / NEUTRAL.
- Пояснения, какие факторы дали итоговый сигнал.
- Offline sample mode для проверки без сети.

## Быстрый запуск

```bash
python -m cryptosignal_lab analyze --symbol BTCUSDT --timeframes 15m 1h 4h
```

Если сеть недоступна или хочется проверить движок без реальных данных:

```bash
python -m cryptosignal_lab analyze --symbol BTCUSDT --timeframes 15m 1h 4h --sample
```

JSON-вывод:

```bash
python -m cryptosignal_lab analyze --symbol ETHUSDT --timeframes 1h 4h --format json
```

Локальный GUI:

```bash
python -m cryptosignal_lab.web --host 127.0.0.1 --port 8765
```

После запуска открой:

```text
http://127.0.0.1:8765
```

Тесты:

```bash
python -m unittest discover -s tests
```

## Архитектура

```text
cryptosignal_lab/
  data/bitunix.py   - публичные свечи Bitunix Futures
  data/sample.py    - детерминированные тестовые свечи
  indicators.py     - EMA/SMA/RSI/MACD/ADX/Ichimoku/ATR/VWAP/etc.
  patterns.py       - свечи, swing highs/lows, BOS/CHoCH, уровни
  scoring.py        - веса сигналов и итоговая вероятность
  analyzer.py       - orchestration по одному или нескольким таймфреймам
  cli.py            - консольный интерфейс
```

## Важное

Это аналитический инструмент, а не финансовая рекомендация и не автотрейдер. Следующий логичный шаг после MVP: добавить backtesting, больше данных по futures market context (funding/open interest), FastAPI-localhost и GUI.
