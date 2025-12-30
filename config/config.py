"""
Configuration Module

PURPOSE:
    Centralized configuration for the entire stock signal prediction system.
    All parameters (symbols, dates, thresholds, API limits) are defined here.

WHY CENTRALIZED CONFIG:
    - Single source of truth for all settings
    - Easy to experiment (change TRAIN_RATIO, ARIMA window, signal thresholds)
    - No hardcoded values scattered across modules
    - Reproducibility: change config once, entire pipeline adapts

OUTPUTS:
    - Constants used by all other modules
    - No computation, just parameter definitions

INTERVIEW NOTES:
    Q: "Why not use environment variables or a YAML file?"
    A: "For this baseline system, a simple .py file is sufficient.
        It's version-controlled, type-safe (Python variables), and easy to read.
        For production, I'd migrate to config.yaml + env vars for secrets."
"""

# ==============================================================================
# STOCK SYMBOLS
# ==============================================================================
# Indian stocks on NSE (National Stock Exchange)
# .NS suffix required for yfinance
SYMBOLS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS']

# ==============================================================================
# DATE RANGE
# ==============================================================================
START_DATE = '2020-01-01'
END_DATE = '2025-12-01'

# ==============================================================================
# TRAIN/TEST SPLIT
# ==============================================================================
# 80% train, 20% test
# WHY: Standard ML practice - need enough test data to validate performance
TRAIN_RATIO = 0.8

# ==============================================================================
# ARIMA SETTINGS
# ==============================================================================
# Rolling window for walk-forward validation (in trading days)
# UPDATED: Support multiple window sizes for different strategies
# WHY DIFFERENT WINDOWS:
#   - 50 days: Short-term trends, responsive to recent market changes
#   - 200 days: Long-term trends, smoother but lags more
#   - 252 days: ~1 trading year, balance between responsiveness and stability
#
# RESEARCH FINDINGS (based on market analysis):
#   - 50-day MA: Short-term trend indicator, catches quick reversals
#   - 200-day MA: Long-term trend indicator, filters out noise
#   - Using both together enables golden cross/death cross detection
#   - 250+ days can miss short-term trading opportunities
ROLLING_WINDOW = 200  # Changed from 252 to 200 (standard long-term period)
ROLLING_WINDOW_SHORT = 50  # Short-term rolling window for responsive predictions
ROLLING_WINDOW_LONG = 200  # Long-term rolling window for stable trends

# Refit model every N steps
# WHY: Refitting every day is slow. Every 20 days balances accuracy vs speed.
#      Markets don't change drastically in 20 days.
REFIT_EVERY = 20

# ARIMA order auto-selection settings
# If auto_arima is too slow, use these fixed orders
DEFAULT_ARIMA_ORDER = (1, 0, 0)  # AR(1) model - simplest autoregressive
MAX_P = 5  # Maximum AR terms
MAX_Q = 5  # Maximum MA terms
MAX_D = 2  # Maximum differencing

# ==============================================================================
# SIGNAL THRESHOLDS
# ==============================================================================
# Predicted return > BUY_THRESHOLD  BUY signal
# Predicted return < SELL_THRESHOLD  SELL signal
# Otherwise  HOLD signal

# OPTIMIZED THRESHOLDS based on ARIMA prediction ranges
# Typical ARIMA predictions: +/-0.001 to +/-0.003 (0.1% to 0.3%)
#
# LOWERED THRESHOLD to capture TCS trades (TCS predictions ~0.03%)
BUY_THRESHOLD = 0.0  # Buy if predicted return > 0.01%
SELL_THRESHOLD = -0.0  # Sell if predicted return < -0.01%

# Previous experiments:
# BUY_THRESHOLD = 0.0     → 68% BUY, 32% SELL, 0% HOLD (too noisy, lost money)
# BUY_THRESHOLD = 0.005   → 0% BUY, 0% SELL, 100% HOLD (too strict, no trades)
# BUY_THRESHOLD = 0.002   → ~15% BUY, ~15% SELL, ~70% HOLD (balanced)
# BUY_THRESHOLD = 0.0001  → Testing lower threshold to capture TCS signals

# ==============================================================================
# RATE LIMITING FOR YFINANCE
# ==============================================================================
# CRITICAL: yfinance has unofficial API limits
# Too many requests  temporary IP ban

# Delay between API calls (seconds)
# WHY 1.5s: Safe buffer to avoid rate limiting
# Can increase to 2.0s if you still get blocked
RATE_LIMIT_DELAY = 1.5

