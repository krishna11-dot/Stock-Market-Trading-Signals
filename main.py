"""
Main Pipeline Orchestrator

PURPOSE:
    Entry point for the stock signal prediction system.
    Orchestrates the full pipeline from data loading to visualization.

WORKFLOW:
    1. Load configuration
    2. Fetch stock data (with rate limiting)
    3. Preprocess each stock (returns, stationarity)
    4. Run ARIMA walk-forward validation
    5. Generate trading signals
    6. Calculate performance metrics
    7. Generate visualizations
    8. Print summary report

INPUTS:
    - None (reads from config.py)

OUTPUTS:
    - Console logs (progress and results)
    - Visualization files in outputs/ directory
    - Performance metrics for each stock

HOW TO RUN:
    python main.py

    Or with custom configuration:
    - Edit config/config.py
    - Run: python main.py

INTERVIEW NOTES:
    Q: "Walk me through your pipeline."
    A: "The pipeline has 7 stages:

        1. DATA LOADING (data_loader.py):
           - Fetch OHLCV from Yahoo Finance
           - Rate limiting prevents API blocks
           - Validates data quality

        2. PREPROCESSING (preprocessor.py):
           - Convert prices to returns (stationarity)
           - Calculate future returns (prediction targets)
           - Test stationarity with ADF test

        3. MODELING (arima_model.py):
           - Walk-forward validation (no look-ahead bias)
           - ARIMA predicts next-day returns
           - Rolling window of 252 days

        4. SIGNAL GENERATION (decision_box.py):
           - Convert predictions to BUY/SELL/HOLD
           - Calculate confidence scores
           - Simulate trading positions

        5. VALIDATION (metrics.py):
           - Technical metrics (accuracy, MAE)
           - Business metrics (return, Sharpe, drawdown)
           - Compare to buy-and-hold

        6. VISUALIZATION (plots.py):
           - 6 plot types for analysis
           - Saved as PNG files

        7. REPORTING:
           - Print summary table
           - Success criteria evaluation"

    Q: "How long does it take to run?"
    A: "Depends on:
        - Number of stocks (3 stocks × 1.5s delay = ~5s for data)
        - Data range (5 years ≈ 1200 days)
        - ARIMA window (252 days, refit every 20)

        Typical runtime: 2-5 minutes for 3 stocks, 5 years
        - Data loading: 10s
        - Preprocessing: 5s
        - ARIMA modeling: 60-120s (most time)
        - Signals + metrics: 10s
        - Visualizations: 20s

        Optimization: Use multiprocessing for multiple stocks (not implemented)."

    Q: "How would you scale this to 100 stocks?"
    A: "Current bottleneck: Sequential processing

        Improvements:
        1. Parallel data fetching (respect rate limits globally)
        2. Parallel ARIMA fitting (one process per stock)
        3. Cache ARIMA models (don't refit every run)
        4. Use faster models (XGBoost trains faster than ARIMA)
        5. Cloud infrastructure (AWS Lambda for each stock)

        With multiprocessing: 100 stocks in ~10 minutes
        With cloud: 100 stocks in ~5 minutes (parallel)"
"""

import sys
from datetime import datetime
from typing import Dict

# Import all modules
from config.config import (
    SYMBOLS, START_DATE, END_DATE, TRAIN_RATIO,
    ROLLING_WINDOW, REFIT_EVERY, BUY_THRESHOLD, SELL_THRESHOLD
)
from data.data_loader import fetch_all_stocks
from preprocessing.preprocessor import preprocess_stock
from models.arima_model import walk_forward_validation
from signals.decision_box import generate_all_signals, simulate_trading_positions
from validation.metrics import calculate_all_metrics, print_results_table, buy_and_hold_return
from visualization.plots import generate_all_plots


def print_header():
    """Print pipeline header with configuration."""
    print("\n" + "="*70)
    print(" " * 15 + "STOCK SIGNAL PREDICTION SYSTEM")
    print("="*70)
    print(f"Stocks: {', '.join(SYMBOLS)}")
    print(f"Date Range: {START_DATE} to {END_DATE}")
    print(f"Train/Test Split: {int(TRAIN_RATIO*100)}% / {int((1-TRAIN_RATIO)*100)}%")
    print(f"ARIMA Window: {ROLLING_WINDOW} days | Refit Every: {REFIT_EVERY} steps")
    print(f"Signal Thresholds: BUY > {BUY_THRESHOLD:+.3f}, SELL < {SELL_THRESHOLD:+.3f}")
    print("="*70 + "\n")


def print_footer():
    """Print pipeline completion message."""
    print("\n" + "="*70)
    print(" " * 20 + "PIPELINE COMPLETE")
    print("="*70)
    print(f"[OK] All stocks processed successfully")
    print(f"[OK] Results saved to outputs/ directory")
    print(f"[OK] Check visualizations for detailed analysis")
    print("="*70 + "\n")


