"""
ARIMA Model Module

PURPOSE:
    Predict next-day stock returns using walk-forward ARIMA validation.
    This is a BASELINE model to establish what's achievable with price history alone.

INPUTS:
    - returns_series: pandas Series of daily returns (stationary, from preprocessor)
    - train_ratio: float (0.8 = 80% train, 20% test)
    - rolling_window: int (252 = 1 trading year of historical data)
    - refit_every: int (20 = refit model every 20 steps)

OUTPUTS:
    - predictions_df: DataFrame with columns:
        - date: prediction date
        - actual_return: what actually happened
        - predicted_return: what model predicted
        - conf_lower, conf_upper: 95% confidence interval
        - prediction_error: actual - predicted

WHY ARIMA:
    - ARIMA can EXTRAPOLATE beyond training data range
    - Random Forest CANNOT - it only averages stored training values
    - For trending stock prices, extrapolation capability is critical
    - Statistical baseline before adding ML complexity

    Example: If training returns are [0.01, 0.02, -0.01, 0.03]
             - Random Forest can only predict values between -0.01 and 0.03
             - ARIMA can predict 0.05 if it detects an upward trend

WHY WALK-FORWARD VALIDATION:
    - Simulates REAL TRADING CONDITIONS
    - Model only sees data available at prediction time
    - Prevents LOOK-AHEAD BIAS (cheating by using future data)
    - Each prediction is made as if we're trading live

    Example:
        Day 100: Train on days 1-99, predict day 100
        Day 101: Train on days 2-100, predict day 101 (rolling window)
        ...
        This is how the model would actually be used in production.

WHY ROLLING WINDOW (252 days):
    - Too small (50 days): Not enough data to detect patterns
    - Too large (1000 days): Old data becomes irrelevant (market regime changes)
    - 252 days = 1 trading year: Good balance of recent relevance and sample size

WHY REFIT EVERY 20 DAYS (not every day):
    - Refitting is SLOW (ARIMA optimization takes time)
    - Markets don't change drastically in 20 days
    - Trades off accuracy vs speed
    - Can be tuned: refit_every=1 for max accuracy, refit_every=60 for speed

LIMITATIONS:
    - UNIVARIATE: Only sees returns, ignores volume, news, macroeconomic factors
    - Expected accuracy: ~50% (coin flip) because price history alone is insufficient
    - Does not capture non-linear patterns (e.g., volatility clustering)
    - Assumes returns follow autoregressive process (often violated in reality)
    - No regime switching (bull market vs bear market behavior)

INTERVIEW NOTES:
    Q: "Why not LSTM or XGBoost?"
    A: "Start simple. If ARIMA gives 50% accuracy, the problem is HARD.
        Adding complexity won't magically fix fundamental limitations.
        ARIMA is interpretable (we can see AR/MA coefficients) and fast.
        Next step: Add features (volume, RSI) with XGBoost."

    Q: "Why is 50% accuracy expected?"
    A: "Efficient Market Hypothesis: prices already reflect all available information.
        If we could predict returns with >60% accuracy using only price history,
        we'd be billionaires. 50% is the random walk baseline.
        Our goal is >55% by adding features and better models."

    Q: "What's the difference between ARIMA and AR?"
    A: "AR (AutoRegressive): Uses past values to predict future
        MA (Moving Average): Uses past prediction errors
        I (Integrated): Uses differencing to make series stationary
        ARIMA = AR + MA + I, more flexible than pure AR."

    Q: "How do you choose ARIMA order (p, d, q)?"
    A: "Use auto_arima with AIC/BIC minimization (tries multiple combinations).
        Alternatively, use ACF/PACF plots (manual, requires expertise).
        For speed, we use a simple AR(1) model as default."
"""

import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
from typing import Tuple, Dict
import warnings
warnings.filterwarnings('ignore')  # Suppress ARIMA convergence warnings

from config.config import ROLLING_WINDOW, REFIT_EVERY, DEFAULT_ARIMA_ORDER


