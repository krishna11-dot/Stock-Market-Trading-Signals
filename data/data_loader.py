"""
Data Loading Module

PURPOSE:
    Fetch historical OHLCV (Open, High, Low, Close, Volume) data from Yahoo Finance
    with intelligent rate limiting to prevent API blocks.

INPUTS:
    - symbol: Stock ticker string (e.g., 'RELIANCE.NS')
    - start_date: Date string 'YYYY-MM-DD'
    - end_date: Date string 'YYYY-MM-DD'

OUTPUTS:
    - DataFrame with columns: Date (index), Open, High, Low, Close, Volume
    - Auto-adjusted for stock splits and dividends

WHY YFINANCE:
    - Free, no API key required
    - Reliable historical data for global markets
    - Unofficial API  requires careful rate limiting

WHY RATE LIMITING IS CRITICAL:
    - yfinance scrapes Yahoo Finance HTML
    - Too many requests  temporary IP ban (15-60 minutes)
    - Solution: Wait 1.5s between calls, exponential backoff on failures

WHY AUTO_ADJUST=TRUE:
    - Adjusts historical prices for stock splits and dividends
    - Ensures returns calculations are accurate
    - Without adjustment: A 2:1 split looks like a 50% crash

LIMITATIONS:
    - yfinance can break if Yahoo changes their HTML structure
    - No real-time data (15-20 minute delay)
    - Might return incomplete data for illiquid stocks
    - Network-dependent (fails without internet)

INTERVIEW NOTES:
    Q: "Why not use Alpha Vantage or paid APIs?"
    A: "For a learning project, free is fine. In production, I'd use:
        - Alpha Vantage (free tier: 5 calls/min)
        - Quandl (more reliable, better SLAs)
        - Bloomberg Terminal (institutional)"

    Q: "What if yfinance is blocked?"
    A: "Implemented exponential backoff with 3 retries. If still blocked,
        increase RATE_LIMIT_DELAY to 2.0s or use a VPN to change IP."

    Q: "How do you handle missing data (e.g., stock suspended)?"
    A: "yfinance returns empty DataFrame. We catch this with `if df.empty`
        and raise an informative error. Caller decides how to handle."
"""

import yfinance as yf
import pandas as pd
import time
from typing import Dict
from datetime import datetime
from config.config import RATE_LIMIT_DELAY, MAX_RETRIES


