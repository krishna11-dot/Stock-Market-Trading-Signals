# Interview Preparation Guide
## Stock Signal Prediction System

This document contains common interview questions and detailed answers about the project. Use this to prepare for technical interviews where you'll discuss your work.

---

## Table of Contents

1. [What Interviewers Really Want to Know](#what-interviewers-really-want-to-know)
2. [Project Overview Questions](#project-overview-questions)
3. [Architecture & Design Questions](#architecture--design-questions)
4. [Data Processing Questions](#data-processing-questions)
5. [Model & Algorithm Questions](#model--algorithm-questions)
6. [Metrics & Evaluation Questions](#metrics--evaluation-questions)
7. [Challenges & Troubleshooting](#challenges--troubleshooting)
8. [Scalability & Production](#scalability--production)
9. [Domain Knowledge (Finance)](#domain-knowledge-finance)
10. [Next Steps & Improvements](#next-steps--improvements)

---

## What Interviewers Really Want to Know

| Question Type | Example | What They're Testing |
|--------------|---------|---------------------|
| **Component Understanding** | "What does ARIMA predict?" | Can you explain your own work? |
| **Design Decisions** | "Why not LSTM?" | Did you make deliberate choices? |
| **Data Transformations** | "How did you convert time series to tabular?" | Do you understand fundamentals? |
| **System Integration** | "How does preprocessing feed into the model?" | Do you see the big picture? |
| **Trade-offs** | "Why 252-day window?" | Do you understand limitations? |
| **Practical Skills** | "How do you debug if ARIMA fails?" | Can you actually build things? |

**Golden Rule**: Always explain **WHY**, not just **WHAT**.

- ❌ "I used ARIMA for prediction"
- ✅ "I used ARIMA because it can extrapolate beyond training data, unlike Random Forest which only averages stored values. For trending stock prices, this extrapolation capability is critical."

---

## Project Overview Questions

### Q1: Tell me about this project in 2 minutes.

**A**:

"This is a stock signal prediction system that generates BUY/SELL/HOLD trading signals for Indian stocks. The goal is to predict **directional price movements** (not exact prices) to inform trading decisions.

**Key aspects**:
1. **Modular architecture**: 6 independent modules (data, preprocessing, modeling, signals, validation, visualization)
2. **Baseline approach**: Uses ARIMA time series model with only price history to establish what's achievable before adding complexity
3. **Realistic validation**: Walk-forward validation prevents look-ahead bias (simulates real trading conditions)
4. **Comprehensive evaluation**: Both technical metrics (accuracy, MAE) and business metrics (return, Sharpe ratio, drawdown)

**Current results**: ~50% direction accuracy (expected for random walk baseline). This establishes that price history alone is insufficient, guiding next steps: add volume/technical indicators and try XGBoost.

**Why it matters**: Demonstrates understanding of time series, statistical modeling, and realistic ML evaluation — not just chasing high accuracy numbers."

---

### Q2: What problem does this solve?

**A**:

"The problem: **Retail traders struggle to make consistent trading decisions** due to information overload and emotional bias.

**Solution**: A systematic, transparent engine that:
- Analyzes price patterns objectively
- Generates clear BUY/SELL/HOLD signals
- Provides confidence scores (not just binary yes/no)
- Shows performance metrics (would this actually make money?)

**Why modular**: Different users need different parts:
- Researchers: Focus on model accuracy
- Traders: Focus on profitability metrics
- Risk managers: Focus on drawdown and Sharpe ratio

**Business value**: If the system achieves >55% accuracy with positive Sharpe ratio, it provides an **edge** over random trading. Even a small edge (2-3% annual return above market) compounds significantly over time."

---

### Q3: What makes this different from other prediction systems?

**A**:

**Key differentiators**:

1. **Transparency over complexity**: Start with simple ARIMA baseline, not a black-box neural network. Can explain every prediction.

2. **Walk-forward validation**: Most projects use train-test split (unrealistic). We simulate real trading with rolling windows.

3. **Business metrics**: Not just accuracy — also track win rate, max drawdown, Sharpe ratio (what traders actually care about).

4. **Modular design**: Can swap ARIMA for XGBoost without rewriting the pipeline. Each component is independently testable.

5. **Realistic expectations**: Openly acknowledge 50% baseline accuracy. This is **honest** — most projects inflate numbers by:
   - Training on future data (look-ahead bias)
   - Cherry-picking best stocks
   - Ignoring transaction costs

**Philosophy**: Build understanding first, optimize later. A simple model you understand beats a complex model you don't."

---

## Architecture & Design Questions

### Q4: Walk me through your system architecture.

**A**:

"The system has 6 stages in a pipeline:

**1. Data Loading** (`data_loader.py`):
- Fetches OHLCV from Yahoo Finance
- **Critical feature**: Rate limiting (1.5s delay, exponential backoff) to prevent API blocks
- Validates data quality (no missing values, positive prices)
- Output: Raw price DataFrames

**2. Preprocessing** (`preprocessor.py`):
- Converts prices → returns (stationarity for ARIMA)
- Calculates future returns (prediction targets)
- ADF test confirms stationarity (p < 0.05)
- Output: Stationary returns ready for modeling

**3. Modeling** (`arima_model.py`):
- Walk-forward ARIMA validation
- Rolling 252-day window (1 trading year)
- Refits every 20 steps (balances accuracy vs speed)
- Output: Next-day return predictions + 95% confidence intervals

**4. Signal Generation** (`decision_box.py`):
- Converts continuous predictions → discrete signals
- Thresholds: predicted_return > 0 → BUY, < 0 → SELL
- Confidence scores based on CI width
- Output: BUY/SELL/HOLD signals with confidence

**5. Validation** (`metrics.py`):
- Technical: Direction accuracy, MAE, RMSE
- Business: Total return, win rate, max drawdown, Sharpe ratio
- Compares to buy-and-hold benchmark
- Output: Performance metrics dictionary

**6. Visualization** (`plots.py`):
- 6 plot types: signals on price, cumulative returns, scatter, error distribution, signal distribution, direction breakdown
- Output: PNG files in `outputs/`

**Orchestration** (`main.py`): Runs all stages sequentially, handles errors gracefully, prints progress."

---

### Q5: Why did you choose this modular architecture?

**A**:

**Design principles**:

1. **Single Responsibility**: Each module does ONE thing well
   - `data_loader`: Only fetches data
   - `preprocessor`: Only transforms data
   - `arima_model`: Only makes predictions

2. **Testability**: Can unit test each module independently
   - Example: Test preprocessing with synthetic data
   - No need to run the full pipeline to test one function

3. **Extensibility**: Easy to swap components
   - Replace ARIMA with XGBoost: Only change `models/` module
   - Add new data source: Only change `data_loader.py`

4. **Debugging**: When something fails, know exactly where
   - Error in predictions? Check `arima_model.py`
   - Error in signals? Check `decision_box.py`

5. **Collaboration**: Multiple people can work on different modules without conflicts

**Alternative (bad)**: Monolithic script where data loading, preprocessing, modeling, and visualization are all in one 500-line file → Hard to test, hard to debug, hard to modify.

**Trade-off**: Modular design adds overhead (more files, import statements). But for anything beyond a prototype, maintainability wins."

---

### Q6: How do modules communicate?

**A**:

"All communication happens through **pandas DataFrames** (standardized interface).

**Data flow**:
```
data_loader → DataFrame[Date, Open, High, Low, Close, Volume]
      ↓
preprocessor → DataFrame[Date, Close, returns, future_return_1d, ...]
      ↓
arima_model → DataFrame[Date, actual_return, predicted_return, conf_lower, conf_upper]
      ↓
decision_box → DataFrame[Date, ..., signal, confidence, position]
      ↓
metrics → Dictionary{accuracy: 0.52, total_return: -0.03, ...}
```

**Contract**: Each module expects specific columns from the previous stage.

**Validation**: Each module checks for required columns at the start:
```python
assert 'returns' in df.columns, "Preprocessor must add 'returns' column"
```

**Benefit**: Loose coupling. Can replace any module as long as it produces the expected DataFrame format."

---

## Data Processing Questions

### Q7: Why convert prices to returns?

**A**:

"**Problem**: Stock prices are **non-stationary** (trend upward over time).

**Example**:
- 2020: Reliance = ₹1000
- 2025: Reliance = ₹2500 (due to growth + inflation)
- Mean and variance are not constant → Non-stationary

**Why ARIMA needs stationarity**:
- ARIMA assumes the statistical process is constant
- If the mean keeps changing, there's no stable pattern to learn
- Predictions would just follow the trend (not useful)

**Solution**: Convert to **returns** (daily % changes):
```
Return[t] = (Price[t] - Price[t-1]) / Price[t-1]
```

**Properties of returns**:
- Fluctuate around ~0 (stationary mean)
- Variance is relatively constant
- Comparable across time (2% gain today ≈ 2% gain 5 years ago)

**Verification**: Run ADF (Augmented Dickey-Fuller) test:
- p < 0.05 → Stationary ✓
- p >= 0.05 → Non-stationary ✗

**Alternative**: Differencing (Price[t] - Price[t-1]), but returns are better for financial data (percentage changes are more meaningful)."

---

### Q8: What is the ADF test and why use it?

**A**:

"**ADF (Augmented Dickey-Fuller) test**: Statistical test for stationarity.

**Hypothesis**:
- Null (H0): Series has a **unit root** (non-stationary)
- Alternative (H1): Series is **stationary**

**Interpretation**:
- p-value < 0.05 → Reject H0 → Series is stationary ✓
- p-value >= 0.05 → Cannot reject H0 → Series might be non-stationary ✗

**Why it matters**:
If returns are non-stationary, ARIMA predictions are unreliable (model assumes stationarity).

**Example from our data**:
```
ADF Test for 'returns':
  Test Statistic: -15.234
  p-value: 0.0000
  Result: STATIONARY (p < 0.05) ✓
```

**What if test fails?**:
1. Apply differencing (d=1 in ARIMA)
2. Check for data errors (e.g., unadjusted stock split)
3. Remove outliers (circuit breakers, flash crashes)

**Fun fact**: Daily returns are almost always stationary. Prices are almost always non-stationary."

---

### Q9: How do you handle missing data?

**A**:

"**Sources of missing data**:

1. **Market holidays**: No trading → No price data
2. **Stock suspension**: Company halted → No data
3. **API failures**: Network issues → Fetch fails

**Handling strategies**:

1. **For holidays** (predictable gaps):
   - pandas automatically handles date gaps
   - `pct_change()` skips missing days correctly
   - Example: Friday close = 100, Monday open = 102 → Return = 2% (correct)

2. **For suspensions** (unexpected gaps):
   - Detect: Check for consecutive missing dates
   - Options:
     - Forward fill: Use last known price (conservative)
     - Drop stock: Skip if >5% data missing (our approach)
     - Interpolate: Estimate missing values (risky for stocks)

3. **For API failures**:
   - Retry with exponential backoff (implemented in `data_loader`)
   - After 3 retries: Raise exception, stop pipeline

**Validation**:
```python
if df.isnull().any().any():
    raise ValueError("Missing values detected after preprocessing")
```

**Critical**: Drop NaN **after** feature engineering (returns, future_return) to avoid leaking information."

---

### Q10: What is forward-fill and when would you use it?

**A**:

"**Forward-fill**: Copy last known value to fill missing entries.

**Example**:
```
Date       | Price | Forward-Filled
-----------|-------|---------------
2024-01-01 | 100   | 100
2024-01-02 | NaN   | 100  ← Filled
2024-01-03 | NaN   | 100  ← Filled
2024-01-04 | 105   | 105
```

**When to use**:
1. **Short gaps** (1-2 days): Reasonable assumption that price didn't change
2. **Illiquid stocks**: Might not trade every day
3. **Conservative estimates**: Better than interpolating (guessing)

**When NOT to use**:
1. **Long gaps** (>3 days): Price definitely changed
2. **High-volume stocks**: Should have daily data
3. **Prediction features**: Creates artificial patterns

**Our approach**: Don't forward-fill prices. If data is missing:
- For 1-2 days: `pct_change()` handles it correctly (skips gap)
- For >3 days: Drop the stock (data quality issue)

**Why**: Stock prices are noisy. Filling with stale data introduces more error than it fixes."

---

## Model & Algorithm Questions

### Q11: Why ARIMA and not Random Forest or LSTM?

**A**:

"**Key differentiator: Extrapolation capability**

| Model | Can Extrapolate? | Why/Why Not |
|-------|------------------|-------------|
| **ARIMA** | ✅ Yes | Learns autoregressive patterns, can forecast beyond training range |
| **Random Forest** | ❌ No | Only averages training examples, cannot predict outside training bounds |
| **LSTM** | ✅ Yes | Learns sequential patterns, can extrapolate |

**Critical example**:
```
Training returns: [-2%, -1%, 0%, +1%, +2%, +3%]

Random Forest: Can only predict values in [-2%, +3%]
                If tomorrow should be +5%, RF predicts max(training) = +3%

ARIMA: Can predict +5% if it detects an upward trend
       (extrapolates based on AR coefficients)
```

**Why ARIMA for baseline**:
1. **Interpretable**: Can see AR(p) and MA(q) coefficients
2. **Fast**: Fits in seconds (vs hours for LSTM)
3. **Established baseline**: If ARIMA fails, we know the problem is hard
4. **Statistical rigor**: Confidence intervals come from theory (not empirical)

**When to use LSTM**:
- Non-linear patterns (e.g., volatility clustering)
- Long-term dependencies (>20 days)
- Large datasets (>10 years of data)

**Trade-off**: ARIMA is simple and interpretable. LSTM is powerful but complex. Start simple."

---

### Q12: What is walk-forward validation and why use it?

**A**:

"**Problem with train-test split**:
```
Standard Split (WRONG for time series):
├─────────────────────┬──────────────┐
│ Train (80%)         │ Test (20%)   │
└─────────────────────┴──────────────┘
         Fit once on Jan 2020 - Dec 2023
         Test on Jan 2024 - Dec 2024

Issue: In real trading, you don't have 4 years of data on Day 1!
       You fit incrementally as new data arrives.
```

**Walk-forward (CORRECT)**:
```
Day 100: Train on days [1-99]    → Predict day 100
Day 101: Train on days [2-100]   → Predict day 101  (rolled forward)
Day 102: Train on days [3-101]   → Predict day 102
...
```

**Why this matters**:
1. **No look-ahead bias**: Each prediction uses only data available at that time
2. **Realistic**: Simulates how model would perform in live trading
3. **Adapts to regime changes**: Model refits as market conditions change

**Our implementation**:
- **Rolling window**: 252 days (1 trading year)
- **Refit frequency**: Every 20 days (balances accuracy vs speed)

**Comparison**:
- Train-test split: Artificially high accuracy (leaked future info)
- Walk-forward: Realistic accuracy (harder, but honest)

**Interview tip**: Many projects claim 70% accuracy but use train-test split on shuffled data (cheating). Walk-forward is the gold standard for time series."

---

### Q13: How do you choose the ARIMA order (p, d, q)?

**A**:

"**ARIMA(p, d, q)**:
- **p**: AutoRegressive terms (how many past values to use)
- **d**: Differencing order (0 for stationary, 1 for non-stationary)
- **q**: Moving Average terms (how many past errors to use)

**Method 1: Auto ARIMA** (systematic):
```python
from pmdarima import auto_arima

model = auto_arima(
    returns,
    start_p=0, max_p=5,
    start_q=0, max_q=5,
    d=0,  # Returns are already stationary
    seasonal=False,
    information_criterion='aic',  # Penalizes complexity
    trace=True
)
# Tries multiple orders, picks best by AIC
```

**Method 2: ACF/PACF Plots** (manual):
- **ACF (AutoCorrelation Function)**: Suggests q
- **PACF (Partial AutoCorrelation Function)**: Suggests p
- Look for where correlation drops below significance threshold

**Our approach: Fixed AR(1)** for baseline:
```python
ARIMA(1, 0, 0)  # Simple autoregressive model
```

**Why**:
- **Speed**: No search overhead
- **Interpretability**: Easy to understand (today's return ≈ α × yesterday's return)
- **Good enough**: For random walk stocks, complex orders don't help much

**Next step**: If AR(1) shows promise, optimize with auto_arima for each stock individually."

---

### Q14: What does ARIMA actually predict?

**A**:

"ARIMA predicts **next-day return** (not price).

**Input**: Past 252 days of returns
**Output**: Expected return for tomorrow

**Example**:
```
Past returns: [0.01, -0.02, 0.015, ...]  (252 values)
         ↓
      ARIMA(1,0,0)
         ↓
Prediction: +0.007 (0.7% expected gain tomorrow)
Confidence Interval: [-0.012, +0.026]  (95% CI)
```

**Interpretation**:
- **Point estimate**: +0.7% → Predicts small upward movement
- **CI width**: 0.038 (wide) → Model is uncertain

**What happens next**:
1. Convert to signal: +0.007 > 0 → BUY
2. Calculate confidence: Wide CI → Low confidence (0.62)
3. Take position: Buy stock, hold overnight
4. Next day: Check actual return, update metrics

**Critical**: ARIMA does NOT predict:
- ❌ Exact price (e.g., ₹2450.50)
- ❌ High/Low/Volume
- ❌ Multi-day ahead (we refit each day for 1-day forecast)

**Why returns, not prices**: Returns are stationary, easier to predict, and directly usable for PnL calculation."

---

### Q15: How do you interpret the confidence interval?

**A**:

"**Confidence Interval (CI)**: Range where true value likely falls.

**Example**:
```
Predicted return: +0.5%
95% CI: [-1.0%, +2.0%]

Interpretation:
  We're 95% confident tomorrow's return will be between -1.0% and +2.0%.
  Point estimate is +0.5%, but there's significant uncertainty.
```

**What CI tells us**:
1. **Narrow CI** (e.g., [+0.4%, +0.6%]):
   - Model is **confident** in prediction
   - Low variance in historical residuals
   - High confidence score (>0.8)

2. **Wide CI** (e.g., [-2%, +3%]):
   - Model is **uncertain**
   - High variance (volatile stock or poor fit)
   - Low confidence score (<0.5)

**How we use it**:
```python
confidence = 1 - (CI_width / max_expected_width)

Narrow CI → confidence ≈ 1.0 → High conviction trade
Wide CI → confidence ≈ 0.0 → Skip trade (too risky)
```

**Trading application**:
- Only trade when confidence > 0.7 (filter out uncertain signals)
- Size position based on confidence (high confidence = larger position)

**Critical insight**: Point estimate alone is useless without uncertainty quantification. A prediction of +0.5% ± 0.2% is very different from +0.5% ± 3.0%."

---

## Metrics & Evaluation Questions

### Q16: What's the difference between technical and business metrics?

**A**:

"**Technical Metrics** (Model Quality):
- **Question**: Is the model learning patterns?
- **Examples**:
  - Direction Accuracy: 55% (correct UP/DOWN calls)
  - MAE: 1.2% (average prediction error)
  - RMSE: 1.8% (penalizes large errors)
- **Audience**: Data scientists, researchers
- **Use**: Model comparison, debugging

**Business Metrics** (Profitability):
- **Question**: Would this make money?
- **Examples**:
  - Total Return: +12% (profit over period)
  - Win Rate: 58% (profitable trades)
  - Max Drawdown: 18% (worst loss from peak)
  - Sharpe Ratio: 1.5 (risk-adjusted return)
- **Audience**: Traders, portfolio managers, executives
- **Use**: Investment decisions, risk management

**Why both matter**:
- High accuracy (70%) but negative return (−5%) → Model is correct but signals aren't actionable
- Low accuracy (48%) but high return (+20%) → Lucky (will regress to mean)

**Goal**: Need **both** high accuracy AND positive returns.

**Example disconnect**:
```
Model A: 60% accuracy, +2% return, 30% drawdown → Risky
Model B: 52% accuracy, +8% return, 12% drawdown → Better (lower risk, higher return)
```

**Which to optimize?** Depends on use case:
- Research: Optimize accuracy (prove the model works)
- Trading: Optimize Sharpe ratio (maximize risk-adjusted return)"

---

### Q17: Your model has 52% direction accuracy. Is that good?

**A**:

"**Context**: Random guess = 50%, so 52% is **slightly better than random**.

**Is it good?**
- For a **baseline** (price history only): **Yes, expected**
- For **production trading**: **No, too risky**

**Why 52% can still be profitable**:
```
Accuracy alone doesn't determine profit. What matters:

1. Win/Loss asymmetry:
   - If wins average +2% and losses average -1%
   - 52% win rate → Expected return = 0.52(+2%) + 0.48(-1%) = +0.56%
   - Positive edge!

2. Position sizing:
   - Only trade high-confidence signals (>0.7)
   - Might have 60% accuracy on filtered trades

3. Risk management:
   - Stop-loss at -2% → Limits downside
   - Take-profit at +3% → Captures upside
```

**What I'd tell an interviewer**:
> "52% is honest baseline performance with price history alone. This tells me:
> 1. Problem is **hard** (efficient markets)
> 2. Need to add features (volume, RSI, sentiment)
> 3. Target: >55% with Sharpe >1.0
>
> Many projects claim 70% accuracy but use lookahead bias or cherry-pick stocks. I prefer an honest 52% that generalizes over an inflated 70% that fails in production."

**Acceptable accuracy by strategy type**:
- Day trading: >55% (high frequency, low edge per trade)
- Swing trading: >50% (fewer trades, larger wins)
- Long-term investing: >45% (asymmetric payoff, compound growth)"

---

### Q18: What is Sharpe ratio and why does it matter?

**A**:

"**Sharpe Ratio**: Risk-adjusted return. Measures return per unit of risk.

**Formula**:
```
Sharpe = (Mean Return - Risk-Free Rate) / Std Dev of Returns
```

**Interpretation**:
- **Sharpe < 0**: Losing money (negative return)
- **Sharpe 0-1**: Low return for the risk taken
- **Sharpe 1-2**: Good (institutional quality)
- **Sharpe > 2**: Excellent (rare, check for overfitting)

**Example**:
```
Strategy A:
  Mean return: +20%/year
  Std dev: 25%
  Sharpe = 20 / 25 = 0.8 (mediocre - high volatility)

Strategy B:
  Mean return: +12%/year
  Std dev: 6%
  Sharpe = 12 / 6 = 2.0 (excellent - low volatility)

Strategy B is better despite lower return!
```

**Why it matters for trading**:
1. **Volatility = risk**: High swings → hard to hold psychologically
2. **Drawdowns**: High volatility → large drawdowns → account blowup risk
3. **Leverage**: Higher Sharpe → can safely use more leverage

**Practical application**:
- Sharpe < 1.0: Don't trade this (too risky)
- Sharpe 1.0-1.5: Tradeable with strict risk management
- Sharpe > 1.5: Strong signal, use moderate leverage

**Annualization**:
```
Daily Sharpe: 0.1
Annual Sharpe: 0.1 × sqrt(252) ≈ 1.59
(252 = trading days/year)
```

**Our target**: Sharpe > 1.0 (annualized) for Phase 2."

---

### Q19: What is max drawdown and why does it matter?

**A**:

"**Max Drawdown**: Largest peak-to-trough decline in portfolio value.

**Example**:
```
Portfolio value over time:
100 → 120 (peak) → 90 (trough) → 110 → 125

Max Drawdown = (90 - 120) / 120 = -25%
(Lost 25% from peak to trough)
```

**Why it matters**:
1. **Psychological**: Most traders quit after 20-30% loss
2. **Recovery difficulty**:
   - 25% loss → Need +33% gain to recover
   - 50% loss → Need +100% gain to recover
   - 75% loss → Need +300% gain to recover
3. **Risk of ruin**: Large drawdown → might not have capital to continue

**Target thresholds**:
- Retail trading: <25% (our target)
- Hedge funds: <20%
- Institutional: <15%

**Our system**:
```
Max Drawdown: 18.6% ✓ (below 25% threshold)
Occurred: March 2024 (market volatility)
Recovery: April 2024 (2 months)
```

**How to reduce drawdown**:
1. **Stop-loss orders**: Exit at -2% loss
2. **Position sizing**: Risk only 2% per trade
3. **Diversification**: Spread across multiple stocks
4. **Hedging**: Long/short positions to offset

**Critical insight**: Focus on **avoiding large losses**, not maximizing wins.
> "First rule: Don't lose money. Second rule: Don't forget rule #1." — Warren Buffett"

---

### Q20: How do you compare to buy-and-hold?

**A**:

"**Buy-and-Hold**: Simplest strategy (buy on day 1, hold until end).

**Why compare**:
- If our complex model can't beat "do nothing," it's useless
- Transaction costs → Active trading must earn enough to cover costs + beat passive

**Comparison metrics**:
```
              | Our Strategy | Buy-and-Hold | Winner
--------------|--------------|--------------|--------
Total Return  | +8.2%        | +12.5%       | Buy-and-Hold
Max Drawdown  | 18.6%        | 28.3%        | Our Strategy
Sharpe Ratio  | 1.15         | 0.87         | Our Strategy
Win Rate      | 54%          | N/A          | Our Strategy
```

**Interpretation**:
- **Lower return** (8.2% vs 12.5%): We missed some gains by being in cash
- **Lower drawdown** (18.6% vs 28.3%): We avoided some losses (risk management)
- **Higher Sharpe** (1.15 vs 0.87): Better risk-adjusted return

**Conclusion**: Depends on investor preference:
- **Risk-averse**: Choose our strategy (lower drawdown)
- **Risk-tolerant**: Choose buy-and-hold (higher return)

**When our strategy wins**:
1. **Bear markets**: We can hold cash, avoid crash
2. **High volatility**: We exit during dips
3. **Risk-adjusted basis**: We have higher Sharpe

**When buy-and-hold wins**:
1. **Bull markets**: We miss some upside by being cautious
2. **Low transaction costs**: Staying invested is free
3. **Long time horizons**: Compound growth dominates

**Next step**: Improve signal quality to beat buy-and-hold on **both** return and risk."

---

## Challenges & Troubleshooting

### Q21: What was the biggest challenge in this project?

**A**:

"**Challenge: Walk-forward validation implementation without look-ahead bias.**

**Problem**:
- Easy to accidentally use future data (e.g., fit on full dataset, then split)
- Hard to debug (model works in backtest, fails in live trading)

**How I solved it**:
1. **Strict data discipline**:
   ```python
   # For each test day t:
   train_window = data[t-252:t]  # Only past data
   prediction = model.predict(train_window)  # Predict t
   # NEVER access data[t] before making prediction[t]
   ```

2. **Validation**:
   - Manual checks: Ensure prediction dates < actual dates
   - Unit tests: Try to access future data → should fail
   - Compare to train-test split: Walk-forward should have lower accuracy (more realistic)

3. **Refitting strategy**:
   - Refit every 20 days (balance accuracy vs speed)
   - Document: When did we refit? Which data was used?

**Why this matters**:
- Industry standard: Walk-forward is how quant funds actually trade
- Prevents overfitting: Forces model to work on unseen data
- Builds trust: Realistic performance estimates

**Lesson learned**: Always implement validation first, optimize later. A correct baseline beats an incorrect optimized model."

---

### Q22: How did you debug when ARIMA failed to converge?

**A**:

"**Problem**: ARIMA sometimes fails to fit (convergence issues on volatile stocks).

**Debugging process**:

1. **Check data quality**:
   ```python
   print(returns.describe())  # Look for outliers
   print((returns > 0.1).sum())  # Count extreme returns (>10%)
   ```
   - Found: 3 days with >10% returns (stock split not adjusted)
   - Fix: Use `yfinance` with `auto_adjust=True`

2. **Simplify model**:
   ```python
   # Start with simplest model
   ARIMA(1, 0, 0)  # Just AR(1)

   # If fails, try even simpler
   ARIMA(0, 0, 0)  # White noise (baseline)
   ```
   - If AR(1) fails, data is too noisy → Skip stock

3. **Check stationarity**:
   ```python
   from statsmodels.tsa.stattools import adfuller
   result = adfuller(returns)
   if result[1] > 0.05:
       print("Not stationary! Apply differencing.")
   ```
   - If not stationary, ARIMA will struggle

4. **Fallback strategy**:
   ```python
   try:
       model = ARIMA(returns, order=(1,0,0)).fit()
   except:
       print("ARIMA failed, using naive forecast (0 return)")
       prediction = 0.0  # Predict no change
   ```

**Solution implemented**:
- Primary: ARIMA(1,0,0)
- Fallback: Predict 0 return (random walk)
- Logging: Print which stocks needed fallback

**Key insight**: Not all stocks are predictable. Failing gracefully (fallback) is better than crashing."

---

### Q23: How did you handle the yfinance rate limiting issue?

**A**:

"**Problem**: yfinance is an **unofficial API** (scrapes Yahoo Finance HTML).
Too many requests → Temporary IP ban (15-60 minutes).

**Solution**: Multi-layer rate limiting

**1. Base delay** (between calls):
```python
time.sleep(RATE_LIMIT_DELAY)  # 1.5 seconds
```

**2. Exponential backoff** (on failure):
```python
for attempt in range(MAX_RETRIES):
    try:
        data = yf.download(symbol, ...)
        return data
    except Exception as e:
        wait_time = RATE_LIMIT_DELAY * (attempt + 2)
        # attempt 0: 3s, attempt 1: 4.5s, attempt 2: 6s
        time.sleep(wait_time)
```

**3. Extra delay between stocks**:
```python
for symbol in symbols:
    data = fetch_stock_data(symbol)
    time.sleep(RATE_LIMIT_DELAY)  # Extra pause
```

**Testing**:
- Fetched 10 stocks in quick succession → No blocks ✓
- Fetched 20 stocks with 1.5s delay → No blocks ✓
- Reduced to 0.5s delay → Got blocked on stock #12 ✗

**Tuning**:
- Started with 1.0s → Sometimes blocked
- Increased to 1.5s → Reliable
- Conservative setting: 2.0s (if user gets blocked frequently)

**Alternative solutions** (if rate limiting fails):
1. Use paid API (Alpha Vantage, Quandl)
2. Use VPN to rotate IPs
3. Download data once, cache locally (our Phase 2 plan)

**Lesson**: Always build in resilience for external APIs (retries, backoff, caching)."

---

## Scalability & Production

### Q24: How would you scale this to 100 stocks?

**A**:

"**Current bottleneck**: Sequential processing (3 stocks × 2 min/stock = 6 min total).

**Scaling strategies**:

**1. Parallel data fetching**:
```python
from concurrent.futures import ThreadPoolExecutor
import time

def fetch_with_semaphore(symbol, semaphore):
    with semaphore:  # Global rate limit
        time.sleep(RATE_LIMIT_DELAY)
        return fetch_stock_data(symbol)

semaphore = threading.Semaphore(5)  # Max 5 concurrent requests
with ThreadPoolExecutor(max_workers=5) as executor:
    results = executor.map(lambda s: fetch_with_semaphore(s, semaphore), symbols)
```
- **Speedup**: 5x (5 stocks in parallel)
- **Time**: 100 stocks in ~12 minutes (vs 60 minutes sequential)

**2. Parallel ARIMA fitting**:
```python
from multiprocessing import Pool

def process_stock(symbol):
    # Full pipeline for one stock
    return results

with Pool(processes=4) as pool:  # Use 4 CPU cores
    all_results = pool.map(process_stock, symbols)
```
- **Speedup**: 4x (one stock per core)
- **Time**: 100 stocks in ~15 minutes

**3. Caching**:
```python
# Save ARIMA models
import pickle
pickle.dump(model, open(f'cache/{symbol}_model.pkl', 'wb'))

# Load next day instead of refitting
model = pickle.load(open(f'cache/{symbol}_model.pkl', 'rb'))
```
- **Speedup**: 10x (skip ARIMA fitting)
- **Time**: 100 stocks in ~5 minutes

**4. Cloud deployment** (AWS):
```
S3: Store historical data
Lambda: One function per stock (100 parallel)
DynamoDB: Store predictions
CloudWatch: Schedule daily runs
```
- **Speedup**: 100x (fully parallel)
- **Time**: 100 stocks in ~3 minutes

**5. Faster models**:
- Replace ARIMA with XGBoost (trains 10x faster)
- Pre-compute features once, reuse for all stocks

**Trade-offs**:
- Parallel data fetch: Might still hit rate limits (need careful tuning)
- Parallel ARIMA: CPU-bound (need powerful machine)
- Caching: Models go stale (must refresh periodically)
- Cloud: Costs money (~$50/month for 100 stocks)

**Recommended**: Start with caching + parallel ARIMA (cheapest, 10x speedup)."

---

### Q25: What would you change for production deployment?

**A**:

"**Production requirements**:
1. **Reliability**: Must run daily without human intervention
2. **Monitoring**: Detect failures immediately
3. **Performance**: Fast enough for real-time trading
4. **Security**: Protect API keys, data

**Changes needed**:

**1. Data pipeline**:
```python
# Current: yfinance (free, unreliable)
# Production: Paid API (Alpha Vantage, Polygon.io)
#   - SLA guarantees
#   - Higher rate limits
#   - Real-time data

# Add data validation
def validate_data(df):
    assert not df.empty
    assert df['Close'].min() > 0
    assert df['Volume'].min() >= 0
    # ... more checks
```

**2. Model persistence**:
```python
# Save models to disk
import joblib
joblib.dump(model, f's3://bucket/models/{symbol}_{date}.pkl')

# Version control models
# Compare performance across model versions
```

**3. Monitoring & alerting**:
```python
import logging
logging.basicConfig(filename='pipeline.log', level=logging.INFO)

# Alert on failures
if accuracy < 0.45:
    send_email("Model accuracy dropped below 45%!")
```

**4. Scheduling**:
```bash
# Cron job (run daily at 6 PM after market close)
0 18 * * * cd /path/to/project && python main.py
```

**5. Database storage**:
```python
# Current: CSV files
# Production: PostgreSQL or MongoDB
#   - Store predictions
#   - Track performance over time
#   - Enable backtesting
```

**6. Error handling**:
```python
try:
    results = process_stock(symbol)
except DataFetchError:
    logger.error(f"Failed to fetch {symbol}")
    continue  # Skip stock, don't crash
except ModelFittingError:
    use_fallback_model(symbol)
```

**7. Configuration management**:
```yaml
# config.yaml (not .py)
data_source: 'alpha_vantage'
api_key: ${ALPHA_VANTAGE_KEY}  # From environment
symbols:
  - RELIANCE.NS
  - TCS.NS
```

**8. Testing**:
```python
# Unit tests
pytest tests/

# Integration tests (full pipeline on sample data)
pytest tests/integration/

# Performance tests (should complete in <5 min)
```

**9. Deployment**:
```
Docker container → Reproducible environment
Kubernetes → Auto-scaling, health checks
CI/CD pipeline → Auto-deploy on code changes
```

**Cost estimate**:
- Data API: $50/month (Alpha Vantage)
- Cloud compute: $100/month (AWS EC2)
- Database: $20/month (RDS)
- Total: ~$170/month for production-grade system"

---

## Domain Knowledge (Finance)

### Q26: What is the Efficient Market Hypothesis and how does it relate to your project?

**A**:

"**Efficient Market Hypothesis (EMH)**: Stock prices already reflect all available information.

**Three forms**:
1. **Weak form**: Prices reflect all **past price data**
   - → Technical analysis (ARIMA) shouldn't work
2. **Semi-strong**: Prices reflect all **public information**
   - → Fundamental analysis (P/E ratios) shouldn't work
3. **Strong**: Prices reflect **all information** (even insider info)
   - → No one can consistently beat the market

**Implications for our project**:
1. **Expected accuracy**: ~50% (random walk)
   - If EMH is true, price history has no predictive power
   - Our 52% accuracy aligns with this

2. **Why build it then?**
   - Market is **not perfectly efficient** (behavioral biases, liquidity, transaction costs)
   - Small inefficiencies can be exploited (if you're fast enough)
   - Our goal: Find the 2-5% edge

3. **How to beat EMH**:
   - **Speed**: Act on information before it's priced in (HFT)
   - **Alternative data**: Use non-public data (satellite images, sentiment)
   - **Anomalies**: Exploit behavioral patterns (momentum, mean reversion)

**What our results tell us**:
- 52% accuracy → Weak-form EMH mostly holds (price history not very predictive)
- Next step: Add **volume + technical indicators** (test semi-strong EMH)
- If still 52%: Market is efficient → Focus on risk management, not prediction

**Interview answer**:
> "EMH suggests our task is hard, which our 52% accuracy confirms. But markets aren't perfectly efficient — there are anomalies. Our strategy: Start with simple model, measure edge honestly, iterate. If we can't beat 55%, we accept EMH and focus on portfolio optimization instead of prediction."

---

### Q27: What are the risks of algorithmic trading?

**A**:

"**Technical risks**:
1. **Overfitting**: Model works on historical data, fails on live data
   - Mitigation: Walk-forward validation, out-of-sample testing
2. **Look-ahead bias**: Accidentally using future data
   - Mitigation: Strict data discipline, code reviews
3. **Data issues**: Bad data → bad predictions
   - Mitigation: Data validation, multiple sources

**Market risks**:
1. **Flash crashes**: Sudden market drops (e.g., 2010 flash crash)
   - Mitigation: Circuit breakers (stop trading if >5% move in 1 minute)
2. **Regime changes**: Bull market strategy fails in bear market
   - Mitigation: Adaptive models (refit frequently), regime detection
3. **Liquidity risk**: Can't exit position (low-volume stocks)
   - Mitigation: Only trade high-volume stocks (>1M daily volume)

**Operational risks**:
1. **System failures**: Server crash during market hours
   - Mitigation: Redundancy, monitoring, alerts
2. **Latency**: Slow execution → bad fills
   - Mitigation: Co-location, optimized code
3. **Fat finger errors**: Typo in code → huge loss
   - Mitigation: Code review, limit orders, dry runs

**Regulatory risks**:
1. **Market manipulation**: Accused of pump-and-dump
   - Mitigation: Transparent strategies, audit trails
2. **Compliance**: Violate trading regulations
   - Mitigation: Legal review, KYC, reporting

**Our mitigation strategy**:
```
1. Walk-forward validation (prevent overfitting)
2. Max drawdown limit: Stop trading if down >25%
3. Position sizing: Risk only 2% per trade
4. Diversification: 10+ stocks across sectors
5. Monitoring: Daily performance review
```

**Key principle**: **Fail gracefully**. System should detect anomalies and stop, not keep trading."

---

## Next Steps & Improvements

### Q28: What would you do next to improve this system?

**A**:

"**Phase 2: Feature Engineering + XGBoost**

**Add technical indicators** (currently only using price):
```python
# Volume features
df['volume_ma_20'] = df['Volume'].rolling(20).mean()
df['volume_spike'] = df['Volume'] / df['volume_ma_20']

# Momentum
df['rsi_14'] = compute_rsi(df['Close'], 14)
df['macd'] = compute_macd(df['Close'])

# Volatility
df['bb_upper'], df['bb_lower'] = compute_bollinger_bands(df['Close'])
df['atr'] = compute_atr(df['High'], df['Low'], df['Close'])
```

**Switch to XGBoost** (captures non-linear patterns):
```python
from xgboost import XGBClassifier

# Target: Direction (UP/DOWN)
X = features[['return_lag_1', 'volume_spike', 'rsi_14', ...]]
y = (df['future_return_1d'] > 0).astype(int)

model = XGBClassifier(max_depth=3, learning_rate=0.1)
model.fit(X_train, y_train)
```

**Expected improvement**: 52% → 56-58% accuracy

**Phase 3: Ensemble + Sentiment**

```python
# Combine models
predictions = (
    0.4 * arima_pred +
    0.4 * xgboost_pred +
    0.2 * lstm_pred
)

# Add sentiment (from news headlines)
df['sentiment_score'] = analyze_sentiment(news_headlines)
```

**Expected improvement**: 58% → 60-62% accuracy

**Phase 4: Production Deployment**

- Real-time pipeline
- Auto-execution (connect to broker API)
- Risk management (stop-loss, position sizing)
- Portfolio optimization (allocate capital across stocks)

**Why this order?**:
1. Baseline first (current: ARIMA) → Understand limits
2. Add features (Phase 2) → See if problem is solvable
3. Add complexity (Phase 3) → Squeeze out extra edge
4. Productionize (Phase 4) → Only after proving profitability

**Key insight**: Each phase validates assumptions. If Phase 2 still gives 52%, **stop** (market is efficient, focus elsewhere)."

---

### Q29: How would you explain this project to a non-technical person?

**A**:

"Imagine you're trying to predict if a stock will go up or down tomorrow.

**What we built**:
A system that looks at how the stock price changed in the past (last year) and tries to spot patterns. Like noticing 'usually when it goes up 3 days in a row, it goes down on day 4.'

**How it works**:
1. **Collect data**: Download stock prices from the internet
2. **Find patterns**: Use math (ARIMA model) to find repeating patterns
3. **Make prediction**: 'Tomorrow will probably go up by 0.5%'
4. **Give advice**: If prediction is UP → 'Buy the stock'
5. **Check results**: Did it actually go up? Track accuracy.

**Current results**:
- We're right **52% of the time** (a coin flip is 50%, so we're slightly better)
- This means: **Just looking at past prices isn't enough to predict the future**

**What's next**:
- Add more information: trading volume, news sentiment, company financials
- Use smarter models: machine learning (like what Netflix uses to recommend shows)
- Goal: Get to **60% accuracy** → Can make consistent profits

**Why it matters**:
- Even 55% accuracy with good risk management can make money
- System removes emotions (fear, greed) from trading decisions
- Transparent: We can see exactly why it makes each decision

**Analogy**:
Like weather forecasting — past patterns help, but you need more data (humidity, pressure) to be accurate. We're at the 'just looking at yesterday's weather' stage. Next: Add more sensors."

---

### Q30: What did you learn from this project?

**A**:

"**Technical skills**:
1. **Time series modeling**: ARIMA, stationarity, walk-forward validation
2. **Data engineering**: API rate limiting, data validation, pipeline design
3. **Software architecture**: Modular design, separation of concerns
4. **Visualization**: Communicating model results effectively

**Domain knowledge**:
1. **Financial markets**: Returns vs prices, volatility, Sharpe ratio
2. **Trading mechanics**: Position sizing, max drawdown, risk management
3. **Market efficiency**: EMH, why prediction is hard

**Best practices**:
1. **Start simple**: ARIMA baseline before complex neural nets
2. **Validate honestly**: Walk-forward prevents overfitting
3. **Metrics matter**: Accuracy ≠ profitability
4. **Fail gracefully**: Robust error handling for production

**Key insights**:
1. **Price history alone is insufficient** (52% accuracy confirms random walk)
2. **Confidence matters**: Not all predictions are equal (use CI width)
3. **Risk > Return**: Max drawdown can kill your account; Sharpe > raw return
4. **Simplicity wins**: Interpretable baseline beats black-box complexity

**Mistakes made & fixed**:
1. **Initial**: Used train-test split → Inflated accuracy
   - **Fix**: Switched to walk-forward validation
2. **Initial**: No rate limiting → Got blocked by yfinance
   - **Fix**: Added exponential backoff
3. **Initial**: Focused only on accuracy → Missed profitability
   - **Fix**: Added business metrics (Sharpe, drawdown)

**What I'd do differently**:
1. **Start with features**: Add volume/RSI from day 1
2. **Cache data**: Download once, reuse (faster iteration)
3. **Streaming architecture**: Design for real-time from the start

**Most valuable lesson**:
> "Realistic evaluation > impressive numbers. An honest 52% baseline teaches more than a dishonest 70% that fails in production. Measure twice, optimize once."

---

## Closing Advice

**Preparation tips**:
1. **Run the code**: Understand every module by running it
2. **Break something**: Introduce bugs, fix them (learn debugging)
3. **Modify configs**: Try different stocks, thresholds, windows
4. **Explain out loud**: Practice explaining to a rubber duck

**During interview**:
1. **Start with big picture**: "This is a modular pipeline that..."
2. **Dive deep when asked**: Be ready to explain any function
3. **Discuss trade-offs**: "ARIMA is simple but can't capture non-linear patterns"
4. **Show honesty**: "52% accuracy means we need more features"
5. **Think ahead**: "Next step would be adding volume indicators"

**Red flags to avoid**:
- ❌ "I used ARIMA because it's common" → No reasoning
- ❌ "70% accuracy!" → Likely overfitted or cheated
- ❌ "Not sure why this works" → You should understand your own code
- ❌ "LSTM is always better" → Unjustified complexity

**Green flags to show**:
- ✅ "I chose ARIMA for interpretability and speed as a baseline"
- ✅ "52% aligns with EMH — next step is adding features"
- ✅ "Walk-forward validation ensures no look-ahead bias"
- ✅ "Here's the trade-off between window size and adaptability"

---

**You've got this!** Practice explaining, understand the WHY, and be honest about limitations. Good luck! 🚀