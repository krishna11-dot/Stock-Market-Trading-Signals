# Stock Signal Prediction System

A modular, transparent baseline system for generating BUY/SELL/HOLD trading signals by predicting stock price trends using ARIMA time series modeling.

## Project Purpose

Build a simple, interpretable engine that generates trading signals for Indian stocks by predicting **directional price movements** (not exact values). This is a **baseline system** designed to establish what's achievable with price history alone, before adding complexity with machine learning features.

**Key Philosophy**: Start simple, understand limitations, iterate intelligently.

---

## Success Criteria

### Technical Metrics (Model Quality)
- ✅ **Direction Accuracy**: >55% (predict UP/DOWN correctly)
- ✅ **MAE**: <3% (Mean Absolute Error on returns)
- ✅ **Model Stability**: Runs without errors on 3 Indian stocks

### Business Metrics (Profitability)
- ✅ **Win Rate**: >52% (profitable trades)
- ✅ **Total Return**: Positive (beat 0%)
- ✅ **Max Drawdown**: <25% (risk control)
- ✅ **Benchmark**: Beat Buy-and-Hold strategy

**Current Status**: ✅ **Production Backend Running** - ARIMA models integrated with FastAPI + PostgreSQL + Automated Scheduler

---

## 🚀 Backend System (NEW)

**Production-Ready REST API** for accessing trading signals with automated daily analysis.

### Quick Start
```bash
# 1. Start PostgreSQL database (pgAdmin or command line)
# 2. Activate virtual environment
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux

# 3. Start backend server
python start_backend.py

# 4. Access API
# - API Endpoints: http://localhost:8001
# - Documentation: http://localhost:8001/api/docs
# - Latest Signals: http://localhost:8001/api/signals/latest
```

### Backend Architecture
```
┌─────────────────────────────────────────────┐
│           BACKEND SYSTEM                    │
│  FastAPI + PostgreSQL + APScheduler         │
├─────────────────────────────────────────────┤
│  ┌────────────┐  ┌──────────────┐          │
│  │  REST API  │◄─┤  PostgreSQL  │          │
│  │  (api.py)  │  │ (760 signals)│          │
│  └─────┬──────┘  └──────────────┘          │
│        │                                     │
│        ├─► Automated Daily Analysis (9:15AM)│
│        │   • Fetch stock data (yfinance)    │
│        │   • Train ARIMA models             │
│        │   • Generate BUY/SELL/HOLD signals │
│        │   • Save to database               │
│        │                                     │
│        └─► API Endpoints                    │
│            • GET /api/signals/latest        │
│            • GET /api/signals/{symbol}      │
│            • POST /api/analysis/trigger     │
└─────────────────────────────────────────────┘
                    ↓
          React Frontend (Coming Soon)
```

### Technology Stack
| Component | Technology | Why? |
|-----------|-----------|------|
| **Web Framework** | FastAPI | Async support, 3x faster than Flask, auto API docs |
| **Database** | PostgreSQL | ACID compliance, concurrent access, 760 signals stored |
| **Scheduler** | APScheduler | Daily analysis at 9:15 AM IST, async-compatible |
| **Server** | Uvicorn | ASGI server for async applications |

### Current Database
- **760 trading signals** stored
- **3 stocks**: RELIANCE.NS, TCS.NS, INFY.NS
- **253 signals per stock** (historical predictions)
- **Fields**: Symbol, Date, Signal (BUY/SELL/HOLD), Predicted Return, Confidence, Metadata

### 📚 Detailed Documentation
Comprehensive guides for understanding and explaining the system:

**System Understanding:**
- **[Backend Architecture](docs/BACKEND_ARCHITECTURE.md)** - System design, components, data flow, technology choices
- **[Backend Files Reference](docs/BACKEND_FILES_REFERENCE.md)** - What each file does, logs, startup sequence
- **[Database & SQL Queries](docs/DATABASE_QUERIES.md)** - Schema, queries, connection pooling, indexes

**Practical Guides:**
- **[Debugging Journey](docs/DEBUGGING_JOURNEY.md)** - Real errors we faced and how we fixed them
- **[Commands Reference](docs/COMMANDS_REFERENCE.md)** - All backend commands (start, stop, test, debug)
- **[GitHub Setup](docs/GITHUB_SETUP.md)** - Complete guide to push code to GitHub

**Interview Prep:**
- **[Interview Guide](docs/INTERVIEW_GUIDE.md)** - Q&A, nuances, concepts, real-world scenarios