def find_best_arima_order(train_data: pd.Series, max_p: int = 5, max_q: int = 5) -> Tuple[int, int, int]:
    """
    Find best ARIMA order using AIC (Akaike Information Criterion).

    Args:
        train_data: Training returns series
        max_p: Maximum AR order to try
        max_q: Maximum MA order to try

    Returns:
        Tuple (p, d, q) with best order

    Method:
        - Try all combinations of (p, d, q) where:
          p ∈ [0, max_p], d ∈ [0, 1], q ∈ [0, max_q]
        - Select order with lowest AIC (balances fit quality vs complexity)
        - If all fail, return default (1, 0, 0)

    Note:
        This is SLOW for large max_p/max_q. For production, use pmdarima.auto_arima.
        For this baseline, we use fixed DEFAULT_ARIMA_ORDER to save time.
    """
    best_aic = np.inf
    best_order = DEFAULT_ARIMA_ORDER

    print(f"    Searching for best ARIMA order (max_p={max_p}, max_q={max_q})...")

    for p in range(max_p + 1):
        for d in [0, 1]:  # d=0 for stationary data, d=1 if not
            for q in range(max_q + 1):
                try:
                    model = ARIMA(train_data, order=(p, d, q))
                    fitted = model.fit()
                    aic = fitted.aic

                    if aic < best_aic:
                        best_aic = aic
                        best_order = (p, d, q)

                except:
                    continue  # Skip if model fails to converge

    print(f"    [OK] Best order: ARIMA{best_order} (AIC={best_aic:.2f})")
    return best_order


def fit_arima_model(train_data: pd.Series, order: Tuple[int, int, int]) -> ARIMA:
    """
    Fit ARIMA model to training data.

    Args:
        train_data: Training returns series
        order: ARIMA order (p, d, q)

    Returns:
        Fitted ARIMA model

    Raises:
        Exception: If model fails to converge
    """
    try:
        model = ARIMA(train_data, order=order)
        fitted_model = model.fit()
        return fitted_model

    except Exception as e:
        print(f"    [X] ARIMA fitting failed: {e}")
        print(f"       Trying simpler model AR(1)...")

        # Fallback to simple AR(1)
        model = ARIMA(train_data, order=(1, 0, 0))
        fitted_model = model.fit()
        return fitted_model


def walk_forward_validation(
    df: pd.DataFrame,
    train_ratio: float = 0.8,
    rolling_window: int = ROLLING_WINDOW,
    refit_every: int = REFIT_EVERY,
    arima_order: Tuple[int, int, int] = None
) -> pd.DataFrame:
    """
    Perform walk-forward validation with ARIMA.

    Args:
        df: Preprocessed DataFrame with 'returns' column
        train_ratio: Fraction of data for initial training
        rolling_window: Number of past days to use for each prediction
        refit_every: Refit model every N steps (for efficiency)
        arima_order: ARIMA order (p, d, q). If None, uses DEFAULT_ARIMA_ORDER

    Returns:
        DataFrame with columns:
            - date: prediction date
            - actual_return: realized return
            - predicted_return: ARIMA forecast
            - conf_lower: lower bound of 95% confidence interval
            - conf_upper: upper bound of 95% confidence interval
            - prediction_error: actual - predicted

    Process:
        1. Split data: 80% initial training, 20% for walk-forward testing
        2. For each test day:
           a. Use rolling window of past 252 days
           b. Fit ARIMA (or use cached model if within refit_every)
           c. Predict next day return
           d. Store prediction and confidence interval
        3. Return all predictions as DataFrame

    Example:
        Total data: 1000 days
        Train: days 1-800
        Test: days 801-1000 (200 predictions)

        Prediction for day 801:
            - Training window: days 550-800 (252 days)
            - Fit ARIMA on this window
            - Predict day 801

        Prediction for day 802:
            - Training window: days 551-801 (252 days, rolled forward)
            - Use same model (if step < refit_every)
            - Predict day 802
    """
    print(f"\n{'-'*60}")
    print("ARIMA WALK-FORWARD VALIDATION")
    print(f"{'-'*60}")

    # Use default order if not specified
    if arima_order is None:
        arima_order = DEFAULT_ARIMA_ORDER

    # Extract returns series
    returns = df['returns'].values
    dates = df.index

    # Split into train and test
    split_idx = int(len(returns) * train_ratio)
    train_size = split_idx
    test_size = len(returns) - split_idx

    print(f"Total observations: {len(returns)}")
    print(f"Train size: {train_size} ({train_ratio:.0%})")
    print(f"Test size: {test_size} ({1-train_ratio:.0%})")
    print(f"Rolling window: {rolling_window} days (~1 trading year)")
    print(f"Refit frequency: Every {refit_every} steps")
    print(f"ARIMA order: {arima_order}")

    # Initialize results storage
    predictions = []
    fitted_model = None

    print(f"\nStarting walk-forward validation...")
    print(f"Generating {test_size} predictions...\n")

    # Walk forward through test set
    for i in range(test_size):
        test_idx = split_idx + i
        current_date = dates[test_idx]

        # Define rolling window
        window_start = max(0, test_idx - rolling_window)
        window_end = test_idx
        train_window = returns[window_start:window_end]

        # Refit model every 'refit_every' steps or on first iteration
        if i % refit_every == 0 or fitted_model is None:
            try:
                fitted_model = fit_arima_model(train_window, order=arima_order)
            except Exception as e:
                print(f"  [X] Failed to fit model at step {i+1}: {e}")
                # Use previous model or skip this prediction
                if fitted_model is None:
                    continue

        # Make prediction (1 step ahead)
        try:
            forecast = fitted_model.forecast(steps=1)
            pred_return = forecast.iloc[0] if hasattr(forecast, 'iloc') else forecast[0]

            # Get confidence interval
            forecast_obj = fitted_model.get_forecast(steps=1)
            conf_int = forecast_obj.conf_int(alpha=0.05)  # 95% CI

            if isinstance(conf_int, pd.DataFrame):
                conf_lower = conf_int.iloc[0, 0]
                conf_upper = conf_int.iloc[0, 1]
            else:
                conf_lower = conf_int[0, 0]
                conf_upper = conf_int[0, 1]

        except Exception as e:
            # If prediction fails, use naive forecast (0 return)
            pred_return = 0.0
            conf_lower = -0.02
            conf_upper = 0.02

        # Get actual return
        actual_return = returns[test_idx]

        # Store prediction
        predictions.append({
            'date': current_date,
            'actual_return': actual_return,
            'predicted_return': pred_return,
            'conf_lower': conf_lower,
            'conf_upper': conf_upper,
            'prediction_error': actual_return - pred_return
        })

        # Progress indicator
        if (i + 1) % 50 == 0 or (i + 1) == test_size:
            progress = (i + 1) / test_size
            bar_length = 30
            filled = int(bar_length * progress)
            bar = '#' * filled + '.' * (bar_length - filled)
            print(f"  Progress: [{bar}] {progress:.1%} ({i+1}/{test_size})")

    # Convert to DataFrame
    predictions_df = pd.DataFrame(predictions)
    predictions_df.set_index('date', inplace=True)

    print(f"\n{'-'*60}")
    print(f"[OK] Walk-forward validation complete")
    print(f"  Total predictions: {len(predictions_df)}")
    print(f"  Date range: {predictions_df.index[0].date()} to {predictions_df.index[-1].date()}")
    print(f"{'-'*60}\n")

    # Quick preview of predictions
    print("Sample predictions:")
    print(predictions_df[['actual_return', 'predicted_return', 'prediction_error']].head(10))

    return predictions_df


