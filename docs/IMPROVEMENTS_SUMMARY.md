# Stock Trading Signals - Technical Analysis Improvements

## Overview
Based on market research and real-world trading practices, this document summarizes the improvements made to the stock market trading signals system. These enhancements focus on **dip identification, SMA-based trend analysis, and improved signal visualization**.

---

## What Was Improved

### 1. **Rolling Window Configuration** ✅
**Location**: [config.py](config/config.py#L60-L62)

**Changes**:
- Changed from single window (252 days) to multiple configurable windows
- `ROLLING_WINDOW` = 200 days (long-term, standard market practice)
- `ROLLING_WINDOW_SHORT` = 50 days (short-term, responsive)
- `ROLLING_WINDOW_LONG` = 200 days (long-term, stable)

**Why**:
- 250+ days can miss short-term trading opportunities
- 50 & 200 days are industry-standard periods
- Enables golden cross/death cross detection

---

### 2. **Technical Indicators Implementation** ✅
**Location**: [preprocessing/preprocessor.py](preprocessing/preprocessor.py#L155-L444)

#### New Functions Added:

**a) Simple Moving Averages (SMA)**
- `calculate_sma()`: Calculates SMA for 20, 50, and 200 day periods
- **Market Usage**:
  - SMA 20: Short-term trend
  - SMA 50: Medium-term trend (for crossovers)
  - SMA 200: Long-term trend (major support/resistance)

**b) Golden Cross & Death Cross Detection**
- `detect_golden_death_cross()`: Detects SMA 50 vs SMA 200 crossovers
- **Golden Cross**: SMA 50 crosses ABOVE SMA 200 → **BUY signal** (bullish trend)
- **Death Cross**: SMA 50 crosses BELOW SMA 200 → **SELL signal** (bearish trend)

**c) RSI (Relative Strength Index)**
- `calculate_rsi()`: Calculates 14-day RSI
- **Interpretation**:
  - RSI < 30: Oversold (potential BUY)
  - RSI > 70: Overbought (potential SELL)
  - Confirms dip buying opportunities

**d) Dip Detection** 🎯
- `detect_dips()`: Identifies price drops from recent highs
- **Detects**:
  - First dip (often deepest)
  - Second dip (retesting support)
  - Third dip (strong support confirmation - **BEST ENTRY**)
- **Parameters**:
  - `DIP_THRESHOLD`: 3% drop from recent high
  - `DIP_LOOKBACK_PERIOD`: 20 days

**e) Volume Analysis**
- `calculate_volume_indicators()`: Volume MA and spike detection
- **Why**: High volume on dips = strong buying interest (confirms buy signal)

**f) Support Level Detection**
- `detect_support_levels()`: Identifies price floors where buying occurs
- **Why**: Buying near support = low-risk entry

---