**Perfect for**:
- Understanding the system deeply (what it does and WHY)
- Preparing for technical interviews
- Debugging issues (actual errors and solutions)
- Learning production best practices
- Pushing code to GitHub

---

## Architecture

### ARIMA Analysis Pipeline

```
┌──────────────────────────────────────────────────────────────────┐
│                    STOCK SIGNAL PREDICTION SYSTEM                 │
│                         (Modular Pipeline)                        │
└──────────────────────────────────────────────────────────────────┘

 INPUT: Stock symbols, date range
   │
   ├─► [1] DATA LOADING (data_loader.py)
   │      - Fetch OHLCV from Yahoo Finance
   │      - Rate limiting (1.5s delay, 3 retries)
   │      - Data validation
   │      OUTPUT: Raw price DataFrames
   │
   ├─► [2] PREPROCESSING (preprocessor.py)
   │      - Convert prices → returns (stationarity)
   │      - Calculate future returns (targets)
   │      - ADF stationarity test
   │      OUTPUT: Stationary returns + targets
   │
   ├─► [3] MODELING (arima_model.py)
   │      - Walk-forward ARIMA validation
   │      - Rolling window: 252 days
   │      - Refit every 20 steps
   │      OUTPUT: Next-day return predictions + CI
   │
   ├─► [4] SIGNAL GENERATION (decision_box.py)
   │      - Convert predictions → BUY/SELL/HOLD
   │      - Confidence scores (CI width)
   │      - Position simulation
   │      OUTPUT: Trading signals + positions
   │
   ├─► [5] VALIDATION (metrics.py)
   │      - Technical: Accuracy, MAE, RMSE
   │      - Business: Return, Sharpe, Drawdown
   │      - Benchmark comparison
   │      OUTPUT: Performance metrics
   │
   └─► [6] VISUALIZATION (plots.py)
          - 6 plot types (signals, returns, errors)
          - PNG exports
          OUTPUT: outputs/{symbol}_*.png

 FINAL OUTPUT: Performance report + visualizations
```

### Module Responsibilities

| Module | Purpose | Key Output |
|--------|---------|------------|
| **config.py** | Centralized configuration | All parameters (symbols, dates, thresholds) |
| **data_loader.py** | Fetch market data with rate limiting | OHLCV DataFrames |
| **preprocessor.py** | Transform prices to stationary returns | Returns + future targets |
| **arima_model.py** | Predict next-day returns | Predictions + confidence intervals |
| **decision_box.py** | Convert predictions to signals | BUY/SELL/HOLD + confidence |
| **metrics.py** | Evaluate performance | Accuracy, returns, Sharpe, drawdown |
| **plots.py** | Generate visualizations | 6 PNG charts |
| **main.py** | Orchestrate pipeline | Console logs + final report |

---

## Installation

### Prerequisites
- Python 3.10.11
- `uv` package manager (recommended) or `pip`

### Setup Steps

1. **Clone/Download the project**
   ```bash
   cd stock-market-trading-signals
   ```

2. **Create virtual environment (using uv)**
   ```bash
   uv venv --python 3.10.11
   ```

3. **Activate virtual environment**
   - Windows:
     ```bash
     .venv\Scripts\activate
     ```
   - Linux/Mac:
     ```bash
     source .venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   uv pip install -r requirements.txt
   ```

---

## Usage

### Run the Full Pipeline

```bash
python main.py
```

This will:
1. Fetch data for 3 stocks (RELIANCE.NS, TCS.NS, INFY.NS)
2. Preprocess and run ARIMA models
3. Generate trading signals
4. Calculate performance metrics
5. Create 6 visualizations per stock in `outputs/`
6. Print summary report

**Expected Runtime**: 2-5 minutes (mostly ARIMA fitting)

### Configuration

Edit `config/config.py` to customize:

```python
# Change stocks
SYMBOLS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS']

# Change date range
START_DATE = '2018-01-01'
END_DATE = '2025-12-01'

# Adjust signal thresholds
BUY_THRESHOLD = 0.005  # Only buy if predicted return > 0.5%
SELL_THRESHOLD = -0.005  # Only sell if predicted return < -0.5%

# Increase rate limit delay if API blocks you
RATE_LIMIT_DELAY = 2.0  # Seconds between API calls
```

### Output Files

All results are saved to `outputs/`:

```
outputs/
├── RELIANCE_NS_signals.png              # Signals on price chart
├── RELIANCE_NS_cumulative_returns.png   # Strategy vs Buy-and-Hold
├── RELIANCE_NS_scatter.png              # Actual vs Predicted
├── RELIANCE_NS_error_dist.png           # Error histogram
├── RELIANCE_NS_signal_dist.png          # BUY/SELL/HOLD distribution
├── RELIANCE_NS_direction_breakdown.png  # UP vs DOWN accuracy
└── ... (same for TCS and INFY)
```