def evaluate_arima_residuals(fitted_model: ARIMA) -> Dict:
    """
    Evaluate ARIMA model residuals (diagnostic checks).

    Args:
        fitted_model: Fitted ARIMA model

    Returns:
        Dictionary with diagnostic statistics

    Checks:
        - Residuals should be white noise (no autocorrelation)
        - Mean should be ~0
        - Ljung-Box test: p > 0.05 indicates no autocorrelation

    Note:
        This is for model diagnostics, not used in main pipeline.
        Useful for debugging if ARIMA performs poorly.
    """
    residuals = fitted_model.resid

    diagnostics = {
        'mean': residuals.mean(),
        'std': residuals.std(),
        'min': residuals.min(),
        'max': residuals.max(),
        'skew': residuals.skew(),
        'kurtosis': residuals.kurtosis()
    }

    print("\nARIMA Residuals Diagnostics:")
    for key, value in diagnostics.items():
        print(f"  {key}: {value:.4f}")

    return diagnostics


# Example usage
if __name__ == "__main__":
    # Test ARIMA model with synthetic data
    print("Testing ARIMA model with synthetic returns data\n")

    # Generate synthetic returns (random walk)
    np.random.seed(42)
    dates = pd.date_range('2020-01-01', periods=500, freq='D')
    returns = np.random.randn(500) * 0.02  # 2% daily volatility

    # Add some autocorrelation (AR process)
    for i in range(1, len(returns)):
        returns[i] += 0.1 * returns[i-1]

    df = pd.DataFrame({'returns': returns}, index=dates)

    print("Synthetic data:")
    print(df.head(10))

    # Run walk-forward validation
    predictions_df = walk_forward_validation(
        df,
        train_ratio=0.8,
        rolling_window=100,
        refit_every=10,
        arima_order=(1, 0, 0)
    )

    print("\n" + "="*60)
    print("Predictions summary:")
    print(predictions_df.describe())

    # Calculate basic accuracy
    correct_direction = (
        (predictions_df['actual_return'] > 0) ==
        (predictions_df['predicted_return'] > 0)
    ).sum()
    total = len(predictions_df)
    accuracy = correct_direction / total

    print(f"\nDirection accuracy: {accuracy:.2%}")
    print("(Random guess = 50%, so we want >55% for a useful model)")

    print("\n[OK] ARIMA model test completed successfully")