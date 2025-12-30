"""
Decision Box Module (Signal Generation)

PURPOSE:
    Convert ARIMA return predictions into actionable trading signals (BUY/SELL/HOLD)
    with confidence scores based on prediction uncertainty.

INPUTS:
    - predictions_df: DataFrame with columns:
        - predicted_return: ARIMA forecast
        - conf_lower, conf_upper: 95% confidence interval

OUTPUTS:
    - signals_df: Same DataFrame with added columns:
        - signal: 'BUY', 'SELL', or 'HOLD'
        - confidence: float [0, 1] based on CI width

WHY SIGNAL CONVERSION:
    - Predictions are continuous (e.g., +0.7% return)
    - Trading requires discrete actions (buy, sell, hold)
    - Thresholds convert predictions to decisions

    Example:
        predicted_return = +0.5%  BUY (expecting price increase)
        predicted_return = -0.3%  SELL (expecting price decrease)
        predicted_return = +0.05% with wide CI  HOLD (uncertain)

WHY CONFIDENCE SCORES:
    - Not all predictions are equally reliable
    - Wide confidence interval  high uncertainty  lower confidence
    - Narrow CI  model is sure  higher confidence
    - Can be used to filter trades: only take high-confidence signals

    Formula:
        confidence = 1 - (CI_width / CI_width_max)
        Narrower interval  confidence closer to 1
        Wider interval  confidence closer to 0

WHY THRESHOLDS (BUY_THRESHOLD, SELL_THRESHOLD):
    - Threshold = 0.0: Any positive prediction  BUY, any negative  SELL
       High signal frequency, but noisy (many false signals)

    - Threshold = 0.005: Only buy if predicted return > 0.5%
       Lower signal frequency, but higher quality (fewer false signals)

    Trade-off:
        - Low threshold: More trades, more noise
        - High threshold: Fewer trades, higher conviction

LIMITATIONS:
    - Thresholds are ARBITRARY (requires backtesting to optimize)
    - Does not account for transaction costs (0.1-0.3% per trade)
    - Does not account for position sizing (always all-in or all-out)
    - Binary signals (no partial positions like "BUY 50%")

INTERVIEW NOTES:
    Q: "How do you choose thresholds?"
    A: "Start with 0.0 (directional prediction). Then backtest with different
        thresholds (0.001, 0.003, 0.005) and choose based on:
        - Sharpe ratio (risk-adjusted return)
        - Win rate (% profitable trades)
        - Max drawdown (worst peak-to-trough loss)
        Trade-off: higher threshold  fewer but better signals."

    Q: "Why not use confidence to vary position size?"
    A: "Good idea for Phase 2. Could implement:
        - High confidence (>0.8)  Full position (100% capital)
        - Medium confidence (0.5-0.8)  Half position (50% capital)
        - Low confidence (<0.5)  No trade (HOLD)
        This is more realistic than all-in/all-out."

    Q: "What if predicted return is +0.4% but CI includes negative values?"
    A: "Current logic: BUY (only looks at point estimate).
        Better logic: Check if CI lower bound > 0 for BUY signal.
        This requires model to be CONFIDENT, not just directionally positive."
"""

import pandas as pd
import numpy as np
from typing import Tuple
from config.config import BUY_THRESHOLD, SELL_THRESHOLD


def generate_signal(
    predicted_return: float,
    buy_threshold: float = BUY_THRESHOLD,
    sell_threshold: float = SELL_THRESHOLD
) -> str:
    """
    Convert predicted return to trading signal.

    Args:
        predicted_return: ARIMA forecast (e.g., 0.005 = 0.5% expected return)
        buy_threshold: Minimum predicted return to trigger BUY
        sell_threshold: Maximum predicted return to trigger SELL (negative)

    Returns:
        Signal: 'BUY', 'SELL', or 'HOLD'

    Logic:
        if predicted_return > buy_threshold: BUY
        elif predicted_return < sell_threshold: SELL
        else: HOLD

    Example:
        >>> generate_signal(0.01, buy_threshold=0.005)
        'BUY'  # Predicted +1% return, above +0.5% threshold

        >>> generate_signal(-0.002, sell_threshold=-0.001)
        'SELL'  # Predicted -0.2% return, below -0.1% threshold

        >>> generate_signal(0.0001, buy_threshold=0.005)
        'HOLD'  # Predicted +0.01% return, too small to act on
    """
    if predicted_return > buy_threshold:
        return 'BUY'
    elif predicted_return < sell_threshold:
        return 'SELL'
    else:
        return 'HOLD'