### 3. **Enhanced Visualizations** ✅
**Location**: [visualization/plots.py](visualization/plots.py#L114-L817)

#### Updated: `plot_signals_on_price()`
Now shows:
- ✅ SMA 50 and SMA 200 lines (orange & purple)
- ✅ Golden Cross markers (gold stars ⭐)
- ✅ Death Cross markers (red X)
- ✅ Dip zones (yellow shading)
- ✅ Support levels (brown dotted line)
- ✅ Volume chart with spike detection
- ✅ Volume MA (20-day)

#### NEW: `plot_dip_analysis()` 🆕
Dedicated chart for dip trading analysis:
- Shows **1st, 2nd, 3rd dips** with labels
- Different colors for each dip sequence
- Highlights BUY signals on dips (dark green) vs not on dips (light green)
- RSI subplot showing oversold conditions
- Recent high and support level lines

**Output**: `outputs/{symbol}_dip_analysis.png`

---

## Key Concepts (From Market Research)

### Golden Cross Strategy
- **When**: SMA 50 crosses above SMA 200
- **Signal**: Strong bullish trend confirmed
- **Action**: BUY and hold long-term
- **Note**: Lagging indicator (confirms existing trend)

### Death Cross Strategy
- **When**: SMA 50 crosses below SMA 200
- **Signal**: Strong bearish trend confirmed
- **Action**: SELL or avoid buying
- **Note**: Widely followed by institutional investors

### Dip Buying Strategy
**Research Sources**:
- [Britannica Money - Buy the Dip](https://www.britannica.com/money/buy-the-dip)
- [StocksToTrade - Buy the Dip Guide](https://stockstotrade.com/buy-the-dip/)
- [TrendSpider - Rolling Window Indicators](https://trendspider.com/learning-center/enhancing-your-trading-strategy-with-rolling-window-indicators/)

**Best Practices**:
1. ✅ **Only buy dips in UPTRENDS** (not downtrends!)
2. ✅ **Confirm with volume** - High volume on dip = strong support
3. ✅ **Confirm with RSI** - RSI < 30 = oversold (better entry)
4. ✅ **Use support levels** - Buy near support, set stop-loss below
5. ✅ **Third dip is often best** - Support confirmed multiple times

**Dip Types**:
- **1st Dip**: Initial drop, highest risk
- **2nd Dip**: Retesting support, medium risk
- **3rd Dip**: Strong support confirmation, **lowest risk** ⭐

---

## How to Use

### 1. Run the Pipeline
```bash
python main.py
```

### 2. Check the Outputs
The system now generates **7 visualizations** per stock (previously 6):

1. `{symbol}_signals.png` - **Enhanced** with SMA, crossovers, dips, volume
2. `{symbol}_dip_analysis.png` - **NEW** dip trading analysis chart
3. `{symbol}_cumulative_returns.png` - Strategy vs buy-and-hold
4. `{symbol}_scatter.png` - Actual vs predicted returns
5. `{symbol}_error_dist.png` - Prediction error distribution
6. `{symbol}_signal_dist.png` - BUY/SELL/HOLD distribution
7. `{symbol}_direction_breakdown.png` - UP vs DOWN day accuracy

### 3. Analyze Dips

**Look for**:
- **Yellow/orange shaded zones** = Dips detected
- **"DIP 1", "DIP 2", "DIP 3"** labels = Dip sequence
- **Dark green triangles** = BUY signals on dips (good entries) ✅
- **Light green triangles** = BUY signals not on dips (less optimal)
- **RSI < 30** = Oversold condition (confirms dip buy)

---

## Configuration Options

### Adjust Dip Detection Sensitivity
Edit [config.py](config/config.py#L179-L183):

```python
DIP_LOOKBACK_PERIOD = 20  # Look back 20 days for recent high
DIP_THRESHOLD = 0.03      # 3% drop = dip (increase for fewer dips)
```

### Adjust Volume Spike Threshold
```python
VOLUME_SPIKE_THRESHOLD = 1.5  # Volume > 1.5x MA = spike
```

### Adjust RSI Levels
```python
RSI_OVERSOLD = 30   # Buy when RSI < 30
RSI_OVERBOUGHT = 70  # Sell when RSI > 70
```

### Change SMA Periods
```python
SMA_PERIODS = [20, 50, 200]  # Calculate these SMAs
SMA_SHORT = 50   # For golden/death cross
SMA_LONG = 200   # For golden/death cross
```

---

## Technical Details

### New DataFrame Columns Added

After preprocessing, the DataFrame now includes:

**SMA Indicators**:
- `SMA_20`, `SMA_50`, `SMA_200`

**Crossover Detection**:
- `SMA_Trend`: 1 = bullish, 0 = bearish
- `Golden_Cross`: 1 if SMA 50 crossed above SMA 200
- `Death_Cross`: 1 if SMA 50 crossed below SMA 200

**Dip Detection**:
- `Recent_High`: Rolling 20-day high
- `Drop_From_High`: % drop from recent high
- `Is_Dip`: 1 if drop > threshold
- `Dip_Sequence`: 1, 2, 3, ... (counts dip occurrences)

**RSI**:
- `RSI`: 0-100 scale
- `RSI_oversold`: 1 if RSI < 30
- `RSI_overbought`: 1 if RSI > 70

**Volume**:
- `Volume_MA`: 20-day volume moving average
- `Volume_Ratio`: Current volume / Volume MA
- `Volume_Spike`: 1 if volume > 1.5x MA

**Support Levels**:
- `Support_Level`: Rolling 20-day low
- `Distance_From_Support`: % above support
- `At_Support`: 1 if within 1% of support

---

## Example Interpretation

### Scenario 1: Strong Buy Signal ✅
- Price drops 3% from recent high → **Dip #3** detected
- RSI drops to 25 → **Oversold**
- Volume spike (2x average) → **Strong buying interest**
- Price near support level → **Low risk entry**
- **ARIMA predicts positive return** → BUY signal on dip

**Action**: **BUY** (high confidence)

### Scenario 2: Golden Cross Confirmation ✅
- SMA 50 crosses above SMA 200 → **Golden Cross**
- Price > SMA 50 > SMA 200 → **Strong uptrend**
- Volume increasing → **Trend confirmed**

**Action**: **HOLD** or buy more (uptrend confirmed)

### Scenario 3: Warning - Avoid ⚠️
- Death Cross detected → **Bearish trend**
- Price drops 5% but RSI still at 50 → **Not oversold** (could drop more)
- Low volume → **Weak support**

**Action**: **WAIT** (not a good dip to buy)

---

## Next Steps (Future Improvements)

1. **Fibonacci Retracement Levels** - Identify 38.2%, 50%, 61.8% retracements
2. **MACD Indicator** - Trend momentum confirmation
3. **Bollinger Bands** - Volatility and overbought/oversold
4. **Multi-timeframe Analysis** - Compare daily, weekly, monthly trends
5. **Backtesting with New Signals** - Test golden/death cross + dip buying strategy

---

## Testing

To test the new features:

```bash
# Run the full pipeline
python main.py

# Check outputs folder for new charts
ls outputs/

# Look for:
# - *_signals.png (should show SMA lines and crossovers)
# - *_dip_analysis.png (NEW chart showing dip sequences)
```

---

## Troubleshooting

### If indicators are not showing in plots:

**Check 1**: Ensure preprocessing includes technical indicators
```python
df_processed = preprocess_stock(df, symbol='STOCK',
                                 include_technical_indicators=True)
```

**Check 2**: Verify enough data for SMA 200
- Need at least 200+ days of data
- SMA 200 will have NaN for first 199 days

**Check 3**: Check console output
- Should see: "Calculating SMA for periods: [20, 50, 200]..."
- Should see: "X Golden Cross, Y Death Cross detected"

---

## Summary

This update transforms the stock trading system from a basic ARIMA predictor into a **comprehensive technical analysis platform** that:

✅ Identifies dips (1st, 2nd, 3rd) with proper sequencing
✅ Detects golden cross/death cross trend confirmations
✅ Analyzes volume for buy signal confirmation
✅ Shows RSI oversold/overbought conditions
✅ Visualizes support levels and dip zones
✅ Uses industry-standard 50/200 day periods
✅ Provides clearer signal placement relative to market structure

**The system now aligns with real-world trading practices** as researched from financial education sources.

---

**Research Sources**:
- [When and How to Buy the Dip on a Stock | Britannica Money](https://www.britannica.com/money/buy-the-dip)
- [Buy the Dip: What It Is, Indicators, & How to Do It](https://stockstotrade.com/buy-the-dip/)
- [Enhancing Your Trading Strategy with Rolling Window Indicators | TrendSpider](https://trendspider.com/learning-center/enhancing-your-trading-strategy-with-rolling-window-indicators/)
- [200 Day Moving Average: A Stock Trading Guide • Benzinga](https://www.benzinga.com/money/200-day-moving-average)

---

*Last Updated: 2025-12-17*
