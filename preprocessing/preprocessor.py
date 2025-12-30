"""
Preprocessing Module

PURPOSE:
    Transform raw OHLCV price data into stationary returns suitable for ARIMA modeling.
    Creates target variables (future returns) for prediction.

INPUTS:
    - Raw DataFrame from data_loader: [Date, Open, High, Low, Close, Volume]

OUTPUTS:
    - Preprocessed DataFrame with added columns:
        - returns: Daily percentage returns (Close[t] - Close[t-1]) / Close[t-1]
        - log_returns: Log returns = ln(Close[t] / Close[t-1])
        - future_return_1d: Tomorrow's return (for prediction target)
        - future_return_5d: 5-day ahead return (for longer-term signals)
        - future_direction: Binary label (1=up, 0=down) based on future_return_1d

WHY RETURNS INSTEAD OF PRICES:
    - Stock prices are NON-STATIONARY (trend upward over time due to inflation, growth)
    - ARIMA requires STATIONARY data (mean and variance constant over time)
    - Returns are stationary: today's 2% gain is comparable to 2% gain 5 years ago
    - Stationarity allows ARIMA to learn repeatable patterns

WHY LOG RETURNS:
    - Mathematically convenient (additive over time)
    - Better for modeling (symmetric: +10% and -10% are equidistant)
    - Standard in finance research

WHY STATIONARITY TESTING (ADF):
    - Augmented Dickey-Fuller test checks if series has a unit root (non-stationary)
    - p-value < 0.05  Reject null hypothesis  Series IS stationary
    - If returns are NOT stationary, ARIMA predictions are unreliable

LIMITATIONS:
    - Returns calculations lose first row (no previous price to compare)
    - Future returns lose last N rows (no future data to predict)
    - Assumes market is continuous (gaps on weekends/holidays handled by pandas)
    - Does not account for transaction costs, slippage, or dividends (already adjusted in data_loader)

INTERVIEW NOTES:
    Q: "Why not use raw prices?"
    A: "Prices have a trend (non-stationary). ARIMA would just learn the trend
        (e.g., 'prices go up'), which doesn't generalize. Returns remove the trend
        and focus on daily fluctuations, which have more repeatable patterns."

    Q: "What if ADF test fails (returns not stationary)?"
    A: "Rare for daily returns. If it happens:
        1. Try differencing again (d=1 in ARIMA)
        2. Check for data errors (e.g., stock split not adjusted)
        3. Remove outliers (e.g., circuit breakers, flash crashes)"

    Q: "Why both simple and log returns?"
    A: "Simple returns are intuitive (2% gain). Log returns are better for modeling
        (additive, symmetric). We calculate both for flexibility. For ARIMA,
        we use simple returns (easier to interpret predictions)."
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.stattools import adfuller
from typing import Tuple, Dict, List
from config.config import (
    SMA_PERIODS, SMA_SHORT, SMA_LONG,
    RSI_PERIOD, RSI_OVERSOLD, RSI_OVERBOUGHT,
    VOLUME_MA_PERIOD, VOLUME_SPIKE_THRESHOLD,
    DIP_LOOKBACK_PERIOD, DIP_THRESHOLD, SUPPORT_TOUCH_TOLERANCE
)


def calculate_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate simple and log returns from close prices.

    Args:
        df: DataFrame with 'Close' column

    Returns:
        DataFrame with added columns: 'returns', 'log_returns'

    Formula:
        returns[t] = (Close[t] - Close[t-1]) / Close[t-1]
        log_returns[t] = ln(Close[t] / Close[t-1])

    Example:
        Day 1: Close = 100, Day 2: Close = 102
        returns = (102 - 100) / 100 = 0.02 (2%)
        log_returns = ln(102/100) = 0.0198 (≈2%)
    """
    print("  Calculating returns (converts prices to stationary series)...")

    # Simple percentage returns
    df['returns'] = df['Close'].pct_change()

    # Log returns (natural logarithm of price ratio)
    df['log_returns'] = np.log(df['Close'] / df['Close'].shift(1))

    # First row will have NaN (no previous price), will be dropped later
    n_returns = df['returns'].notna().sum()
    print(f"    [OK] {n_returns} return observations calculated")

    return df


