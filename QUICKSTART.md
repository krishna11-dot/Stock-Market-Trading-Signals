# Quick Start Guide

## Project Successfully Created! ✅

Your Stock Signal Prediction System is now ready to run.

---

## Project Structure

```
stock-market-trading-signals/
├── .venv/                          # Virtual environment (Python 3.10.11)
├── config/
│   ├── __init__.py
│   └── config.py                   # All configuration parameters
├── data/
│   ├── __init__.py
│   └── data_loader.py             # Fetch stock data with rate limiting
├── preprocessing/
│   ├── __init__.py
│   └── preprocessor.py            # Returns calculation, stationarity
├── models/
│   ├── __init__.py
│   └── arima_model.py             # Walk-forward ARIMA validation
├── signals/
│   ├── __init__.py
│   └── decision_box.py            # Generate BUY/SELL/HOLD signals
├── validation/
│   ├── __init__.py
│   └── metrics.py                 # Performance metrics
├── visualization/
│   ├── __init__.py
│   └── plots.py                   # 6 visualization types
├── outputs/                        # Generated plots go here
│   └── .gitkeep
├── main.py                         # Run the full pipeline
├── requirements.txt                # Dependencies (already installed ✅)
├── README.md                       # Comprehensive documentation
├── interview.md                    # Interview preparation Q&A
└── QUICKSTART.md                   # This file
```

---

## How to Run

### Step 1: Activate Virtual Environment

**Windows:**
```bash
.venv\Scripts\activate
```

**Linux/Mac:**
```bash
source .venv/bin/activate
```

You should see `(.venv)` in your terminal prompt.

---

### Step 2: Run the Pipeline

```bash
python main.py
```

**Expected output:**
```
======================================================================
           STOCK SIGNAL PREDICTION SYSTEM
======================================================================
Stocks: RELIANCE.NS, TCS.NS, INFY.NS
Date Range: 2020-01-01 to 2025-12-01
Train/Test Split: 80% / 20%
======================================================================

DATA LOADING (with rate limiting to prevent API blocks)
...
[1/3] Processing RELIANCE.NS
  Fetching RELIANCE.NS... (attempt 1/3)
  ✓ RELIANCE.NS: 1466 rows fetched
...
```

**Runtime**: 2-5 minutes (mostly ARIMA fitting)

---

### Step 3: Check Results

After completion, check the `outputs/` folder:

```
outputs/
├── RELIANCE_NS_signals.png              # Trading signals on price chart
├── RELIANCE_NS_cumulative_returns.png   # Strategy vs Buy-and-Hold
├── RELIANCE_NS_scatter.png              # Actual vs Predicted
├── RELIANCE_NS_error_dist.png           # Error distribution
├── RELIANCE_NS_signal_dist.png          # Signal distribution
├── RELIANCE_NS_direction_breakdown.png  # UP/DOWN accuracy
└── ... (same for TCS and INFY)
```

---

## Configuration

Edit `config/config.py` to customize:

### Change Stocks
```python
SYMBOLS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS']
```

### Change Date Range
```python
START_DATE = '2018-01-01'
END_DATE = '2025-12-01'
```

### Adjust Signal Thresholds
```python
BUY_THRESHOLD = 0.005   # Buy if predicted return > 0.5%
SELL_THRESHOLD = -0.005  # Sell if predicted return < -0.5%
```

### Increase Rate Limit (if getting API blocks)
```python
RATE_LIMIT_DELAY = 2.0  # Increase from 1.5s to 2.0s
```

---

## Troubleshooting

### Issue: "yfinance rate limit error"
**Solution:** Increase `RATE_LIMIT_DELAY` in `config/config.py` to 2.0 or 3.0

### Issue: "ARIMA convergence failed"
**Solution:** Normal for very volatile stocks. System will use fallback (predict 0 return)

### Issue: "No module named 'config'"
**Solution:** Make sure you're running from project root and virtual environment is activated