def fetch_stock_data(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetch OHLCV data from Yahoo Finance with smart rate limiting.

    Args:
        symbol: Stock ticker (e.g., 'RELIANCE.NS' for Reliance on NSE)
        start_date: Start date string 'YYYY-MM-DD'
        end_date: End date string 'YYYY-MM-DD'

    Returns:
        DataFrame with columns: Date (index), Open, High, Low, Close, Volume

    Raises:
        ValueError: If no data returned (invalid symbol or date range)
        Exception: If all retry attempts fail

    Example:
        >>> df = fetch_stock_data('TCS.NS', '2020-01-01', '2025-12-01')
        >>> print(df.head())
                    Open    High     Low   Close    Volume
        Date
        2020-01-01  2100.0  2150.0  2095.0  2145.0  1500000
    """
    # Convert string dates to datetime objects (fixes yfinance version compatibility issues)
    if isinstance(start_date, str):
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    else:
        start_dt = start_date

    if isinstance(end_date, str):
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
    else:
        end_dt = end_date

    for attempt in range(MAX_RETRIES):
        try:
            print(f"  Fetching {symbol}... (attempt {attempt + 1}/{MAX_RETRIES})")

            # CRITICAL: Wait before each request to respect rate limits
            # Even on first attempt, wait to maintain consistent pacing
            time.sleep(RATE_LIMIT_DELAY)

            # Fetch data from Yahoo Finance
            # Use datetime objects instead of strings for better compatibility
            df = yf.download(
                symbol,
                start=start_dt,
                end=end_dt,
                progress=False,        # Disable progress bar (cleaner output)
                auto_adjust=True,      # Adjust for splits/dividends
                actions=False          # Don't download dividend/split actions
            )

            # Validate data
            if df.empty:
                raise ValueError(f"No data returned for {symbol}. Check symbol or date range.")

            # Flatten MultiIndex columns if necessary (yfinance sometimes returns MultiIndex)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            # Basic validation - just check we have data
            if len(df) < 10:
                raise ValueError(f"Insufficient data for {symbol}. Only {len(df)} rows returned.")

            print(f"  [OK] {symbol}: {len(df)} rows fetched ({df.index[0].date()} to {df.index[-1].date()})")
            return df

        except Exception as e:
            print(f"  [X] Attempt {attempt + 1} failed: {str(e)[:100]}")

            if attempt < MAX_RETRIES - 1:
                # Exponential backoff: wait longer with each retry
                # attempt 0: wait 3.0s, attempt 1: wait 4.5s, attempt 2: wait 6.0s
                wait_time = RATE_LIMIT_DELAY * (attempt + 2)
                print(f"    Waiting {wait_time:.1f}s before retry...")
                time.sleep(wait_time)
            else:
                # All retries exhausted
                raise Exception(
                    f"Failed to fetch {symbol} after {MAX_RETRIES} attempts. "
                    f"Possible causes: invalid symbol, network issue, or API rate limit. "
                    f"Try increasing RATE_LIMIT_DELAY in config.py"
                )


def fetch_all_stocks(symbols: list, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
    """
    Fetch data for multiple stocks with rate limiting between each.

    Args:
        symbols: List of stock tickers (e.g., ['RELIANCE.NS', 'TCS.NS'])
        start_date: Start date string 'YYYY-MM-DD'
        end_date: End date string 'YYYY-MM-DD'

    Returns:
        Dictionary mapping {symbol: DataFrame}

    Example:
        >>> data = fetch_all_stocks(['TCS.NS', 'INFY.NS'], '2020-01-01', '2025-12-01')
        >>> print(data['TCS.NS'].head())

    Notes:
        - Fetches stocks sequentially (not parallel) to respect rate limits
        - Adds extra delay between different stocks
        - Fails fast: if one stock fails, entire function fails
          (could be improved with try-except to skip failed stocks)
    """
    print(f"\n{'='*60}")
    print("DATA LOADING (with rate limiting to prevent API blocks)")
    print(f"{'='*60}")
    print(f"Symbols: {len(symbols)}")
    print(f"Date Range: {start_date} to {end_date}")
    print(f"Rate Limit: {RATE_LIMIT_DELAY}s delay between calls")
    print(f"Max Retries: {MAX_RETRIES}")
    print(f"{'='*60}\n")

    all_data = {}

    for i, symbol in enumerate(symbols):
        print(f"[{i+1}/{len(symbols)}] Processing {symbol}")

        try:
            all_data[symbol] = fetch_stock_data(symbol, start_date, end_date)

            # Extra delay between different stocks (be extra cautious)
            if i < len(symbols) - 1:
                print(f"  Pausing {RATE_LIMIT_DELAY}s before next stock...\n")
                time.sleep(RATE_LIMIT_DELAY)

        except Exception as e:
            print(f"\n[X] FAILED to fetch {symbol}: {e}")
            print(f"  Data collected so far: {list(all_data.keys())}")
            raise  # Re-raise to stop pipeline (don't continue with incomplete data)

    print(f"\n{'='*60}")
    print(f"[OK] SUCCESS: All {len(symbols)} stocks loaded")
    print(f"  Total rows: {sum(len(df) for df in all_data.values())}")
    print(f"{'='*60}\n")

    return all_data


def validate_data_quality(df: pd.DataFrame, symbol: str) -> None:
    """
    Perform basic data quality checks.

    Args:
        df: DataFrame with OHLCV data
        symbol: Stock ticker (for error messages)

    Raises:
        ValueError: If data quality issues detected

    Checks:
        - No missing values in critical columns
        - Prices are positive
        - High >= Low (sanity check)
        - Volume is non-negative
    """
    critical_columns = ['Open', 'High', 'Low', 'Close', 'Volume']

    # Check for missing values
    missing = df[critical_columns].isnull().sum()
    if missing.any():
        raise ValueError(
            f"{symbol}: Missing values detected\n{missing[missing > 0]}"
        )

    # Check for non-positive prices
    price_columns = ['Open', 'High', 'Low', 'Close']
    if (df[price_columns] <= 0).any().any():
        raise ValueError(f"{symbol}: Non-positive prices detected")

    # Sanity check: High should be >= Low
    if (df['High'] < df['Low']).any():
        raise ValueError(f"{symbol}: High < Low detected (data corruption)")

    # Volume should be non-negative
    if (df['Volume'] < 0).any():
        raise ValueError(f"{symbol}: Negative volume detected")

    print(f"  [OK] Data quality checks passed for {symbol}")


# Example usage
if __name__ == "__main__":
    # Test with a single stock
    print("Testing data loader with RELIANCE.NS\n")

    df = fetch_stock_data('RELIANCE.NS', '2024-01-01', '2024-12-01')

    print("\nData Preview:")
    print(df.head())
    print(f"\nShape: {df.shape}")
    print(f"Columns: {df.columns.tolist()}")
    print(f"Date range: {df.index[0].date()} to {df.index[-1].date()}")

    # Test data quality validation
    validate_data_quality(df, 'RELIANCE.NS')

    print("\n[OK] Data loader test completed successfully")