def calculate_future_returns(df: pd.DataFrame, horizons: list = [1, 5]) -> pd.DataFrame:
    """
    Calculate future returns for prediction targets.

    Args:
        df: DataFrame with 'returns' column
        horizons: List of days ahead to predict (e.g., [1, 5] for 1-day and 5-day)

    Returns:
        DataFrame with added columns:
            - future_return_1d: Next day's return
            - future_return_5d: 5-day cumulative return
            - future_direction: 1 if future_return_1d > 0, else 0

    Example:
        If today's return is 2% and tomorrow's return will be 3%:
        future_return_1d[today] = 0.03 (what we want to predict)
        future_direction[today] = 1 (tomorrow will be UP)

    Note:
        Last N rows will have NaN (no future data available)
    """
    print("  Calculating future returns (prediction targets)...")

    for horizon in horizons:
        col_name = f'future_return_{horizon}d'

        if horizon == 1:
            # Simple shift: tomorrow's return
            df[col_name] = df['returns'].shift(-horizon)
        else:
            # Cumulative return over N days
            # (1 + r1) * (1 + r2) * ... - 1
            df[col_name] = (
                (1 + df['returns'])
                .rolling(window=horizon)
                .apply(lambda x: x.prod() - 1, raw=True)
                .shift(-horizon + 1)
            )

    # Binary direction label (for classification metrics)
    df['future_direction'] = (df['future_return_1d'] > 0).astype(int)

    n_valid = df['future_return_1d'].notna().sum()
    n_lost = len(df) - n_valid
    print(f"    [OK] Future returns calculated ({n_lost} rows at end have NaN - no future data)")

    return df


def calculate_sma(df: pd.DataFrame, periods: List[int] = None) -> pd.DataFrame:
    """
    Calculate Simple Moving Averages (SMA) for specified periods.

    Args:
        df: DataFrame with 'Close' column
        periods: List of periods to calculate (default: [20, 50, 200])

    Returns:
        DataFrame with added SMA columns

    What is SMA:
        SMA = Average of close prices over N days
        Example: SMA_50 = (Close[t] + Close[t-1] + ... + Close[t-49]) / 50

    Why SMA:
        - Smooths out price noise
        - Identifies trends (price above SMA = uptrend, below = downtrend)
        - SMA crossovers signal trend changes

    Market Usage:
        - SMA 20: Short-term trend
        - SMA 50: Medium-term trend
        - SMA 200: Long-term trend (major support/resistance)
    """
    if periods is None:
        periods = SMA_PERIODS

    print(f"  Calculating SMA for periods: {periods}...")

    for period in periods:
        col_name = f'SMA_{period}'
        df[col_name] = df['Close'].rolling(window=period).mean()

    print(f"    [OK] {len(periods)} SMA indicators calculated")
    return df


def calculate_rsi(df: pd.DataFrame, period: int = RSI_PERIOD) -> pd.DataFrame:
    """
    Calculate Relative Strength Index (RSI).

    Args:
        df: DataFrame with 'Close' column
        period: RSI period (default: 14 days)

    Returns:
        DataFrame with added 'RSI' column

    What is RSI:
        RSI = 100 - (100 / (1 + RS))
        RS = Average Gain / Average Loss over N days
        Range: 0-100

    Interpretation:
        - RSI < 30: Oversold (potential BUY signal)
        - RSI > 70: Overbought (potential SELL signal)
        - RSI = 50: Neutral

    Market Usage:
        - Identifies overbought/oversold conditions
        - Confirms dips (RSI < 30 + price at support = strong buy)
        - Divergence signals (price makes new low, RSI doesn't = reversal)
    """
    print(f"  Calculating RSI (period={period})...")

    # Calculate price changes
    delta = df['Close'].diff()

    # Separate gains and losses
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    # Calculate average gain and loss
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    # Calculate RS and RSI
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    df['RSI'] = rsi

    # Add oversold/overbought signals
    df['RSI_oversold'] = (rsi < RSI_OVERSOLD).astype(int)
    df['RSI_overbought'] = (rsi > RSI_OVERBOUGHT).astype(int)

    print(f"    [OK] RSI calculated (oversold={RSI_OVERSOLD}, overbought={RSI_OVERBOUGHT})")
    return df


