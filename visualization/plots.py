"""
Visualization Module

PURPOSE:
    Generate comprehensive visualizations for model evaluation and signal analysis.
    Provides 6 plot types to understand model behavior, errors, and trading performance.

INPUTS:
    - prices_df: DataFrame with Close prices
    - predictions_df: DataFrame with actual_return, predicted_return, prediction_error
    - signals_df: DataFrame with signal, confidence, position
    - metrics_dict: Dictionary with performance metrics

OUTPUTS:
    - PNG files saved to outputs/ directory:
        1. {symbol}_signals.png - Trading signals overlaid on price chart
        2. {symbol}_cumulative_returns.png - Strategy vs Buy-and-Hold comparison
        3. {symbol}_scatter.png - Actual vs Predicted returns scatter
        4. {symbol}_error_dist.png - Prediction error distribution histogram
        5. {symbol}_signal_dist.png - Signal distribution bar chart
        6. {symbol}_direction_breakdown.png - Accuracy breakdown by direction

WHY VISUALIZATIONS MATTER:
    - Numbers don't tell the full story
    - Visualizations reveal patterns, biases, and failure modes
    - Essential for debugging and explaining model behavior

    Example: Accuracy = 55% sounds good, but visualization shows:
             - Model always predicts UP (never catches DOWN days)
             - Wins are small (+0.5%), losses are large (-3%)
              Numbers miss critical issues that plots expose

WHY THESE SPECIFIC PLOTS:
    1. Signals on Price: See timing of trades in market context
        Are we buying at peaks or valleys?

    2. Cumulative Returns: Directly compare to benchmark
        Is our complexity worth it vs buy-and-hold?

    3. Scatter Plot: Visualize prediction quality
        Tight cluster around 45° line = good predictions
        Scattered cloud = poor predictions

    4. Error Distribution: Understand prediction errors
        Centered at 0 = unbiased
        Skewed left/right = systematic bias

    5. Signal Distribution: Check signal balance
        90% BUY, 10% SELL = biased model
        33% each = balanced model

    6. Direction Breakdown: Expose asymmetric performance
        70% accuracy on UP days, 30% on DOWN days = bull market bias
        Model works in one regime but not the other

LIMITATIONS:
    - Static plots (not interactive)
    - Requires matplotlib (large dependency)
    - PNG files can be large for high DPI
    - No web dashboard (for production, use Plotly + Dash)

INTERVIEW NOTES:
    Q: "How do you know if your model is good?"
    A: "I use both quantitative metrics (accuracy, Sharpe) AND visualizations.
        Key plots:
        - Scatter: Check if predictions correlate with actuals
        - Error distribution: Check for bias (should be centered at 0)
        - Cumulative returns: Check if we beat buy-and-hold
        A model can have 55% accuracy but still lose money if
        error distribution is skewed or signal timing is poor."

    Q: "What would you look for in the error distribution?"
    A: "Ideally:
        - Centered at 0 (no systematic bias)
        - Symmetric (not skewed)
        - No fat tails (no extreme outliers)
        Red flags:
        - Mean ≠ 0: Model consistently over/under predicts
        - Skewed right: Model underestimates gains
        - Skewed left: Model underestimates losses
        - Fat tails: Model fails catastrophically on rare events"

    Q: "Your strategy underperforms buy-and-hold. Why keep it?"
    A: "I wouldn't in production. But this is a BASELINE.
        It shows what's achievable with price history alone (not much).
        Next steps:
        - Add features (volume, RSI, macroeconomic data)
        - Try better models (XGBoost, LSTM)
        - Optimize thresholds and position sizing
        If none of these help, the market might be efficient
        (can't be predicted with public data)."
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
import os
from typing import Dict
from config.config import OUTPUT_DIR, PLOT_LAST_N_DAYS, FIGURE_DPI, SIGNAL_COLORS, PLOT_STYLE


# Set plotting style
plt.style.use(PLOT_STYLE)


def ensure_output_dir():
    """Create outputs directory if it doesn't exist."""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created directory: {OUTPUT_DIR}/")