def calculate_confidence(conf_lower: float, conf_upper: float, max_width: float = 0.1) -> float:
    """
    Calculate prediction confidence based on CI width.

    Args:
        conf_lower: Lower bound of 95% confidence interval
        conf_upper: Upper bound of 95% confidence interval
        max_width: Maximum expected CI width (for normalization)

    Returns:
        Confidence score [0, 1]
            1.0 = very confident (narrow CI)
            0.0 = not confident (wide CI)

    Formula:
        CI_width = conf_upper - conf_lower
        confidence = 1 - min(CI_width / max_width, 1.0)

    Example:
        >>> calculate_confidence(-0.005, 0.015, max_width=0.1)
        0.8  # CI width = 0.02, relatively narrow

        >>> calculate_confidence(-0.05, 0.07, max_width=0.1)
        0.0  # CI width = 0.12 > max_width, very wide
    """
    ci_width = abs(conf_upper - conf_lower)

    # Normalize by max_width and invert (narrower = higher confidence)
    confidence = 1.0 - min(ci_width / max_width, 1.0)

    # Ensure in [0, 1] range
    confidence = max(0.0, min(1.0, confidence))

    return confidence


def generate_all_signals(
    predictions_df: pd.DataFrame,
    buy_threshold: float = BUY_THRESHOLD,
    sell_threshold: float = SELL_THRESHOLD
) -> pd.DataFrame:
    """
    Generate trading signals for all predictions.

    Args:
        predictions_df: DataFrame from ARIMA model with columns:
            - predicted_return
            - conf_lower, conf_upper
        buy_threshold: Minimum predicted return for BUY signal
        sell_threshold: Maximum predicted return for SELL signal

    Returns:
        DataFrame with added columns:
            - signal: 'BUY', 'SELL', or 'HOLD'
            - confidence: float [0, 1]

    Example:
        >>> signals_df = generate_all_signals(predictions_df)
        >>> print(signals_df[['predicted_return', 'signal', 'confidence']].head())
    """
    print(f"\n{'-'*60}")
    print("SIGNAL GENERATION")
    print(f"{'-'*60}")
    print(f"Buy threshold: {buy_threshold:+.4f} ({buy_threshold*100:+.2f}%)")
    print(f"Sell threshold: {sell_threshold:+.4f} ({sell_threshold*100:+.2f}%)")
    print(f"{'-'*60}\n")

    # Make a copy to avoid modifying original
    signals_df = predictions_df.copy()

    # Generate signals
    signals_df['signal'] = signals_df['predicted_return'].apply(
        lambda x: generate_signal(x, buy_threshold, sell_threshold)
    )

    # Calculate confidence scores
    signals_df['confidence'] = signals_df.apply(
        lambda row: calculate_confidence(row['conf_lower'], row['conf_upper']),
        axis=1
    )

    # Print signal distribution
    print("Signal Distribution:")
    signal_counts = signals_df['signal'].value_counts()
    total_signals = len(signals_df)

    for signal in ['BUY', 'SELL', 'HOLD']:
        count = signal_counts.get(signal, 0)
        percentage = count / total_signals * 100
        print(f"  {signal:5s}: {count:4d} ({percentage:5.1f}%)")

    # Print confidence statistics
    print(f"\nConfidence Statistics:")
    print(f"  Mean: {signals_df['confidence'].mean():.3f}")
    print(f"  Std:  {signals_df['confidence'].std():.3f}")
    print(f"  Min:  {signals_df['confidence'].min():.3f}")
    print(f"  Max:  {signals_df['confidence'].max():.3f}")

    # High-confidence signals (confidence > 0.7)
    high_conf = (signals_df['confidence'] > 0.7).sum()
    print(f"\nHigh-confidence signals (>0.7): {high_conf} ({high_conf/total_signals*100:.1f}%)")

    print(f"\n{'-'*60}")
    print(f"[OK] Signal generation complete")
    print(f"  Total signals: {len(signals_df)}")
    print(f"{'-'*60}\n")

    return signals_df