def calculate_volume_indicators(df: pd.DataFrame, ma_period: int = VOLUME_MA_PERIOD) -> pd.DataFrame:
    """
    Calculate volume-based indicators.

    Args:
        df: DataFrame with 'Volume' column
        ma_period: Moving average period for volume (default: 20)

    Returns:
        DataFrame with volume indicators

    Indicators:
        - Volume_MA: Moving average of volume
        - Volume_Ratio: Current volume / Volume MA
        - Volume_Spike: 1 if volume > threshold * MA, else 0

    Market Usage:
        - High volume on dips = strong buying interest (confirms buy)
        - Low volume on rallies = weak trend (potential reversal)
        - Volume spike + price drop = panic selling or accumulation
    """
    print(f"  Calculating volume indicators (MA period={ma_period})...")

    # Volume moving average
    df['Volume_MA'] = df['Volume'].rolling(window=ma_period).mean()

    # Volume ratio (current vs average)
    df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']

    # Volume spike detection
    df['Volume_Spike'] = (df['Volume_Ratio'] > VOLUME_SPIKE_THRESHOLD).astype(int)

    spikes = df['Volume_Spike'].sum()
    print(f"    [OK] Volume indicators calculated ({spikes} volume spikes detected)")
    return df


def detect_dips(df: pd.DataFrame, lookback: int = DIP_LOOKBACK_PERIOD,
                threshold: float = DIP_THRESHOLD) -> pd.DataFrame:
    """
    Detect price dips from recent highs.

    Args:
        df: DataFrame with 'Close' column
        lookback: Period to look back for recent high (default: 20 days)
        threshold: Minimum drop percentage to qualify as dip (default: 3%)

    Returns:
        DataFrame with dip detection columns

    What is a Dip:
        Price drop of X% from recent high within Y days
        Example: Stock at 100, drops to 97 = 3% dip

    Dip Types:
        - First dip: Initial drop from high (often deepest)
        - Second dip: Retesting support (lower risk)
        - Third dip: Strong support confirmation (best entry)

    Market Usage:
        - Buy dips in uptrends (not downtrends!)
        - Confirm with volume (high volume = strong support)
        - Confirm with RSI (oversold = better entry)
    """
    print(f"  Detecting dips (lookback={lookback}, threshold={threshold:.1%})...")

    # Calculate recent high (highest close in lookback period)
    df['Recent_High'] = df['Close'].rolling(window=lookback).max()

    # Calculate drop from recent high
    df['Drop_From_High'] = (df['Close'] - df['Recent_High']) / df['Recent_High']

    # Identify dips (drop > threshold)
    df['Is_Dip'] = (df['Drop_From_High'] <= -threshold).astype(int)

    # Count consecutive dips (identify 1st, 2nd, 3rd dip)
    df['Dip_Sequence'] = 0
    in_dip = False
    dip_count = 0

    for i in range(len(df)):
        if df['Is_Dip'].iloc[i] == 1:
            if not in_dip:
                dip_count += 1
                in_dip = True
            df['Dip_Sequence'].iloc[i] = dip_count
        else:
            in_dip = False

    dips = df['Is_Dip'].sum()
    print(f"    [OK] {dips} dips detected ({threshold:.1%}+ drop from recent high)")
    return df


