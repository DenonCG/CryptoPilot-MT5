# CryptoPilot MT5 — Guardian v3.6.1

Experimental Python automation prototype for monitoring MetaTrader 5 market data and simulating trades locally. Developed with AI assistance; no live orders are submitted.

## Features
- MetaTrader 5 Python API integration, demo-account validation and connection checks.
- M15 breakout signals using 20 previous candles and a 14-period average true range (ATR).
- Monitoring EURUSD, GBPUSD, USDJPY and XAUUSD.
- Virtual position management, nominal risk budgets and daily stopping rules.
- JSON state persistence and CSV operation logging.

## Setup
On Windows, install Python and MetaTrader 5, open a connected demo account, then run:

```sh
pip install -r requirements.txt
python guardian.py
```

Stop with Ctrl+C. Do not run multiple instances or delete the state file during a test.

## Contributions and development approach
My role included defining requirements, specifying risk controls, testing iterations in a demo environment and providing feedback on observed behavior. Code development was AI-assisted.

## Limitations
This is a rule-based prototype, not a trained AI model. It uses a fixed virtual balance of 100,000 and a server-specific time offset of 7,200 seconds. Quote checks and simulated exits are sampled every 10 seconds, so nominal risk limits can be exceeded. Commissions and additional slippage are not modeled. No profitability or production reliability is claimed. The current version has not been independently validated end-to-end for this publication.