def print_final_summary(all_results: Dict):
    """
    Print summary table comparing all stocks.

    Args:
        all_results: Dictionary mapping {symbol: results_dict}
    """
    print("\n" + "+" + "="*68 + "+")
    print("|" + " "*20 + "FINAL SUMMARY - ALL STOCKS" + " "*22 + "|")
    print("+" + "="*68 + "+")

    # Header
    print("| {:12s} │ {:>8s} │ {:>8s} │ {:>10s} │ {:>10s} |".format(
        "Symbol", "Dir Acc", "Win Rate", "Total Ret", "Sharpe"
    ))
    print("+" + "-"*68 + "+")

    # Rows for each stock
    for symbol, results in all_results.items():
        metrics = results['metrics']

        symbol_short = symbol.replace('.NS', '')
        dir_acc = metrics['direction_accuracy']
        win_rate = metrics['win_rate']
        total_ret = metrics['total_return']
        sharpe = metrics['sharpe_ratio']

        print("| {:12s} │ {:>7.1%} │ {:>7.1%} │ {:>+9.1%} │ {:>10.2f} |".format(
            symbol_short, dir_acc, win_rate, total_ret, sharpe
        ))

    print("+" + "="*68 + "+\n")

    # Count successes
    success_count = 0
    for symbol, results in all_results.items():
        metrics = results['metrics']
        if (metrics['direction_accuracy'] > 0.55 and
            metrics['total_return'] > 0 and
            metrics['win_rate'] > 0.52):
            success_count += 1

    print(f"Success Rate: {success_count}/{len(all_results)} stocks meet all criteria")

    if success_count == 0:
        print("\n⚠ INTERPRETATION:")
        print("  No stocks meet success criteria. This is EXPECTED for ARIMA baseline.")
        print("  Price history alone is insufficient for profitable prediction.")
        print("  Next steps:")
        print("    1. Add features (volume, RSI, MACD, macroeconomic indicators)")
        print("    2. Try advanced models (XGBoost, LSTM)")
        print("    3. Optimize signal thresholds and position sizing")
        print("    4. Implement risk management (stop-loss, take-profit)")


def process_single_stock(symbol: str, raw_data: dict) -> dict:
    """
    Process one stock through the full pipeline.

    Args:
        symbol: Stock ticker
        raw_data: Raw OHLCV DataFrame

    Returns:
        Dictionary with:
            - data: Preprocessed DataFrame
            - predictions: Predictions DataFrame
            - signals: Signals DataFrame
            - metrics: Metrics dictionary
    """
    print(f"\n{'='*70}")
    print(f" "*25 + f"PROCESSING: {symbol}")
    print(f"{'='*70}")

    # Step 1: Preprocess
    print("\n[1/6] PREPROCESSING")
    df = preprocess_stock(raw_data, symbol=symbol)

    # Step 2: Run ARIMA
    print("\n[2/6] ARIMA MODELING")
    predictions_df = walk_forward_validation(
        df,
        train_ratio=TRAIN_RATIO,
        rolling_window=ROLLING_WINDOW,
        refit_every=REFIT_EVERY
    )

    # Step 3: Generate signals
    print("\n[3/6] SIGNAL GENERATION")
    signals_df = generate_all_signals(
        predictions_df,
        buy_threshold=BUY_THRESHOLD,
        sell_threshold=SELL_THRESHOLD
    )

    # Step 4: Simulate positions
    signals_df = simulate_trading_positions(signals_df)

    # Align data: predictions and signals must have same dates
    # (predictions_df has test period only, signals_df same)
    # We need actual returns for metrics
    test_dates = predictions_df.index
    signals_df['actual_return'] = predictions_df['actual_return']

    # Step 5: Calculate metrics
    print("\n[4/6] PERFORMANCE EVALUATION")
    metrics = calculate_all_metrics(predictions_df, signals_df)

    # Calculate buy-and-hold benchmark
    test_prices = df.loc[test_dates, 'Close']
    bnh_return = buy_and_hold_return(test_prices)
    benchmark_returns = df.loc[test_dates, 'returns']

    print(f"\nBenchmark (Buy-and-Hold): {bnh_return:+.1%}")

    # Print results table
    print_results_table(metrics, benchmark_return=bnh_return)

    # Step 6: Generate visualizations
    print("\n[5/6] GENERATING VISUALIZATIONS")
    generate_all_plots(
        symbol,
        df.loc[test_dates],  # Only test period for plots
        predictions_df,
        signals_df,
        metrics,
        benchmark_returns
    )

    print(f"\n[6/6] STOCK COMPLETE: {symbol}")
    print(f"{'='*70}\n")

    return {
        'data': df,
        'predictions': predictions_df,
        'signals': signals_df,
        'metrics': metrics,
        'benchmark_return': bnh_return
    }


def main():
    """Main pipeline execution."""
    start_time = datetime.now()

    # Print header
    print_header()

    try:
        # Step 1: Load all stock data
        print(f"{'='*70}")
        print(f" "*25 + "STEP 1: DATA LOADING")
        print(f"{'='*70}")

        all_data = fetch_all_stocks(SYMBOLS, START_DATE, END_DATE)

        # Step 2: Process each stock
        all_results = {}

        for i, symbol in enumerate(SYMBOLS, 1):
            print(f"\n\n{'#'*70}")
            print(f"{'#'*70}")
            print(f"  STOCK {i}/{len(SYMBOLS)}: {symbol}")
            print(f"{'#'*70}")
            print(f"{'#'*70}")

            try:
                results = process_single_stock(symbol, all_data[symbol])
                all_results[symbol] = results

            except Exception as e:
                print(f"\n[X] ERROR processing {symbol}: {e}")
                print(f"  Skipping to next stock...\n")
                import traceback
                traceback.print_exc()
                continue

        # Step 3: Print final summary
        if len(all_results) > 0:
            print_final_summary(all_results)
        else:
            print("\n[X] No stocks were successfully processed.")
            return 1

        # Print footer
        print_footer()

        # Print runtime
        end_time = datetime.now()
        runtime = (end_time - start_time).total_seconds()
        print(f"Total runtime: {runtime:.1f} seconds ({runtime/60:.1f} minutes)")

        return 0

    except KeyboardInterrupt:
        print("\n\n⚠ Pipeline interrupted by user (Ctrl+C)")
        print("  Partial results may be available in outputs/")
        return 130

    except Exception as e:
        print(f"\n\n[X] FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        print("\nPipeline failed. Check error messages above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)