# Maximum retry attempts for failed requests
# WHY 3: Temporary network issues are common; 3 retries usually succeed
MAX_RETRIES = 3

# Exponential backoff multiplier
# If first retry fails, wait RATE_LIMIT_DELAY * (attempt + 2) seconds
# attempt 1: 1.5s, attempt 2: 4.5s, attempt 3: 7.5s
# WHY: Gives API time to recover if there's temporary congestion

# ==============================================================================
# VISUALIZATION SETTINGS
# ==============================================================================
# Number of recent days to show in signal overlay plots
# WHY 60: Last ~3 months of trading. Enough to see patterns, not cluttered.
PLOT_LAST_N_DAYS = 60

# Output image quality (DPI)
# WHY 150: Good balance between file size and clarity
# Increase to 300 for publication-quality plots
FIGURE_DPI = 150

# Color scheme for signals
SIGNAL_COLORS = {
    'BUY': 'green',
    'SELL': 'red',
    'HOLD': 'gray'
}

# Plot style
PLOT_STYLE = 'seaborn-v0_8-whitegrid'

# ==============================================================================
# OUTPUT PATHS
# ==============================================================================
# All generated files (plots, reports) go here
OUTPUT_DIR = 'outputs'

# ==============================================================================
# VALIDATION THRESHOLDS (SUCCESS CRITERIA)
# ==============================================================================
# Technical metrics targets
MIN_DIRECTION_ACCURACY = 0.55  # >55% directional accuracy
MAX_MAE = 0.03  # Mean Absolute Error < 3%

# Business metrics targets
MIN_WIN_RATE = 0.52  # >52% of trades profitable
MAX_DRAWDOWN = 0.25  # Max drawdown < 25%
MIN_SHARPE = 0.0  # Positive risk-adjusted return

# ==============================================================================
# FEATURE ENGINEERING & TECHNICAL INDICATORS
# ==============================================================================
# UPDATED: Now implementing in current phase based on market research

# Simple Moving Averages (SMA)
# RESEARCH: Golden Cross (SMA50 > SMA200) and Death Cross (SMA50 < SMA200)
# are widely used trend-following signals
SMA_PERIODS = [20, 50, 200]  # Standard periods used in market analysis
SMA_SHORT = 50   # Short-term MA for golden/death cross detection
SMA_LONG = 200   # Long-term MA for golden/death cross detection

# RSI (Relative Strength Index)
# Used to identify oversold (<30) and overbought (>70) conditions
RSI_PERIOD = 14  # Standard 14-day RSI
RSI_OVERSOLD = 30  # Buy signal when RSI < 30
RSI_OVERBOUGHT = 70  # Sell signal when RSI > 70

# Volume Analysis
# High volume on dips indicates strong buying interest (confirms dip buy)
VOLUME_MA_PERIOD = 20  # 20-day volume moving average
VOLUME_SPIKE_THRESHOLD = 1.5  # Volume > 1.5x MA indicates high interest

# Dip Detection Settings
# Based on research: dips identified by price drops from recent highs
DIP_LOOKBACK_PERIOD = 20  # Look back 20 days for recent high
DIP_THRESHOLD = 0.03  # 3% drop from recent high = dip
SUPPORT_TOUCH_TOLERANCE = 0.01  # 1% tolerance for support level detection

# Technical indicators to calculate (for comprehensive analysis)
TECHNICAL_INDICATORS = [
    'SMA_20',  # 20-day Simple Moving Average
    'SMA_50',  # 50-day Simple Moving Average (for golden/death cross)
    'SMA_200',  # 200-day Simple Moving Average (for golden/death cross)
    'RSI_14',  # 14-day Relative Strength Index (oversold/overbought)
    'MACD',    # Moving Average Convergence Divergence
    'BB_upper',  # Bollinger Bands (volatility)
    'BB_lower',
    'Volume_MA_20',  # Volume moving average (for volume confirmation)
    'ATR_14',  # Average True Range (volatility measure)
    'Support_Level',  # Detected support levels
    'Recent_High',  # Recent high for dip detection
]

# WHY NOW: Market research shows these indicators are essential for:
# 1. Dip identification (SMA, support levels, volume)
# 2. Trend confirmation (golden/death cross)
# 3. Entry/exit timing (RSI oversold/overbought)
# Starting with price history alone gives ~50% accuracy (random).
# Adding these features should improve to 55-60% if patterns exist.

# ==============================================================================
# LOGGING
# ==============================================================================
# Verbosity level
VERBOSE = True  # Print detailed progress messages

# Log file (for production)
LOG_FILE = None  # Set to 'logs/pipeline.log' to enable file logging