def detect_golden_death_cross(df: pd.DataFrame,
                               short_period: int = SMA_SHORT,
                               long_period: int = SMA_LONG) -> pd.DataFrame:
    """
    Detect Golden Cross and Death Cross signals.

    Args:
        df: DataFrame with SMA columns
        short_period: Short-term SMA period (default: 50)
        long_period: Long-term SMA period (default: 200)

    Returns:
        DataFrame with crossover detection columns

    Golden Cross:
        When SMA_50 crosses ABOVE SMA_200
        Signal: Strong bullish trend beginning
        Action: BUY (long-term uptrend confirmed)

    Death Cross:
        When SMA_50 crosses BELOW SMA_200
        Signal: Strong bearish trend beginning
        Action: SELL (long-term downtrend confirmed)

    Market Usage:
        - Widely followed by institutional investors
        - Lagging indicator (confirms trend, doesn't predict)
        - Best for long-term positions, not day trading
        - Combine with volume for confirmation
    """
    print(f"  Detecting Golden/Death Cross (SMA {short_period} vs {long_period})...")

    sma_short = f'SMA_{short_period}'
    sma_long = f'SMA_{long_period}'

    # Ensure SMAs exist
    if sma_short not in df.columns or sma_long not in df.columns:
        print(f"    [X] SMAs not found. Run calculate_sma() first.")
        return df

    # Current position: is short MA above long MA?
    df['SMA_Trend'] = (df[sma_short] > df[sma_long]).astype(int)
    # 1 = bullish (short > long), 0 = bearish (short < long)

    # Detect crossovers (change in SMA_Trend)
    df['SMA_Cross'] = df['SMA_Trend'].diff()
    # +1 = Golden Cross (bearish to bullish)
    # -1 = Death Cross (bullish to bearish)
    # 0 = No cross

    df['Golden_Cross'] = (df['SMA_Cross'] == 1).astype(int)
    df['Death_Cross'] = (df['SMA_Cross'] == -1).astype(int)

    golden = df['Golden_Cross'].sum()
    death = df['Death_Cross'].sum()

    print(f"    [OK] Crossovers detected: {golden} Golden Cross, {death} Death Cross")
    return df


def detect_support_levels(df: pd.DataFrame, tolerance: float = SUPPORT_TOUCH_TOLERANCE) -> pd.DataFrame:
    """
    Detect support levels (price floors where buying occurs).

    Args:
        df: DataFrame with 'Close' column
        tolerance: Price tolerance for support level (default: 1%)

    Returns:
        DataFrame with support level indicators

    What is Support:
        Price level where buying interest is strong enough to prevent further decline
        Example: Stock bounces at 100 multiple times = 100 is support

    Detection Method:
        - Find local minima (price bottoms)
        - Cluster nearby bottoms (within tolerance)
        - Support = price level touched 2+ times

    Market Usage:
        - Buy near support (low risk entry)
        - If support breaks = major sell signal
        - Stronger support = more times touched
    """
    print(f"  Detecting support levels (tolerance={tolerance:.1%})...")

    # Find local minima (simplified: lower than previous and next day)
    df['Is_Local_Min'] = (
        (df['Close'] < df['Close'].shift(1)) &
        (df['Close'] < df['Close'].shift(-1))
    ).astype(int)

    # For simplicity, use recent low as approximate support
    df['Support_Level'] = df['Close'].rolling(window=DIP_LOOKBACK_PERIOD).min()

    # Distance from support
    df['Distance_From_Support'] = (df['Close'] - df['Support_Level']) / df['Support_Level']

    # At support if within tolerance
    df['At_Support'] = (df['Distance_From_Support'] <= tolerance).astype(int)

    support_touches = df['At_Support'].sum()
    print(f"    [OK] Support levels detected ({support_touches} touches)")
    return df


