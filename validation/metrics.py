"""
Validation Metrics Module

PURPOSE:
    Calculate technical and business metrics to evaluate model performance.
    Answers: "Is the model accurate?" and "Would this make money?"

INPUTS:
    - predictions_df: DataFrame with actual_return, predicted_return, prediction_error
    - signals_df: DataFrame with signal, position columns
    - prices: Series of stock prices (for buy-and-hold benchmark)

OUTPUTS:
    - metrics_dict: Dictionary with all performance metrics
    - Formatted table display of results vs success criteria

WHY TWO METRIC CATEGORIES:
    1. TECHNICAL METRICS (Model Quality):
       - Direction Accuracy: % of correct UP/DOWN predictions
       - MAE: Mean Absolute Error (average prediction error)
       - MSE: Mean Squared Error (penalizes large errors more)
        Answers: "Is the model learning patterns?"

    2. BUSINESS METRICS (Profitability):
       - Total Return: Cumulative % gain/loss from strategy
       - Win Rate: % of profitable trades
       - Max Drawdown: Worst peak-to-trough loss
       - Sharpe Ratio: Risk-adjusted return
        Answers: "Would this make money in real trading?"

WHY BOTH MATTER:
    - High accuracy (60%) but low return  Model is correct but signals are not actionable
    - Low accuracy (48%) but high return  Model is lucky (will regress to mean)
    - We want BOTH high accuracy AND positive returns

WHY COMPARE TO BUY-AND-HOLD:
    - Buy-and-Hold: Simplest strategy (buy on day 1, hold until end)
    - If our complex model can't beat "do nothing", it's useless
    - Benchmark: Any active strategy must beat buy-and-hold to justify complexity

LIMITATIONS:
    - Assumes frictionless trading (no transaction costs, slippage)
    - Assumes full liquidity (can always buy/sell at closing price)
    - Assumes no market impact (our trades don't move prices)
    - Backtesting bias: Past performance ≠ future results
    - No out-of-sample testing (test data is still "in-sample" vs future real trading)

INTERVIEW NOTES:
    Q: "Your model has 52% direction accuracy. Is that good?"
    A: "Slightly better than random (50%), but not great. For profitability,
        we need >55% with good risk management. The key is:
        - Winning trades are bigger than losing trades (asymmetric payoff)
        - Low max drawdown (don't blow up account)
        52% accuracy CAN be profitable if win size > loss size."

    Q: "What's a good Sharpe ratio?"
    A: "Sharpe = (Return - Risk-Free Rate) / Volatility
        < 0: Losing money
        0-1: Not great (high risk for the return)
        1-2: Good (institutional quality)
        > 2: Excellent (rare, might be overfitting)
        For daily trading, Sharpe > 1.0 is solid."

    Q: "Why is max drawdown important?"
    A: "Psychologically, most traders quit after 20-30% loss.
        Drawdown = 50% means you need +100% return to recover.
        Target: <25% max drawdown for sustainable trading.
        Example: If you have $100k and hit 40% drawdown ($60k),
                 you need +67% return just to break even."

    Q: "What if accuracy is 55% but total return is negative?"
    A: "Possible if:
        - Losses are bigger than wins (win $1, lose $2 pattern)
        - Transaction costs eat into profits
        - Drawdown never recovers
        This means the model is directionally right but
        timing/magnitude is wrong. Need better signal thresholds."
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
from config.config import (
    MIN_DIRECTION_ACCURACY,
    MAX_MAE,
    MIN_WIN_RATE,
    MAX_DRAWDOWN,
    MIN_SHARPE
)


# ==============================================================================
# TECHNICAL METRICS (Model Quality)
# ==============================================================================

def direction_accuracy(predictions_df: pd.DataFrame) -> float:
    """
    Calculate directional prediction accuracy (% correct UP/DOWN calls).

    Args:
        predictions_df: DataFrame with 'actual_return' and 'predicted_return'

    Returns:
        Accuracy as float [0, 1]

    Logic:
        Correct if sign(actual) == sign(predicted)
        - Both positive: Correctly predicted UP
        - Both negative: Correctly predicted DOWN
        - Opposite signs: Wrong direction

    Example:
        Actual: +2%, Predicted: +0.5%  Correct (both positive)
        Actual: -1%, Predicted: +0.3%  Wrong (opposite signs)
    """
    actual_direction = predictions_df['actual_return'] > 0
    predicted_direction = predictions_df['predicted_return'] > 0

    correct = (actual_direction == predicted_direction).sum()
    total = len(predictions_df)

    accuracy = correct / total
    return accuracy


def up_day_accuracy(predictions_df: pd.DataFrame) -> float:
    """
    Accuracy specifically for days when market went UP.

    Measures: "When stock actually goes up, how often do we predict UP?"

    This reveals if model has a bias (e.g., always predicts down).
    """
    up_days = predictions_df[predictions_df['actual_return'] > 0]

    if len(up_days) == 0:
        return 0.0

    predicted_up = (up_days['predicted_return'] > 0).sum()
    accuracy = predicted_up / len(up_days)

    return accuracy


def down_day_accuracy(predictions_df: pd.DataFrame) -> float:
    """
    Accuracy specifically for days when market went DOWN.

    Measures: "When stock actually goes down, how often do we predict DOWN?"
    """
    down_days = predictions_df[predictions_df['actual_return'] < 0]

    if len(down_days) == 0:
        return 0.0

    predicted_down = (down_days['predicted_return'] < 0).sum()
    accuracy = predicted_down / len(down_days)

    return accuracy


def mean_absolute_error(predictions_df: pd.DataFrame) -> float:
    """
    Calculate MAE: average absolute difference between predicted and actual.

    Formula:
        MAE = mean(|actual - predicted|)

    Interpretation:
        MAE = 0.01 means predictions are off by 1% on average
        MAE = 0.03 means predictions are off by 3% on average

    Target: MAE < 3% (from success criteria)
    """
    mae = predictions_df['prediction_error'].abs().mean()
    return mae


def mean_squared_error(predictions_df: pd.DataFrame) -> float:
    """
    Calculate MSE: average squared difference (penalizes large errors).

    Formula:
        MSE = mean((actual - predicted)^2)

    Why squared:
        - Penalizes large errors more than small errors
        - Error of 10% is worse than two errors of 5%
        - MSE = 0.01^2 = 0.0001, MSE = 0.05^2 = 0.0025 (25x worse)
    """
    mse = (predictions_df['prediction_error'] ** 2).mean()
    return mse


def root_mean_squared_error(predictions_df: pd.DataFrame) -> float:
    """
    Calculate RMSE: square root of MSE (same units as returns).

    RMSE is easier to interpret than MSE (in percentage terms).
    """
    mse = mean_squared_error(predictions_df)
    rmse = np.sqrt(mse)
    return rmse


# ==============================================================================
# BUSINESS METRICS (Trading Performance)
# ==============================================================================

def calculate_strategy_returns(signals_df: pd.DataFrame) -> pd.Series:
    """
    Calculate returns from trading strategy based on positions.

    Args:
        signals_df: DataFrame with 'position' and 'actual_return' columns

    Returns:
        Series of strategy returns

    Logic:
        - If position = 1 (holding stock): return = actual_return
        - If position = 0 (in cash): return = 0
        - If position = -1 (short, not implemented): return = -actual_return

    Example:
        Day 1: position=1, actual_return=+2%  strategy_return = +2%
        Day 2: position=0, actual_return=-1%  strategy_return = 0% (avoided loss!)
        Day 3: position=1, actual_return=-0.5%  strategy_return = -0.5% (took loss)
    """
    strategy_returns = signals_df['position'] * signals_df['actual_return']
    return strategy_returns


def total_return(returns_series: pd.Series) -> float:
    """
    Calculate cumulative return over entire period.

    Formula:
        Total Return = (1 + r1) * (1 + r2) * ... * (1 + rn) - 1

    Example:
        Day 1: +2%  1.02
        Day 2: +1%  1.02 * 1.01 = 1.0302
        Day 3: -1%  1.0302 * 0.99 = 1.0199
        Total Return = 1.0199 - 1 = 1.99%
    """
    cumulative = (1 + returns_series).prod() - 1
    return cumulative


def win_rate(signals_df: pd.DataFrame) -> Tuple[float, int, int]:
    """
    Calculate percentage of profitable trades.

    Returns:
        Tuple: (win_rate, num_wins, num_losses)

    Logic:
        - Find all days where position changed (trade occurred)
        - For each trade, check if it was profitable
        - win_rate = num_wins / total_trades

    Example:
        10 trades: 6 winners, 4 losers  win_rate = 0.6 (60%)
    """
    # Calculate returns for each position
    strategy_returns = calculate_strategy_returns(signals_df)

    # Find trades (position changes)
    position_changes = signals_df['position'] != signals_df['position'].shift(1)

    # Get returns for days when we were in a position
    active_returns = strategy_returns[signals_df['position'] != 0]

    if len(active_returns) == 0:
        return 0.0, 0, 0

    # Count wins and losses
    wins = (active_returns > 0).sum()
    losses = (active_returns < 0).sum()
    total_trades = wins + losses

    if total_trades == 0:
        return 0.0, 0, 0

    win_rate_pct = wins / total_trades
    return win_rate_pct, wins, losses


def max_drawdown(returns_series: pd.Series) -> Tuple[float, pd.Timestamp, pd.Timestamp]:
    """
    Calculate maximum drawdown (worst peak-to-trough decline).

    Returns:
        Tuple: (max_drawdown, peak_date, trough_date)

    Formula:
        Drawdown[t] = (Price[t] - Peak_Price) / Peak_Price
        Max Drawdown = min(Drawdown)

    Example:
        Portfolio value: 100  120 (peak)  90 (trough)  110
        Drawdown = (90 - 120) / 120 = -25%

    Interpretation:
        Max DD = 15% means worst loss from any peak was 15%
        Target: <25% (from success criteria)
    """
    # Calculate cumulative returns (portfolio value over time)
    cumulative = (1 + returns_series).cumprod()

    # Calculate running maximum (peak)
    running_max = cumulative.cummax()

    # Calculate drawdown at each point
    drawdown = (cumulative - running_max) / running_max

    # Find maximum drawdown
    max_dd = drawdown.min()

    # Find peak and trough dates
    max_dd_idx = drawdown.idxmin()
    peak_idx = cumulative[:max_dd_idx].idxmax()

    return abs(max_dd), peak_idx, max_dd_idx


def sharpe_ratio(returns_series: pd.Series, risk_free_rate: float = 0.0) -> float:
    """
    Calculate Sharpe ratio (risk-adjusted return).

    Formula:
        Sharpe = (Mean Return - Risk-Free Rate) / Std Dev of Returns

    Args:
        returns_series: Daily returns
        risk_free_rate: Daily risk-free rate (default 0.0)

    Returns:
        Sharpe ratio (annualized)

    Interpretation:
        Sharpe = 1.5 means we earn 1.5 units of return per unit of risk
        Higher is better (more return for same risk)

    Annualization:
        Daily Sharpe * sqrt(252) = Annual Sharpe
        (252 = trading days per year)
    """
    excess_returns = returns_series - risk_free_rate
    mean_excess = excess_returns.mean()
    std_excess = excess_returns.std()

    if std_excess == 0:
        return 0.0

    # Daily Sharpe ratio
    sharpe = mean_excess / std_excess

    # Annualize (sqrt(252) for daily data)
    sharpe_annual = sharpe * np.sqrt(252)

    return sharpe_annual


def buy_and_hold_return(prices: pd.Series) -> float:
    """
    Calculate buy-and-hold benchmark return.

    Formula:
        Return = (Final Price - Initial Price) / Initial Price

    Example:
        Buy at 100, sell at 150  Return = 50%
    """
    if len(prices) < 2:
        return 0.0

    initial_price = prices.iloc[0]
    final_price = prices.iloc[-1]

    bh_return = (final_price - initial_price) / initial_price
    return bh_return


# ==============================================================================
# COMPREHENSIVE METRICS CALCULATION
# ==============================================================================

def calculate_all_metrics(
    predictions_df: pd.DataFrame,
    signals_df: pd.DataFrame
) -> Dict:
    """
    Calculate all technical and business metrics.

    Args:
        predictions_df: DataFrame with actual_return, predicted_return
        signals_df: DataFrame with signal, position, actual_return

    Returns:
        Dictionary with all metrics

    Example:
        >>> metrics = calculate_all_metrics(predictions_df, signals_df)
        >>> print(f"Direction Accuracy: {metrics['direction_accuracy']:.1%}")
        >>> print(f"Total Return: {metrics['total_return']:.1%}")
    """
    print(f"\n{'='*60}")
    print("CALCULATING PERFORMANCE METRICS")
    print(f"{'='*60}\n")

    metrics = {}

    # Technical Metrics
    print("Technical Metrics (Model Quality):")

    metrics['direction_accuracy'] = direction_accuracy(predictions_df)
    print(f"  Direction Accuracy: {metrics['direction_accuracy']:.1%}")

    metrics['up_day_accuracy'] = up_day_accuracy(predictions_df)
    print(f"  UP Day Accuracy: {metrics['up_day_accuracy']:.1%}")

    metrics['down_day_accuracy'] = down_day_accuracy(predictions_df)
    print(f"  DOWN Day Accuracy: {metrics['down_day_accuracy']:.1%}")

    metrics['mae'] = mean_absolute_error(predictions_df)
    print(f"  MAE (Mean Absolute Error): {metrics['mae']:.2%}")

    metrics['mse'] = mean_squared_error(predictions_df)
    metrics['rmse'] = root_mean_squared_error(predictions_df)
    print(f"  RMSE (Root Mean Squared Error): {metrics['rmse']:.2%}")

    # Business Metrics
    print(f"\nBusiness Metrics (Trading Performance):")

    strategy_returns = calculate_strategy_returns(signals_df)
    metrics['strategy_returns'] = strategy_returns

    metrics['total_return'] = total_return(strategy_returns)
    print(f"  Total Return: {metrics['total_return']:.1%}")

    metrics['win_rate'], metrics['num_wins'], metrics['num_losses'] = win_rate(signals_df)
    print(f"  Win Rate: {metrics['win_rate']:.1%} ({metrics['num_wins']} wins, {metrics['num_losses']} losses)")

    metrics['max_drawdown'], metrics['dd_peak'], metrics['dd_trough'] = max_drawdown(strategy_returns)
    print(f"  Max Drawdown: {metrics['max_drawdown']:.1%}")
    print(f"    Peak: {metrics['dd_peak'].date()}, Trough: {metrics['dd_trough'].date()}")

    metrics['sharpe_ratio'] = sharpe_ratio(strategy_returns)
    print(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.2f} (annualized)")

    # Benchmark
    print(f"\nBenchmark:")
    # Note: buy_and_hold requires access to original prices
    # Will be calculated in main.py where prices are available

    print(f"\n{'='*60}\n")

    return metrics


def print_results_table(metrics: Dict, benchmark_return: float = None) -> None:
    """
    Print formatted table comparing results to success criteria.

    Args:
        metrics: Dictionary from calculate_all_metrics()
        benchmark_return: Buy-and-hold return (optional)

    Displays:
        - Metric name
        - Actual value
        - Target value
        - Pass/Fail status
    """
    print(f"\n{'+'+'='*58+'+'}")
    print(f"{'|':^1}{'VALIDATION RESULTS':^58}{'|':^1}")
    print(f"{'+'+'='*58+'+'}")

    # Helper function to format row
    def print_row(metric_name, value, target, comparator='>', is_percentage=True):
        if is_percentage:
            value_str = f"{value:.1%}"
            target_str = f"{comparator}{target:.1%}"
        else:
            value_str = f"{value:.2f}"
            target_str = f"{comparator}{target:.2f}"

        # Determine pass/fail
        if comparator == '>':
            passed = value > target
        elif comparator == '<':
            passed = value < target
        else:
            passed = True

        status = "[OK]" if passed else "[X]"

        print(f"| {metric_name:<30} {value_str:>10}  ({status} {target_str:>7}) |")

    # Technical Metrics
    print_row("Direction Accuracy", metrics['direction_accuracy'], MIN_DIRECTION_ACCURACY, '>')
    print_row("MAE (Mean Abs Error)", metrics['mae'], MAX_MAE, '<')
    print_row("UP Day Accuracy", metrics['up_day_accuracy'], 0.50, '>')
    print_row("DOWN Day Accuracy", metrics['down_day_accuracy'], 0.50, '>')

    print(f"{'+'+'-'*58+'+'}")

    # Business Metrics
    print_row("Win Rate", metrics['win_rate'], MIN_WIN_RATE, '>')
    print_row("Total Return", metrics['total_return'], 0.0, '>')
    print_row("Max Drawdown", metrics['max_drawdown'], MAX_DRAWDOWN, '<')
    print_row("Sharpe Ratio", metrics['sharpe_ratio'], MIN_SHARPE, '>', is_percentage=False)

    print(f"{'+'+'-'*58+'+'}")

    # Benchmark Comparison
    if benchmark_return is not None:
        print(f"| {'Buy-and-Hold Return':<30} {benchmark_return:>10.1%}  {'(benchmark)':>11} |")
        beat_benchmark = metrics['total_return'] > benchmark_return
        status = "[OK]" if beat_benchmark else "[X]"
        advantage = (metrics['total_return'] - benchmark_return)
        print(f"| {'Strategy vs Benchmark':<30} {advantage:>+10.1%}  ({status:>1} {'beat' if beat_benchmark else 'lost':>7}) |")

    print(f"{'+'+'='*58+'+'}\n")


# Example usage
if __name__ == "__main__":
    # Test metrics with synthetic data
    print("Testing metrics module with synthetic data\n")

    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100, freq='D')

    # Create sample predictions
    actual_returns = np.random.randn(100) * 0.02
    predicted_returns = actual_returns + np.random.randn(100) * 0.01  # Add noise

    predictions_df = pd.DataFrame({
        'actual_return': actual_returns,
        'predicted_return': predicted_returns,
        'prediction_error': actual_returns - predicted_returns
    }, index=dates)

    # Create sample signals
    signals = ['BUY' if p > 0 else 'SELL' for p in predicted_returns]
    positions = [1 if s == 'BUY' else 0 for s in signals]

    signals_df = pd.DataFrame({
        'signal': signals,
        'position': positions,
        'actual_return': actual_returns
    }, index=dates)

    # Calculate metrics
    metrics = calculate_all_metrics(predictions_df, signals_df)

    # Print formatted table
    print_results_table(metrics, benchmark_return=0.05)

    print("[OK] Metrics module test completed successfully")