### Issue: Module import errors
**Solution:** Reinstall dependencies:
```bash
uv pip install -r requirements.txt
```

---

## Expected Results (Baseline)

For ARIMA with only price history:

| Metric | Expected Value | Why |
|--------|----------------|-----|
| **Direction Accuracy** | ~50-52% | Random walk (efficient markets) |
| **MAE** | ~1-2% | Daily volatility magnitude |
| **Total Return** | ~0% | No edge yet |
| **Win Rate** | ~50% | Baseline performance |

**This is normal!** It establishes that price history alone is insufficient.

---

## Next Steps

### Phase 2: Improve the Model
1. Add technical indicators (RSI, MACD, Bollinger Bands)
2. Add volume features
3. Switch to XGBoost (non-linear model)
4. **Expected improvement**: 52% → 56-58% accuracy

### Phase 3: Production
1. Real-time data pipeline
2. Risk management (stop-loss, position sizing)
3. Auto-execution via broker API

---

## Testing Individual Modules

You can test each module independently:

```bash
# Test data loader
python -m data.data_loader

# Test preprocessor
python -m preprocessing.preprocessor

# Test ARIMA model
python -m models.arima_model

# Test signal generation
python -m signals.decision_box

# Test metrics
python -m validation.metrics

# Test visualizations
python -m visualization.plots
```

---

## Interview Preparation

1. **Read**: [README.md](README.md) for architecture and technical details
2. **Study**: [interview.md](interview.md) for 30 common Q&A
3. **Practice**: Explain each module out loud
4. **Run**: Experiment with different configurations

---

## Key Files for Interviews

- **README.md**: Architecture, design decisions, Q&A
- **interview.md**: 30 interview questions with detailed answers
- **config/config.py**: All parameters with WHY explanations
- **main.py**: Full pipeline orchestration

---

## Documentation Quality

Every module includes:
- **PURPOSE**: What it does in one sentence
- **INPUTS**: What data it receives
- **OUTPUTS**: What it produces
- **WHY**: Why this approach was chosen
- **LIMITATIONS**: What it cannot do
- **INTERVIEW NOTES**: Common questions + answers

**Example** from [models/arima_model.py](models/arima_model.py):
```python
"""
WHY ARIMA:
    - ARIMA can EXTRAPOLATE beyond training data range
    - Random Forest CANNOT - it only averages stored training values
    - For trending stock prices, extrapolation capability is critical
"""
```

---

## Success Criteria

Your system will be evaluated on:

### Technical Metrics
- ✅ Direction Accuracy: >55%
- ✅ MAE: <3%
- ✅ Runs without errors on 3 stocks

### Business Metrics
- ✅ Win Rate: >52%
- ✅ Total Return: Positive
- ✅ Max Drawdown: <25%
- ✅ Beat Buy-and-Hold

**Current baseline**: ~50% accuracy (expected). Next phase: Add features to improve.

---

## Resources

### Learning Materials
- **Time Series**: Box, G. E. P., & Jenkins, G. M. (1970). Time Series Analysis
- **Walk-Forward Validation**: Prado, M. L. (2018). Advances in Financial Machine Learning
- **EMH**: Fama, E. F. (1970). "Efficient Capital Markets"

### Tools Used
- **yfinance**: Free stock data (Yahoo Finance API)
- **statsmodels**: ARIMA implementation
- **pandas**: Data manipulation
- **matplotlib**: Visualizations

---

## Contact & Support

- **Issues**: Check [README.md](README.md) troubleshooting section
- **Questions**: Review [interview.md](interview.md) Q&A
- **Enhancements**: Modify [config/config.py](config/config.py) and experiment!

---

## Final Checklist

- [x] Virtual environment created (Python 3.10.11)
- [x] Dependencies installed (41 packages)
- [x] Project structure complete (8 modules)
- [x] Configuration documented
- [x] README and interview guide ready

---

**You're all set! Run `python main.py` to start.** 🚀

Good luck with your interviews! 📈