def test_stationarity(series: pd.Series, name: str = "Series", alpha: float = 0.05) -> Dict:
    """
    Perform Augmented Dickey-Fuller test for stationarity.

    Args:
        series: Time series to test (e.g., returns)
        name: Name for display (e.g., "returns")
        alpha: Significance level (default 0.05)

    Returns:
        Dictionary with:
            - test_statistic: ADF test statistic
            - p_value: p-value
            - is_stationary: True if p_value < alpha
            - critical_values: Critical values at 1%, 5%, 10%

    Interpretation:
        - Null hypothesis: Series has a unit root (non-stationary)
        - p_value < 0.05  Reject null  Series IS stationary [OK]
        - p_value >= 0.05  Cannot reject null  Series might be non-stationary [X]

    Example:
        >>> result = test_stationarity(df['returns'], name="returns")
        >>> if result['is_stationary']:
        >>>     print("Safe to use ARIMA")
    """
    # Remove NaN values (ADF test requires complete data)
    series_clean = series.dropna()

    if len(series_clean) < 10:
        print(f"  [X] {name}: Too few observations ({len(series_clean)}) for ADF test")
        return {
            'test_statistic': None,
            'p_value': None,
            'is_stationary': False,
            'critical_values': {}
        }

    # Perform ADF test
    result = adfuller(series_clean, autolag='AIC')

    test_stat = result[0]
    p_value = result[1]
    critical_values = result[4]
    is_stationary = p_value < alpha

    # Display results
    print(f"\n  ADF Stationarity Test for '{name}':")
    print(f"    Test Statistic: {test_stat:.4f}")
    print(f"    p-value: {p_value:.4f}")
    print(f"    Critical Values:")
    for key, value in critical_values.items():
        print(f"      {key}: {value:.4f}")

    if is_stationary:
        print(f"    [OK] Result: STATIONARY (p < {alpha}) - Safe for ARIMA")
    else:
        print(f"    [X] Result: NON-STATIONARY (p >= {alpha}) - ARIMA unreliable")
        print(f"       Recommendation: Try differencing (d=1) or check data quality")

    return {
        'test_statistic': test_stat,
        'p_value': p_value,
        'is_stationary': is_stationary,
        'critical_values': critical_values
    }


def preprocess_stock(df: pd.DataFrame, symbol: str = "Stock",
                     include_technical_indicators: bool = True) -> pd.DataFrame:
    """
    Complete preprocessing pipeline for one stock.

    Args:
        df: Raw OHLCV DataFrame from data_loader
        symbol: Stock ticker (for display)
        include_technical_indicators: If True, calculate SMA, RSI, volume, dips (default: True)

    Returns:
        Clean DataFrame with returns, technical indicators, ready for modeling

    Steps:
        1. Calculate returns
        2. Calculate technical indicators (SMA, RSI, volume, dips)
        3. Detect golden/death cross
        4. Detect support levels
        5. Calculate future returns (targets)
        6. Test stationarity
        7. Drop NaN rows

    Example:
        >>> raw_df = fetch_stock_data('TCS.NS', '2020-01-01', '2025-12-01')
        >>> clean_df = preprocess_stock(raw_df, 'TCS.NS')
        >>> # Now ready for analysis with all indicators
    """
    print(f"\n{'-'*60}")
    print(f"PREPROCESSING: {symbol}")
    print(f"{'-'*60}")
    print(f"Input shape: {df.shape}")

    # Make a copy to avoid modifying original
    df_processed = df.copy()

    # Step 1: Calculate returns
    df_processed = calculate_returns(df_processed)

    # Step 2: Calculate technical indicators (NEW)
    if include_technical_indicators:
        print("\n  CALCULATING TECHNICAL INDICATORS:")
        print("  " + "="*56)

        # Simple Moving Averages (SMA 20, 50, 200)
        df_processed = calculate_sma(df_processed)

        # RSI (Relative Strength Index)
        df_processed = calculate_rsi(df_processed)

        # Volume indicators
        df_processed = calculate_volume_indicators(df_processed)

        # Dip detection
        df_processed = detect_dips(df_processed)

        # Golden/Death cross detection
        df_processed = detect_golden_death_cross(df_processed)

        # Support level detection
        df_processed = detect_support_levels(df_processed)

        print("  " + "="*56)
        print("  [OK] All technical indicators calculated\n")

    # Step 3: Calculate future returns (prediction targets)
    df_processed = calculate_future_returns(df_processed, horizons=[1, 5])

    # Step 4: Test stationarity of returns
    stationarity_result = test_stationarity(df_processed['returns'], name="returns")

    if not stationarity_result['is_stationary']:
        print("\n  ⚠ WARNING: Returns are not stationary!")
        print("     ARIMA predictions may be unreliable.")
        print("     Consider checking data quality or using differencing.")

    # Step 5: Drop rows with NaN values (from rolling calculations)
    initial_rows = len(df_processed)
    df_processed = df_processed.dropna()
    dropped_rows = initial_rows - len(df_processed)

    print(f"\n  Dropped {dropped_rows} rows with NaN values")
    print(f"    (from returns, indicators, and future returns)")

    # Step 6: Verify final dataset
    print(f"\n  [OK] Preprocessing complete")
    print(f"    Final shape: {df_processed.shape}")
    print(f"    Date range: {df_processed.index[0].date()} to {df_processed.index[-1].date()}")
    print(f"    Total columns: {len(df_processed.columns)}")

    # Step 7: Basic statistics
    print(f"\n  Return Statistics:")
    print(f"    Mean: {df_processed['returns'].mean():.4%}")
    print(f"    Std: {df_processed['returns'].std():.4%}")
    print(f"    Min: {df_processed['returns'].min():.4%}")
    print(f"    Max: {df_processed['returns'].max():.4%}")

    # Technical indicator summary
    if include_technical_indicators:
        print(f"\n  Technical Indicator Summary:")
        if 'Golden_Cross' in df_processed.columns:
            print(f"    Golden Crosses: {df_processed['Golden_Cross'].sum()}")
        if 'Death_Cross' in df_processed.columns:
            print(f"    Death Crosses: {df_processed['Death_Cross'].sum()}")
        if 'Is_Dip' in df_processed.columns:
            print(f"    Dips detected: {df_processed['Is_Dip'].sum()}")
        if 'Volume_Spike' in df_processed.columns:
            print(f"    Volume spikes: {df_processed['Volume_Spike'].sum()}")

    return df_processed