---

## How It Works: Component Deep Dive

### 1. Why Returns Instead of Prices?

**Prices are non-stationary** (they trend upward due to inflation/growth).
**ARIMA requires stationary data** (constant mean and variance).

```python
# Non-stationary price series
Prices: [100, 102, 105, 103, 108, ...]  # Trending upward

# Stationary return series
Returns: [0.02, 0.029, -0.019, 0.048, ...]  # Fluctuates around ~0
```

**Why this matters**: ARIMA on prices would just learn "prices go up" (not useful). ARIMA on returns learns daily fluctuation patterns (more predictive).

### 2. Why ARIMA (Not Random Forest or LSTM)?

| Model | Can Extrapolate? | Speed | Interpretability |
|-------|------------------|-------|------------------|
| **ARIMA** | ✅ Yes (forecasts beyond training range) | Fast | High (see AR/MA coefficients) |
| **Random Forest** | ❌ No (only averages training values) | Medium | Low (black box) |
| **LSTM** | ✅ Yes | Slow | Very Low (black box) |

**Key insight**: If training returns are [-2%, +3%], Random Forest **cannot** predict +5%. ARIMA can (if it detects a trend).

For **baseline evaluation**, we want something simple and interpretable. If ARIMA gets 50% accuracy, the problem is **hard** (adding complexity won't magically fix it).

### 3. Why Walk-Forward Validation?

**Prevents look-ahead bias** (cheating by using future data).

```
Train-Test Split (WRONG):
├─────────────────────┬──────────────┐
│ Train (80%)         │ Test (20%)   │
└─────────────────────┴──────────────┘
Problem: Fit once on 80%, test on 20%.
But in real trading, you don't have access to 80% of history on day 1!

Walk-Forward (CORRECT):
Day 100: Train on [1-99]   → Predict day 100
Day 101: Train on [2-100]  → Predict day 101
Day 102: Train on [3-101]  → Predict day 102
...
Each prediction uses ONLY data available at that time.
```

### 4. How Are Signals Generated?

```python
Prediction: +0.7% return
   ↓
if predicted_return > BUY_THRESHOLD (0.0):
   signal = 'BUY'

Prediction: -0.3% return
   ↓
if predicted_return < SELL_THRESHOLD (0.0):
   signal = 'SELL'

Prediction: +0.05% return (very small)
   ↓
else:
   signal = 'HOLD'
```

**Confidence Score** = How narrow is the confidence interval?
- Narrow CI → High confidence
- Wide CI → Low confidence (model is uncertain)

### 5. What Metrics Matter?

**Technical Metrics** (Is the model learning?):
- **Direction Accuracy**: % of correct UP/DOWN calls
- **MAE**: Average prediction error magnitude

**Business Metrics** (Would this make money?):
- **Total Return**: Cumulative gain/loss
- **Win Rate**: % of profitable trades
- **Max Drawdown**: Worst peak-to-trough loss
- **Sharpe Ratio**: Return per unit of risk

**Critical**: High accuracy ≠ profitability. Need **both** to work.

---

## Current Results (Expected Baseline)

For ARIMA baseline with **only price history**:

| Metric | Expected | Why |
|--------|----------|-----|
| Direction Accuracy | ~50% | Random walk (Efficient Market Hypothesis) |
| MAE | 1-2% | Daily volatility magnitude |
| Total Return | ~0% | No edge over buy-and-hold |
| Win Rate | ~50% | Coin flip |

**This is not a failure** — it establishes the baseline. Price history alone is insufficient.

**Next steps** to improve:
1. Add features (volume, RSI, MACD, Bollinger Bands)
2. Try non-linear models (XGBoost, LightGBM)
3. Optimize thresholds (grid search on BUY_THRESHOLD)
4. Add risk management (stop-loss, position sizing)

---

## Limitations & Assumptions

### Assumptions
1. **Frictionless trading**: No transaction costs, slippage, or market impact
2. **Perfect liquidity**: Can always buy/sell at closing price
3. **No capital constraints**: Can take full positions
4. **Historical data quality**: Yahoo Finance data is accurate

### Limitations
1. **Univariate model**: Only uses returns (ignores volume, sentiment, news)
2. **Daily frequency**: Misses intraday patterns
3. **No regime switching**: Bull/bear markets treated the same
4. **Backtesting bias**: Past performance ≠ future results
5. **Look-ahead bias risk**: Must ensure walk-forward is implemented correctly

### Known Issues
- **yfinance rate limiting**: May get temporarily blocked if too many requests
  - **Solution**: Increase `RATE_LIMIT_DELAY` in config
- **ARIMA convergence**: May fail for very volatile stocks
  - **Solution**: Falls back to simpler AR(1) model
- **Small sample size**: Only 3 stocks tested
  - **Solution**: Expand to more stocks in production

---



### System Design Questions

**Q: Walk me through your system architecture.**

**A**: The system has 6 modular stages:

1. **Data Loading**: Fetch OHLCV from Yahoo Finance with rate limiting (1.5s delay)
2. **Preprocessing**: Convert prices to stationary returns, test with ADF
3. **Modeling**: ARIMA walk-forward validation (252-day window, refit every 20 days)
4. **Signal Generation**: Convert predictions to BUY/SELL/HOLD with confidence scores
5. **Validation**: Calculate technical (accuracy, MAE) and business (return, Sharpe) metrics
6. **Visualization**: Generate 6 plot types for analysis

Each module is independent (testable in isolation) and communicates through DataFrames.

---

**Q: Why did you choose this architecture?**

**A**: Modular design for:
- **Testability**: Each component can be unit tested
- **Maintainability**: Change one module without breaking others
- **Extensibility**: Easy to swap ARIMA for XGBoost
- **Debugging**: Can run modules independently

Single Responsibility Principle: Each module does one thing well.

---

**Q: How would you scale this to 1000 stocks?**

**A**: Current bottleneck: Sequential processing

Improvements:
1. **Parallel data fetching**: Use `concurrent.futures` with rate limit semaphore
2. **Parallel ARIMA fitting**: One process per stock
3. **Caching**: Save fitted models, only refit when new data arrives
4. **Cloud**: AWS Lambda per stock, aggregate results in S3
5. **Faster models**: XGBoost trains 10x faster than ARIMA

Expected: 1000 stocks in ~30 minutes with 10 parallel workers.

---

### Technical Questions

**Q: Why returns instead of prices?**

**A**: Prices are non-stationary (trend upward). ARIMA requires stationarity. Returns are stationary (fluctuate around 0) and comparable across time. Converting to returns removes the trend and lets ARIMA learn daily fluctuation patterns.

---

**Q: What is stationarity and why does it matter?**

**A**: Stationary = constant mean and variance over time.

Non-stationary: Stock price trends from $100 to $200 (mean changes)
Stationary: Daily returns fluctuate around ~0% mean

ARIMA assumes the future follows the same statistical process as the past. If the process changes (non-stationary), predictions are unreliable.

Test: ADF (Augmented Dickey-Fuller) test. p < 0.05 → stationary.

---

**Q: Why ARIMA and not LSTM?**

**A**: Start simple. ARIMA is:
- **Interpretable**: See AR/MA coefficients
- **Fast**: Trains in seconds
- **Good baseline**: If ARIMA fails at 50%, LSTM won't magically fix it

LSTM advantages: Captures non-linear patterns, longer memory.
LSTM disadvantages: Slow, needs lots of data, black box.

For baseline, ARIMA is sufficient. If results are promising, upgrade to LSTM.

---

**Q: What is walk-forward validation?**

**A**: Simulates real trading by only using data available at prediction time.

```
Day 100: Train on days 1-99   → Predict day 100
Day 101: Train on days 2-100  → Predict day 101
```

Prevents look-ahead bias (cheating with future data).

Alternative (WRONG): Fit once on 80% train, test on 20%. This doesn't reflect real trading where you fit incrementally.

---

**Q: Your accuracy is 52%. Is that good?**

**A**: Slightly better than random (50%), but not great.

For profitability, need >55% with:
- **Asymmetric payoff**: Wins > losses in magnitude
- **Low drawdown**: Don't blow up account

52% **can** be profitable if:
- Average win = +2%, average loss = -1%
- Good risk management

But ideally, want 55-60% for comfortable edge.

---

**Q: Why not use fundamental data (P/E ratio, earnings)?**

**A**: Phase 1 is **technical analysis only** (price/volume).

Fundamental data:
- **Pro**: Captures company value
- **Con**: Lower frequency (quarterly reports), hard to standardize across companies

Plan: Add fundamentals in Phase 3 after technical features prove useful.

---

### Model Questions

**Q: How do you choose ARIMA order (p, d, q)?**

**A**: Two methods:

1. **Auto ARIMA**: Try multiple orders, select by AIC (Akaike Information Criterion)
   - Balances model fit vs complexity
   - Used by `pmdarima.auto_arima`

2. **ACF/PACF plots**: Manual analysis
   - ACF (AutoCorrelation Function) → suggests q
   - PACF (Partial AutoCorrelation) → suggests p
   - Requires expertise

Current: Use **fixed AR(1)** for speed (baseline). Can optimize later.

---

**Q: What if ARIMA predictions are all close to 0?**

**A**: This is **expected** for random walk stocks.

Efficient Market Hypothesis: Expected return ≈ 0 (prices reflect all info).

If ARIMA predicts 0 every day:
- Model learned: "Can't predict" (honest)
- Signals will be mostly HOLD

This is **correct behavior** for unpredictable stocks. Don't force the model to make predictions when there's no signal.

---

**Q: How do you handle missing data?**

**A**: yfinance auto-adjusts for splits/dividends.

For missing days (holidays, suspensions):
- pandas forward-fills by date index
- Returns calculation: `pct_change()` skips NaN automatically

Critical: Drop rows with NaN **after** feature engineering to avoid leakage.

---

### Business/Metrics Questions

**Q: Your strategy underperforms buy-and-hold. Why use it?**

**A**: This is a **baseline**. It shows price history alone is insufficient.

Two outcomes:
1. **ARIMA ≈ 50% accuracy**: Problem is hard → Add features (volume, RSI)
2. **ARIMA >> 50% accuracy**: Problem is easy → Optimize and deploy

Current result (50%) suggests we need:
- More features (volume, macroeconomic data)
- Better models (XGBoost, LSTM)
- Better thresholds (optimize BUY/SELL cutoffs)

It's not a failure; it's **data-driven decision making**.

---

**Q: What's a good Sharpe ratio?**

**A**: Sharpe = (Return - Risk-Free Rate) / Volatility

- < 0: Losing money (bad)
- 0-1: Risky for the return (mediocre)
- 1-2: Good (institutional quality)
- \> 2: Excellent (rare, check for overfitting)

For daily trading, **Sharpe > 1.0** is solid.

---

**Q: How do you prevent overfitting?**

**A**:
1. **Walk-forward validation**: Never train on future data
2. **Simple model**: ARIMA (few parameters) vs neural net (millions)
3. **No hyperparameter tuning on test set**: If we tune on test data, it's no longer "test"
4. **Out-of-sample testing**: Reserve final 6 months for true validation

Current: No tuning (fixed ARIMA order). Next phase: Use validation set for tuning.

---

**Q: What metrics matter most?**

**A**: Depends on goal:

For **research**: Direction accuracy (is model learning?)
For **trading**: Sharpe ratio (risk-adjusted return)
For **risk management**: Max drawdown (worst-case loss)

I track **all three** because:
- High accuracy but negative return → Timing is wrong
- Positive return but huge drawdown → Unsustainable
- Need balance: Good accuracy + good return + low risk

---

## Next Steps (Roadmap)

### Phase 2: Feature Engineering + XGBoost
- Add technical indicators: RSI, MACD, Bollinger Bands, ATR
- Add volume features: Volume MA, Volume spikes
- Use XGBoost for non-linear pattern learning
- Expected: 55-60% accuracy (if features are predictive)

### Phase 3: Advanced Models
- LSTM for sequential pattern learning
- Ensemble: Combine ARIMA + XGBoost + LSTM
- Add fundamental data: P/E, EPS, sector trends

### Phase 4: Production Deployment
- Real-time data pipeline (live API)
- Risk management: Stop-loss, position sizing
- Portfolio optimization: Diversify across stocks
- Backtesting engine: Test on 10+ years of data

---

## Contributing

This is a learning project. Improvements welcome:
- Bug fixes
- Better ARIMA order selection
- Additional visualizations
- Code optimization

Open an issue or submit a pull request.

---

## License

MIT License - Free to use for learning and research.

---

## References

- **ARIMA**: Box, G. E. P., & Jenkins, G. M. (1970). Time Series Analysis: Forecasting and Control.
- **Walk-Forward Validation**: Prado, M. L. (2018). Advances in Financial Machine Learning.
- **Efficient Market Hypothesis**: Fama, E. F. (1970). "Efficient Capital Markets: A Review of Theory and Empirical Work"

---

## Contact

For questions or feedback, open an issue on GitHub or check the `interview.md` file for more detailed Q&A.

---

**Built with**: Python 3.10.11 | yfinance | statsmodels | matplotlib
**Status**: ✅ Baseline complete | 🚀 Phase 2 (XGBoost) in planning