def filter_signals_by_confidence(
    signals_df: pd.DataFrame,
    min_confidence: float = 0.5
) -> pd.DataFrame:
    """
    Filter signals to keep only high-confidence predictions.

    Args:
        signals_df: DataFrame with 'signal' and 'confidence' columns
        min_confidence: Minimum confidence to keep signal (else convert to HOLD)

    Returns:
        DataFrame with low-confidence signals converted to HOLD

    Use case:
        Reduce false signals by only trading when model is confident.

    Example:
        >>> filtered = filter_signals_by_confidence(signals_df, min_confidence=0.7)
        >>> # Only keeps BUY/SELL signals with confidence > 0.7
    """
    print(f"\nFiltering signals by confidence (min = {min_confidence:.2f})...")

    original_signals = signals_df.copy()
    filtered_signals = signals_df.copy()

    # Convert low-confidence signals to HOLD
    low_conf_mask = filtered_signals['confidence'] < min_confidence
    filtered_signals.loc[low_conf_mask, 'signal'] = 'HOLD'

    # Report filtering results
    original_trades = ((original_signals['signal'] == 'BUY') | (original_signals['signal'] == 'SELL')).sum()
    filtered_trades = ((filtered_signals['signal'] == 'BUY') | (filtered_signals['signal'] == 'SELL')).sum()
    removed = original_trades - filtered_trades

    print(f"  Original trade signals: {original_trades}")
    print(f"  After filtering: {filtered_trades}")
    print(f"  Removed (low confidence): {removed} ({removed/original_trades*100:.1f}%)")

    return filtered_signals


def simulate_trading_positions(signals_df: pd.DataFrame) -> pd.DataFrame:
    """
    Simulate trading positions based on signals.

    Args:
        signals_df: DataFrame with 'signal' column

    Returns:
        DataFrame with added 'position' column:
            - 1: Long (holding stock)
            - 0: Flat (cash)
            - -1: Short (betting on decline, not implemented for simplicity)

    Logic:
        - BUY signal  Enter long position (position = 1)
        - SELL signal  Exit position (position = 0)
        - HOLD signal  Maintain current position

    Example:
        Day 1: BUY  position = 1 (buy stock)
        Day 2: HOLD  position = 1 (still holding)
        Day 3: SELL  position = 0 (sell, go to cash)
        Day 4: HOLD  position = 0 (still in cash)
        Day 5: BUY  position = 1 (buy again)

    Note:
        This is simplified (no shorting, always full position or no position).
        Real trading would have partial positions and risk management.
    """
    print("\nSimulating trading positions...")

    positions = []
    current_position = 0  # Start in cash

    for signal in signals_df['signal']:
        if signal == 'BUY':
            current_position = 1  # Enter long
        elif signal == 'SELL':
            current_position = 0  # Exit to cash
        # HOLD: maintain current position

        positions.append(current_position)

    signals_df['position'] = positions

    # Count position changes (trades)
    position_changes = (signals_df['position'] != signals_df['position'].shift(1)).sum()
    trades = position_changes - 1  # Subtract initial position

    print(f"  Total trades (position changes): {trades}")
    print(f"  Average holding period: {len(signals_df) / max(trades, 1):.1f} days")

    return signals_df


# Example usage
if __name__ == "__main__":
    # Test signal generation with sample predictions
    print("Testing signal generation module\n")

    # Create sample predictions
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100, freq='D')

    sample_predictions = pd.DataFrame({
        'predicted_return': np.random.randn(100) * 0.01,  # Mean 0, std 1%
        'conf_lower': np.random.randn(100) * 0.01 - 0.02,
        'conf_upper': np.random.randn(100) * 0.01 + 0.02
    }, index=dates)

    print("Sample predictions:")
    print(sample_predictions.head(10))

    # Generate signals
    signals_df = generate_all_signals(sample_predictions, buy_threshold=0.0, sell_threshold=0.0)

    print("\nGenerated signals:")
    print(signals_df[['predicted_return', 'signal', 'confidence']].head(10))

    # Filter by confidence
    filtered_df = filter_signals_by_confidence(signals_df, min_confidence=0.6)

    # Simulate positions
    position_df = simulate_trading_positions(filtered_df)

    print("\n" + "="*60)
    print("Position simulation:")
    print(position_df[['signal', 'confidence', 'position']].head(20))

    print("\n[OK] Signal generation test completed successfully")