def create_feature_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create a feature DataFrame ready for machine learning models.

    Args:
        df: Preprocessed DataFrame with returns

    Returns:
        DataFrame with features (X) and target (y) ready for ML

    Features (Phase 2 - not used in ARIMA baseline):
        - Lagged returns (t-1, t-2, ..., t-5)
        - Rolling statistics (mean, std, min, max over 5, 20 days)
        - Technical indicators (RSI, MACD, Bollinger Bands)

    Note:
        For ARIMA baseline, we only use univariate returns.
        This function is for future XGBoost implementation.
    """
    print("  Creating feature DataFrame (for Phase 2: XGBoost)...")

    feature_df = pd.DataFrame(index=df.index)

    # Lagged returns (past 5 days)
    for lag in range(1, 6):
        feature_df[f'return_lag_{lag}'] = df['returns'].shift(lag)

    # Rolling statistics
    for window in [5, 20]:
        feature_df[f'return_mean_{window}d'] = df['returns'].rolling(window).mean()
        feature_df[f'return_std_{window}d'] = df['returns'].rolling(window).std()
        feature_df[f'return_min_{window}d'] = df['returns'].rolling(window).min()
        feature_df[f'return_max_{window}d'] = df['returns'].rolling(window).max()

    # Volume features
    feature_df['volume_change'] = df['Volume'].pct_change()
    feature_df['volume_ma_20'] = df['Volume'].rolling(20).mean()

    # Target variable
    feature_df['target'] = df['future_return_1d']
    feature_df['target_direction'] = df['future_direction']

    # Drop NaN rows created by lagging and rolling
    feature_df = feature_df.dropna()

    print(f"    [OK] Feature DataFrame created: {feature_df.shape}")
    print(f"      Features: {len(feature_df.columns) - 2} (target columns excluded)")

    return feature_df


# Example usage
if __name__ == "__main__":
    # Test preprocessing with sample data
    print("Testing preprocessing module\n")

    # Create sample price data
    dates = pd.date_range('2020-01-01', periods=100, freq='D')
    prices = 100 * (1 + np.random.randn(100).cumsum() * 0.01)  # Random walk

    sample_df = pd.DataFrame({
        'Open': prices * 0.99,
        'High': prices * 1.01,
        'Low': prices * 0.98,
        'Close': prices,
        'Volume': np.random.randint(1000000, 5000000, 100)
    }, index=dates)

    print("Sample OHLCV data:")
    print(sample_df.head())

    # Run preprocessing
    processed_df = preprocess_stock(sample_df, symbol="TEST")

    print("\n" + "="*60)
    print("Preprocessed data:")
    print(processed_df[['Close', 'returns', 'future_return_1d', 'future_direction']].head(10))
    print("\n[OK] Preprocessing test completed successfully")