def plot_signals_on_price(
    symbol: str,
    prices_df: pd.DataFrame,
    signals_df: pd.DataFrame,
    last_n_days: int = PLOT_LAST_N_DAYS
):
    """
    Plot trading signals overlaid on price chart with technical indicators.

    Shows:
        - Price line chart (Close price)
        - SMA 50 and SMA 200 lines
        - Golden Cross and Death Cross markers
        - BUY/SELL signals as triangles
        - Dips highlighted with different colors
        - Volume spikes

    Args:
        symbol: Stock ticker (for title)
        prices_df: DataFrame with 'Close', 'SMA_50', 'SMA_200' columns
        signals_df: DataFrame with 'signal' column
        last_n_days: Number of recent days to show (default 60)

    Saves:
        outputs/{symbol}_signals.png
    """
    ensure_output_dir()

    # Get last N days
    if len(prices_df) > last_n_days:
        plot_df = prices_df.iloc[-last_n_days:].copy()
        plot_signals = signals_df.iloc[-last_n_days:].copy()
    else:
        plot_df = prices_df.copy()
        plot_signals = signals_df.copy()

    # Create figure with two subplots (price + volume)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10),
                                     gridspec_kw={'height_ratios': [3, 1]})

    # ========== MAIN PRICE CHART (ax1) ==========

    # Plot close price
    ax1.plot(plot_df.index, plot_df['Close'],
            color='#2E86AB', linewidth=2.5, label='Close Price', zorder=2)

    # Plot SMA lines if available
    if 'SMA_50' in plot_df.columns:
        ax1.plot(plot_df.index, plot_df['SMA_50'],
                color='orange', linewidth=1.5, label='SMA 50',
                linestyle='--', alpha=0.7, zorder=1)

    if 'SMA_200' in plot_df.columns:
        ax1.plot(plot_df.index, plot_df['SMA_200'],
                color='purple', linewidth=1.5, label='SMA 200',
                linestyle='--', alpha=0.7, zorder=1)

    # Highlight dips with background shading
    if 'Is_Dip' in plot_df.columns:
        dip_mask = plot_df['Is_Dip'] == 1
        if dip_mask.any():
            # Shade dip regions
            ax1.fill_between(plot_df.index,
                           plot_df['Close'].min(), plot_df['Close'].max(),
                           where=dip_mask, alpha=0.1, color='yellow',
                           label='Dip Zone', zorder=0)

    # Mark Golden Cross and Death Cross
    if 'Golden_Cross' in plot_df.columns:
        golden_mask = plot_df['Golden_Cross'] == 1
        if golden_mask.any():
            ax1.scatter(plot_df[golden_mask].index, plot_df[golden_mask]['Close'],
                      marker='*', color='gold', s=300,
                      label='Golden Cross', zorder=5,
                      edgecolors='black', linewidth=1.5)

    if 'Death_Cross' in plot_df.columns:
        death_mask = plot_df['Death_Cross'] == 1
        if death_mask.any():
            ax1.scatter(plot_df[death_mask].index, plot_df[death_mask]['Close'],
                      marker='X', color='darkred', s=300,
                      label='Death Cross', zorder=5,
                      edgecolors='black', linewidth=1.5)

    # Overlay BUY/SELL signals
    for signal_type in ['BUY', 'SELL']:
        mask = plot_signals['signal'] == signal_type
        signal_dates = plot_signals[mask].index
        signal_prices = plot_df.loc[signal_dates, 'Close']

        if signal_type == 'BUY':
            ax1.scatter(signal_dates, signal_prices,
                      marker='^', color=SIGNAL_COLORS['BUY'], s=150,
                      label='BUY Signal (ARIMA)', zorder=4,
                      edgecolors='darkgreen', linewidth=1.5)
        elif signal_type == 'SELL':
            ax1.scatter(signal_dates, signal_prices,
                      marker='v', color=SIGNAL_COLORS['SELL'], s=150,
                      label='SELL Signal (ARIMA)', zorder=4,
                      edgecolors='darkred', linewidth=1.5)

    # Mark support levels
    if 'Support_Level' in plot_df.columns:
        ax1.plot(plot_df.index, plot_df['Support_Level'],
                color='brown', linewidth=1, label='Support Level',
                linestyle=':', alpha=0.5, zorder=0)

    # Formatting
    ax1.set_title(f'{symbol} - Price Chart with Technical Indicators (Last {len(plot_df)} Days)',
                fontsize=16, fontweight='bold')
    ax1.set_ylabel('Price', fontsize=12)
    ax1.legend(loc='best', fontsize=9, ncol=2)
    ax1.grid(True, alpha=0.3)

    # ========== VOLUME CHART (ax2) ==========

    if 'Volume' in plot_df.columns:
        # Plot volume bars
        colors = ['green' if plot_df['Close'].iloc[i] >= plot_df['Close'].iloc[i-1]
                  else 'red' if i > 0 else 'gray'
                  for i in range(len(plot_df))]

        ax2.bar(plot_df.index, plot_df['Volume'],
               color=colors, alpha=0.6, width=0.8)

        # Plot volume MA if available
        if 'Volume_MA' in plot_df.columns:
            ax2.plot(plot_df.index, plot_df['Volume_MA'],
                    color='blue', linewidth=2, label='Volume MA (20)',
                    linestyle='--', alpha=0.8)

        # Highlight volume spikes
        if 'Volume_Spike' in plot_df.columns:
            spike_mask = plot_df['Volume_Spike'] == 1
            if spike_mask.any():
                ax2.scatter(plot_df[spike_mask].index,
                          plot_df[spike_mask]['Volume'],
                          marker='o', color='yellow', s=100,
                          label='Volume Spike', zorder=3,
                          edgecolors='black', linewidth=1)

        ax2.set_ylabel('Volume', fontsize=12)
        ax2.legend(loc='upper right', fontsize=9)
        ax2.grid(True, alpha=0.3)

    # Format x-axis for bottom plot
    ax2.set_xlabel('Date', fontsize=12)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_signals.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_cumulative_returns(
    symbol: str,
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series
):
    """
    Plot cumulative returns: Strategy vs Buy-and-Hold.

    Shows:
        - Strategy cumulative return (blue line)
        - Buy-and-Hold cumulative return (orange line)
        - Shaded area showing over/underperformance

    Args:
        symbol: Stock ticker
        strategy_returns: Series of daily strategy returns
        benchmark_returns: Series of daily market returns (buy-and-hold)

    Saves:
        outputs/{symbol}_cumulative_returns.png
    """
    ensure_output_dir()

    # Calculate cumulative returns
    strategy_cumulative = (1 + strategy_returns).cumprod()
    benchmark_cumulative = (1 + benchmark_returns).cumprod()

    # Create figure
    fig, ax = plt.subplots(figsize=(14, 7))

    # Plot cumulative returns
    ax.plot(strategy_cumulative.index, strategy_cumulative,
            color='#2E86AB', linewidth=2, label='Strategy')
    ax.plot(benchmark_cumulative.index, benchmark_cumulative,
            color='#F77F00', linewidth=2, label='Buy-and-Hold')

    # Fill between to show over/underperformance
    ax.fill_between(strategy_cumulative.index,
                    strategy_cumulative, benchmark_cumulative,
                    where=(strategy_cumulative >= benchmark_cumulative),
                    color='green', alpha=0.2, label='Outperformance')
    ax.fill_between(strategy_cumulative.index,
                    strategy_cumulative, benchmark_cumulative,
                    where=(strategy_cumulative < benchmark_cumulative),
                    color='red', alpha=0.2, label='Underperformance')

    # Add horizontal line at y=1 (break-even)
    ax.axhline(y=1.0, color='black', linestyle='--', linewidth=1, alpha=0.5)

    # Calculate final returns
    strategy_final = (strategy_cumulative.iloc[-1] - 1) * 100
    benchmark_final = (benchmark_cumulative.iloc[-1] - 1) * 100

    # Formatting
    ax.set_title(
        f'{symbol} - Cumulative Returns\n'
        f'Strategy: {strategy_final:+.1f}%  |  Buy-and-Hold: {benchmark_final:+.1f}%',
        fontsize=16, fontweight='bold'
    )
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Cumulative Return (Portfolio Value)', fontsize=12)
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)

    # Format x-axis
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_cumulative_returns.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_prediction_scatter(
    symbol: str,
    predictions_df: pd.DataFrame
):
    """
    Scatter plot: Actual vs Predicted returns.

    Shows:
        - Each point = one prediction
        - x-axis = actual return
        - y-axis = predicted return
        - 45-degree line = perfect prediction
        - Color = correct/incorrect direction

    Args:
        symbol: Stock ticker
        predictions_df: DataFrame with 'actual_return', 'predicted_return'

    Saves:
        outputs/{symbol}_scatter.png
    """
    ensure_output_dir()

    # Determine correct/incorrect direction
    correct_direction = (
        (predictions_df['actual_return'] > 0) == (predictions_df['predicted_return'] > 0)
    )

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 10))

    # Scatter plot with color by correctness
    ax.scatter(predictions_df[correct_direction]['actual_return'],
              predictions_df[correct_direction]['predicted_return'],
              alpha=0.6, s=30, color='green', label='Correct Direction', edgecolors='black', linewidth=0.5)
    ax.scatter(predictions_df[~correct_direction]['actual_return'],
              predictions_df[~correct_direction]['predicted_return'],
              alpha=0.6, s=30, color='red', label='Wrong Direction', edgecolors='black', linewidth=0.5)

    # 45-degree reference line (perfect prediction)
    lims = [
        min(predictions_df['actual_return'].min(), predictions_df['predicted_return'].min()),
        max(predictions_df['actual_return'].max(), predictions_df['predicted_return'].max())
    ]
    ax.plot(lims, lims, 'k--', alpha=0.5, linewidth=2, label='Perfect Prediction', zorder=0)

    # Add quadrant lines (zero axes)
    ax.axhline(y=0, color='gray', linestyle='-', linewidth=0.5, alpha=0.5)
    ax.axvline(x=0, color='gray', linestyle='-', linewidth=0.5, alpha=0.5)

    # Formatting
    ax.set_title(f'{symbol} - Actual vs Predicted Returns', fontsize=16, fontweight='bold')
    ax.set_xlabel('Actual Return', fontsize=12)
    ax.set_ylabel('Predicted Return', fontsize=12)
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal', adjustable='box')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_scatter.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_error_distribution(
    symbol: str,
    predictions_df: pd.DataFrame
):
    """
    Histogram of prediction errors.

    Shows:
        - Distribution of (actual - predicted)
        - Vertical line at mean error
        - Ideal: centered at 0, symmetric

    Args:
        symbol: Stock ticker
        predictions_df: DataFrame with 'prediction_error'

    Saves:
        outputs/{symbol}_error_dist.png
    """
    ensure_output_dir()

    errors = predictions_df['prediction_error']

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))

    # Histogram
    ax.hist(errors, bins=50, color='#2E86AB', alpha=0.7, edgecolor='black', linewidth=0.5)

    # Vertical line at 0 (no error)
    ax.axvline(x=0, color='green', linestyle='--', linewidth=2, label='Zero Error', alpha=0.7)

    # Vertical line at mean error
    mean_error = errors.mean()
    ax.axvline(x=mean_error, color='red', linestyle='--', linewidth=2,
              label=f'Mean Error: {mean_error:.4f}', alpha=0.7)

    # Statistics text box
    stats_text = (
        f"Mean: {errors.mean():.4f}\n"
        f"Std: {errors.std():.4f}\n"
        f"Median: {errors.median():.4f}\n"
        f"Skew: {errors.skew():.2f}"
    )
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
           fontsize=11, verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    # Formatting
    ax.set_title(f'{symbol} - Prediction Error Distribution', fontsize=16, fontweight='bold')
    ax.set_xlabel('Prediction Error (Actual - Predicted)', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3, axis='y')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_error_dist.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_signal_distribution(
    symbol: str,
    signals_df: pd.DataFrame
):
    """
    Bar chart of signal distribution.

    Shows:
        - Count of BUY / SELL / HOLD signals
        - Color-coded (green/red/gray)

    Args:
        symbol: Stock ticker
        signals_df: DataFrame with 'signal' column

    Saves:
        outputs/{symbol}_signal_dist.png
    """
    ensure_output_dir()

    # Count signals
    signal_counts = signals_df['signal'].value_counts()

    # Ensure all signal types are present (even if count = 0)
    for signal_type in ['BUY', 'SELL', 'HOLD']:
        if signal_type not in signal_counts:
            signal_counts[signal_type] = 0

    # Reorder for consistent display
    signal_counts = signal_counts[['BUY', 'SELL', 'HOLD']]

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 7))

    # Bar chart
    colors = [SIGNAL_COLORS['BUY'], SIGNAL_COLORS['SELL'], SIGNAL_COLORS['HOLD']]
    bars = ax.bar(signal_counts.index, signal_counts.values, color=colors,
                  edgecolor='black', linewidth=1.5)

    # Add count labels on bars
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{int(height)}\n({height/len(signals_df)*100:.1f}%)',
               ha='center', va='bottom', fontsize=12, fontweight='bold')

    # Formatting
    ax.set_title(f'{symbol} - Signal Distribution', fontsize=16, fontweight='bold')
    ax.set_xlabel('Signal Type', fontsize=12)
    ax.set_ylabel('Count', fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_signal_dist.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_direction_accuracy_breakdown(
    symbol: str,
    metrics_dict: Dict
):
    """
    Grouped bar chart: UP day accuracy vs DOWN day accuracy.

    Shows:
        - Accuracy when market went UP
        - Accuracy when market went DOWN
        - Reveals systematic bias

    Args:
        symbol: Stock ticker
        metrics_dict: Dictionary with 'up_day_accuracy', 'down_day_accuracy'

    Saves:
        outputs/{symbol}_direction_breakdown.png

    Interpretation:
        - Both > 50%: Model works in both directions [OK]
        - UP high, DOWN low: Bull market bias (only predicts up)
        - UP low, DOWN high: Bear market bias (only predicts down)
    """
    ensure_output_dir()

    # Extract accuracies
    up_acc = metrics_dict.get('up_day_accuracy', 0.0) * 100
    down_acc = metrics_dict.get('down_day_accuracy', 0.0) * 100
    overall_acc = metrics_dict.get('direction_accuracy', 0.0) * 100

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 7))

    # Data
    categories = ['UP Days', 'DOWN Days', 'Overall']
    accuracies = [up_acc, down_acc, overall_acc]
    colors = ['green', 'red', 'blue']

    # Bar chart
    bars = ax.bar(categories, accuracies, color=colors, alpha=0.7,
                  edgecolor='black', linewidth=1.5)

    # Add 50% reference line (random guess)
    ax.axhline(y=50, color='black', linestyle='--', linewidth=2,
              label='Random Guess (50%)', alpha=0.5)

    # Add percentage labels on bars
    for bar, acc in zip(bars, accuracies):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{acc:.1f}%',
               ha='center', va='bottom', fontsize=14, fontweight='bold')

    # Formatting
    ax.set_title(f'{symbol} - Direction Accuracy Breakdown', fontsize=16, fontweight='bold')
    ax.set_ylabel('Accuracy (%)', fontsize=12)
    ax.set_ylim(0, 100)
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3, axis='y')

    # Add interpretation text
    bias_text = ""
    if up_acc > down_acc + 10:
        bias_text = "⚠ Bull market bias: Better at predicting UP days"
    elif down_acc > up_acc + 10:
        bias_text = "⚠ Bear market bias: Better at predicting DOWN days"
    else:
        bias_text = "[OK] Balanced: Similar accuracy for UP and DOWN days"

    ax.text(0.5, 0.02, bias_text, transform=ax.transAxes,
           fontsize=11, ha='center',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_direction_breakdown.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def plot_dip_analysis(
    symbol: str,
    prices_df: pd.DataFrame,
    signals_df: pd.DataFrame,
    last_n_days: int = PLOT_LAST_N_DAYS
):
    """
    Plot detailed dip analysis showing first, second, and third dips.

    Shows:
        - Price chart
        - Recent high line
        - Dip zones highlighted
        - Dip sequence numbers (1st, 2nd, 3rd dip)
        - Buy signals specifically on dips
        - Support levels
        - RSI subplot showing oversold conditions

    Args:
        symbol: Stock ticker
        prices_df: DataFrame with dip detection columns
        signals_df: DataFrame with signals
        last_n_days: Number of days to display

    Saves:
        outputs/{symbol}_dip_analysis.png
    """
    ensure_output_dir()

    # Get last N days
    if len(prices_df) > last_n_days:
        plot_df = prices_df.iloc[-last_n_days:].copy()
        plot_signals = signals_df.iloc[-last_n_days:].copy()
    else:
        plot_df = prices_df.copy()
        plot_signals = signals_df.copy()

    # Create figure with subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10),
                                    gridspec_kw={'height_ratios': [2, 1]})

    # ========== PRICE & DIP ANALYSIS (ax1) ==========

    # Plot close price
    ax1.plot(plot_df.index, plot_df['Close'],
            color='#2E86AB', linewidth=2.5, label='Close Price', zorder=2)

    # Plot recent high line
    if 'Recent_High' in plot_df.columns:
        ax1.plot(plot_df.index, plot_df['Recent_High'],
                color='green', linewidth=1, label='Recent High',
                linestyle=':', alpha=0.6, zorder=1)

    # Plot support level
    if 'Support_Level' in plot_df.columns:
        ax1.plot(plot_df.index, plot_df['Support_Level'],
                color='brown', linewidth=1, label='Support Level',
                linestyle=':', alpha=0.6, zorder=1)

    # Highlight dip zones with different colors based on sequence
    if 'Is_Dip' in plot_df.columns and 'Dip_Sequence' in plot_df.columns:
        # Get unique dip sequences
        dip_sequences = plot_df[plot_df['Is_Dip'] == 1]['Dip_Sequence'].unique()

        colors = ['yellow', 'orange', 'lightcoral', 'pink', 'lightblue']

        for seq in dip_sequences:
            if seq == 0:
                continue

            mask = (plot_df['Is_Dip'] == 1) & (plot_df['Dip_Sequence'] == seq)
            if mask.any():
                color = colors[(seq - 1) % len(colors)]
                label = f'Dip #{int(seq)}'

                # Shade the dip zone
                ax1.fill_between(plot_df.index,
                               plot_df['Close'].min(), plot_df['Close'].max(),
                               where=mask, alpha=0.15, color=color,
                               label=label, zorder=0)

                # Add text annotation for dip number
                dip_dates = plot_df[mask].index
                if len(dip_dates) > 0:
                    mid_date = dip_dates[len(dip_dates)//2]
                    mid_price = plot_df.loc[mid_date, 'Close']
                    ax1.text(mid_date, mid_price, f'DIP {int(seq)}',
                           fontsize=10, fontweight='bold',
                           bbox=dict(boxstyle='round', facecolor=color, alpha=0.7))

    # Mark BUY signals specifically on dips
    buy_mask = plot_signals['signal'] == 'BUY'
    buy_dates = plot_signals[buy_mask].index
    buy_prices = plot_df.loc[buy_dates, 'Close']

    # Separate buy signals on dips vs not on dips
    if 'Is_Dip' in plot_df.columns:
        on_dip_mask = plot_df.loc[buy_dates, 'Is_Dip'] == 1
        buy_on_dip = buy_dates[on_dip_mask]
        buy_not_on_dip = buy_dates[~on_dip_mask]

        # Buy signals ON dips (good entries)
        if len(buy_on_dip) > 0:
            ax1.scatter(buy_on_dip, plot_df.loc[buy_on_dip, 'Close'],
                      marker='^', color='darkgreen', s=200,
                      label='BUY on Dip (Good Entry)', zorder=5,
                      edgecolors='black', linewidth=2)

        # Buy signals NOT on dips (less optimal)
        if len(buy_not_on_dip) > 0:
            ax1.scatter(buy_not_on_dip, plot_df.loc[buy_not_on_dip, 'Close'],
                      marker='^', color='lightgreen', s=120,
                      label='BUY (Not on Dip)', zorder=4,
                      edgecolors='gray', linewidth=1)
    else:
        ax1.scatter(buy_dates, buy_prices,
                  marker='^', color='green', s=150,
                  label='BUY Signal', zorder=4,
                  edgecolors='black', linewidth=1.5)

    # Mark SELL signals
    sell_mask = plot_signals['signal'] == 'SELL'
    sell_dates = plot_signals[sell_mask].index
    if len(sell_dates) > 0:
        sell_prices = plot_df.loc[sell_dates, 'Close']
        ax1.scatter(sell_dates, sell_prices,
                  marker='v', color='red', s=150,
                  label='SELL Signal', zorder=4,
                  edgecolors='black', linewidth=1.5)

    # Formatting
    ax1.set_title(f'{symbol} - Dip Analysis: Identifying Trading Opportunities',
                fontsize=16, fontweight='bold')
    ax1.set_ylabel('Price', fontsize=12)
    ax1.legend(loc='best', fontsize=8, ncol=2)
    ax1.grid(True, alpha=0.3)

    # ========== RSI SUBPLOT (ax2) ==========

    if 'RSI' in plot_df.columns:
        # Plot RSI
        ax2.plot(plot_df.index, plot_df['RSI'],
                color='purple', linewidth=2, label='RSI (14)')

        # Oversold and overbought lines
        ax2.axhline(y=30, color='green', linestyle='--',
                   linewidth=1.5, alpha=0.7, label='Oversold (30)')
        ax2.axhline(y=70, color='red', linestyle='--',
                   linewidth=1.5, alpha=0.7, label='Overbought (70)')
        ax2.axhline(y=50, color='gray', linestyle=':',
                   linewidth=1, alpha=0.5)

        # Shade oversold regions
        ax2.fill_between(plot_df.index, 0, 30,
                        where=(plot_df['RSI'] < 30),
                        alpha=0.2, color='green',
                        label='Oversold Zone')

        # Formatting
        ax2.set_ylabel('RSI', fontsize=12)
        ax2.set_ylim(0, 100)
        ax2.legend(loc='best', fontsize=9)
        ax2.grid(True, alpha=0.3)

    # Format x-axis
    ax2.set_xlabel('Date', fontsize=12)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Tight layout
    fig.tight_layout()

    # Save
    filename = f"{OUTPUT_DIR}/{symbol.replace('.', '_')}_dip_analysis.png"
    fig.savefig(filename, dpi=FIGURE_DPI, bbox_inches='tight')
    plt.close(fig)

    print(f"  Saved: {filename}")


def generate_all_plots(
    symbol: str,
    prices_df: pd.DataFrame,
    predictions_df: pd.DataFrame,
    signals_df: pd.DataFrame,
    metrics_dict: Dict,
    benchmark_returns: pd.Series
):
    """
    Generate all 6 plot types for one stock.

    Args:
        symbol: Stock ticker
        prices_df: DataFrame with Close prices
        predictions_df: DataFrame with predictions
        signals_df: DataFrame with signals
        metrics_dict: Dictionary with metrics
        benchmark_returns: Series of buy-and-hold returns

    Saves:
        6 PNG files to outputs/ directory
    """
    print(f"\n{'-'*60}")
    print(f"GENERATING VISUALIZATIONS: {symbol}")
    print(f"{'-'*60}")

    # 1. Signals on price chart (with SMA, golden/death cross, volume)
    plot_signals_on_price(symbol, prices_df, signals_df)

    # 2. NEW: Dip analysis chart (1st, 2nd, 3rd dips with RSI)
    plot_dip_analysis(symbol, prices_df, signals_df)

    # 3. Cumulative returns comparison
    strategy_returns = metrics_dict['strategy_returns']
    plot_cumulative_returns(symbol, strategy_returns, benchmark_returns)

    # 4. Prediction scatter
    plot_prediction_scatter(symbol, predictions_df)

    # 5. Error distribution
    plot_error_distribution(symbol, predictions_df)

    # 6. Signal distribution
    plot_signal_distribution(symbol, signals_df)

    # 7. Direction accuracy breakdown
    plot_direction_accuracy_breakdown(symbol, metrics_dict)

    print(f"{'-'*60}")
    print(f"[OK] All visualizations saved to {OUTPUT_DIR}/")
    print(f"  Total plots: 7 (added dip analysis chart)")
    print(f"{'-'*60}\n")


# Example usage
if __name__ == "__main__":
    # Test visualization module with synthetic data
    print("Testing visualization module with synthetic data\n")

    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100, freq='D')

    # Sample price data
    prices = 100 * (1 + np.random.randn(100).cumsum() * 0.01)
    prices_df = pd.DataFrame({'Close': prices}, index=dates)

    # Sample predictions
    actual_returns = np.random.randn(100) * 0.02
    predicted_returns = actual_returns + np.random.randn(100) * 0.01

    predictions_df = pd.DataFrame({
        'actual_return': actual_returns,
        'predicted_return': predicted_returns,
        'prediction_error': actual_returns - predicted_returns
    }, index=dates)

    # Sample signals
    signals = ['BUY' if p > 0 else 'SELL' if p < -0.01 else 'HOLD' for p in predicted_returns]
    positions = [1 if s == 'BUY' else 0 for s in signals]

    signals_df = pd.DataFrame({
        'signal': signals,
        'position': positions,
        'actual_return': actual_returns
    }, index=dates)

    # Sample metrics
    metrics_dict = {
        'direction_accuracy': 0.55,
        'up_day_accuracy': 0.60,
        'down_day_accuracy': 0.50,
        'strategy_returns': pd.Series(actual_returns * np.array(positions), index=dates)
    }

    # Benchmark returns
    benchmark_returns = pd.Series(actual_returns, index=dates)

    # Generate all plots
    generate_all_plots('TEST', prices_df, predictions_df, signals_df, metrics_dict, benchmark_returns)

    print("\n[OK] Visualization module test completed successfully")
    print(f"  Check {OUTPUT_DIR}/ for generated plots")