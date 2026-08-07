"""Market data client using yfinance with TTL caching and sector mapping."""

import logging
import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import yfinance as yf

logger = logging.getLogger(__name__)


def map_sector(sector: Optional[str]) -> str:
    """Map yfinance or raw sector/industry string to simplified CapitolLens categories:
    Defense, Energy, Healthcare, Technology, Finance, Consumer, Industrial, Other.

    Args:
        sector: Raw sector or industry string from yfinance or input data.

    Returns:
        One of: 'Defense', 'Energy', 'Healthcare', 'Technology', 'Finance',
                'Consumer', 'Industrial', 'Other'.
    """
    if not sector:
        return "Other"

    sec_lower = sector.strip().lower()

    if any(k in sec_lower for k in ["defense", "aerospace", "military", "weapons"]):
        return "Defense"
    elif any(
        k in sec_lower
        for k in [
            "tech",
            "information technology",
            "software",
            "semiconductor",
            "hardware",
            "internet",
        ]
    ):
        return "Technology"
    elif any(
        k in sec_lower
        for k in ["health", "pharmaceutical", "biotech", "medical", "care"]
    ):
        return "Healthcare"
    elif any(
        k in sec_lower
        for k in ["energy", "oil", "gas", "petroleum", "renewable", "clean tech"]
    ):
        return "Energy"
    elif any(
        k in sec_lower
        for k in [
            "finance",
            "financial",
            "bank",
            "insurance",
            "investment",
            "credit",
        ]
    ):
        return "Finance"
    elif any(
        k in sec_lower
        for k in [
            "consumer",
            "retail",
            "discretionary",
            "staples",
            "apparel",
            "food",
            "automotive",
        ]
    ):
        return "Consumer"
    elif any(
        k in sec_lower
        for k in [
            "industrial",
            "manufacturing",
            "transportation",
            "machinery",
            "construction",
            "logistics",
        ]
    ):
        return "Industrial"
    else:
        return "Other"


class MarketDataClient:
    """Client for fetching stock market data via yfinance with TTL caching."""

    def __init__(
        self, price_ttl: int = 300, info_ttl: int = 3600, historical_ttl: int = 3600
    ):
        """Initialize MarketDataClient.

        Args:
            price_ttl: TTL in seconds for real-time prices (default 5 min = 300s).
            info_ttl: TTL in seconds for company info (default 1 hr = 3600s).
            historical_ttl: TTL in seconds for historical prices (default 1 hr = 3600s).
        """
        self.price_ttl = price_ttl
        self.info_ttl = info_ttl
        self.historical_ttl = historical_ttl
        self._cache: Dict[tuple, tuple] = {}

    def _get_from_cache(self, key: tuple, ttl: int) -> Optional[Any]:
        """Retrieve item from cache if not expired."""
        if key in self._cache:
            ts, value = self._cache[key]
            if time.time() - ts < ttl:
                return value
            else:
                del self._cache[key]
        return None

    def _set_in_cache(self, key: tuple, value: Any) -> None:
        """Store item in cache with current timestamp."""
        self._cache[key] = (time.time(), value)

    def _parse_date(self, val: Union[str, date, datetime]) -> date:
        """Helper to standardize date input to datetime.date object."""
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date):
            return val
        if isinstance(val, str):
            # Parse YYYY-MM-DD format or ISO string
            val_clean = val.split("T")[0].strip()
            return datetime.strptime(val_clean, "%Y-%m-%d").date()
        raise ValueError(f"Unsupported date format: {val}")

    def get_current_price(self, ticker: str) -> Optional[float]:
        """Get latest market price for a ticker.

        Args:
            ticker: Stock ticker symbol (e.g. 'NVDA', 'AAPL').

        Returns:
            Latest float price or None if unavailable/error.
        """
        if not ticker:
            return None

        ticker_upper = ticker.strip().upper()
        cache_key = ("current_price", ticker_upper)
        cached = self._get_from_cache(cache_key, self.price_ttl)
        if cached is not None:
            return cached

        try:
            t = yf.Ticker(ticker_upper)
            # Try fast_info first
            price = None
            if hasattr(t, "fast_info") and t.fast_info:
                price = getattr(t.fast_info, "last_price", None)

            if price is None:
                hist = t.history(period="1d")
                if not hist.empty and "Close" in hist.columns:
                    price = float(hist["Close"].iloc[-1])

            if price is not None and not (isinstance(price, float) and float(price) != float(price)):
                price = round(float(price), 2)
                self._set_in_cache(cache_key, price)
                return price

            logger.warning("Could not fetch current price for ticker: %s", ticker_upper)
            return None
        except Exception as e:
            logger.error("Error fetching current price for %s: %s", ticker_upper, str(e))
            return None

    def get_historical_prices(
        self, ticker: str, period: str = "1mo", interval: str = "1d"
    ) -> List[Dict[str, Any]]:
        """Fetch historical OHLCV data for a ticker.

        Args:
            ticker: Stock ticker symbol.
            period: Data period (e.g., '1d', '5d', '1mo', '3mo', '1y', 'max').
            interval: Bar interval (e.g., '1d', '1wk', '1mo').

        Returns:
            List of dicts containing date, open, high, low, close, volume.
        """
        if not ticker:
            return []

        ticker_upper = ticker.strip().upper()
        cache_key = ("historical", ticker_upper, period, interval)
        cached = self._get_from_cache(cache_key, self.historical_ttl)
        if cached is not None:
            return cached

        try:
            t = yf.Ticker(ticker_upper)
            df = t.history(period=period, interval=interval)
            if df.empty:
                return []

            results = []
            for idx, row in df.iterrows():
                dt_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)
                results.append(
                    {
                        "date": dt_str,
                        "open": round(float(row["Open"]), 2) if "Open" in row else None,
                        "high": round(float(row["High"]), 2) if "High" in row else None,
                        "low": round(float(row["Low"]), 2) if "Low" in row else None,
                        "close": round(float(row["Close"]), 2) if "Close" in row else None,
                        "volume": int(row["Volume"]) if "Volume" in row else None,
                    }
                )

            self._set_in_cache(cache_key, results)
            return results
        except Exception as e:
            logger.error("Error fetching historical prices for %s: %s", ticker_upper, str(e))
            return []

    def get_company_info(self, ticker: str) -> Dict[str, Any]:
        """Fetch company info including sector, industry, and market cap.

        Args:
            ticker: Stock ticker symbol.

        Returns:
            Dict with company information (sector, industry, market_cap, company_name, mapped_sector).
        """
        if not ticker:
            return {
                "ticker": "",
                "company_name": "",
                "sector": "Other",
                "industry": "Unknown",
                "market_cap": None,
                "mapped_sector": "Other",
            }

        ticker_upper = ticker.strip().upper()
        cache_key = ("company_info", ticker_upper)
        cached = self._get_from_cache(cache_key, self.info_ttl)
        if cached is not None:
            return cached

        default_info = {
            "ticker": ticker_upper,
            "company_name": ticker_upper,
            "sector": "Other",
            "industry": "Unknown",
            "market_cap": None,
            "mapped_sector": "Other",
        }

        try:
            t = yf.Ticker(ticker_upper)
            info = t.info if hasattr(t, "info") else {}

            raw_sector = info.get("sector") or info.get("category") or ""
            industry = info.get("industry") or "Unknown"
            market_cap = info.get("marketCap")
            company_name = info.get("longName") or info.get("shortName") or ticker_upper

            # Fall back to industry for sector mapping if raw_sector is absent/empty
            search_str = raw_sector if raw_sector else industry
            mapped = map_sector(search_str)

            res = {
                "ticker": ticker_upper,
                "company_name": company_name,
                "sector": raw_sector or "Other",
                "industry": industry,
                "market_cap": market_cap,
                "mapped_sector": mapped,
            }

            self._set_in_cache(cache_key, res)
            return res
        except Exception as e:
            logger.error("Error fetching company info for %s: %s", ticker_upper, str(e))
            return default_info

    def get_price_on_date(
        self, ticker: str, target_date: Union[str, date, datetime]
    ) -> Optional[float]:
        """Get closing price for ticker on or nearest to a specific date.

        Args:
            ticker: Stock ticker symbol.
            target_date: Specific date as string, date, or datetime.

        Returns:
            Closing price float or None if unavailable.
        """
        if not ticker:
            return None

        ticker_upper = ticker.strip().upper()
        try:
            d_obj = self._parse_date(target_date)
        except Exception as e:
            logger.error("Invalid target_date %s: %s", target_date, str(e))
            return None

        date_str = d_obj.strftime("%Y-%m-%d")
        cache_key = ("price_on_date", ticker_upper, date_str)
        cached = self._get_from_cache(cache_key, self.historical_ttl)
        if cached is not None:
            return cached

        try:
            # Query window around date to handle weekends / holidays
            start_dt = d_obj - timedelta(days=5)
            end_dt = d_obj + timedelta(days=5)

            t = yf.Ticker(ticker_upper)
            df = t.history(
                start=start_dt.strftime("%Y-%m-%d"),
                end=end_dt.strftime("%Y-%m-%d"),
            )

            if df.empty or "Close" not in df.columns:
                return None

            # Find row closest to target_date
            df_reset = df.reset_index()
            # Convert index date column to date object
            date_col = df_reset.columns[0]
            df_reset["parsed_date"] = df_reset[date_col].apply(
                lambda x: x.date() if hasattr(x, "date") else x
            )

            # Find exact match or minimum absolute difference in days
            df_reset["days_diff"] = df_reset["parsed_date"].apply(
                lambda d: abs((d - d_obj).days)
            )

            min_row = df_reset.loc[df_reset["days_diff"].idxmin()]
            close_price = round(float(min_row["Close"]), 2)

            self._set_in_cache(cache_key, close_price)
            return close_price
        except Exception as e:
            logger.error(
                "Error getting price on date for %s at %s: %s",
                ticker_upper,
                date_str,
                str(e),
            )
            return None

    def get_price_change(
        self,
        ticker: str,
        start_date: Union[str, date, datetime],
        end_date: Union[str, date, datetime],
    ) -> Dict[str, Any]:
        """Calculate price change and percentage change between two dates.

        Args:
            ticker: Stock ticker symbol.
            start_date: Start date.
            end_date: End date.

        Returns:
            Dict with start_price, end_price, price_change, price_change_pct.
        """
        start_p = self.get_price_on_date(ticker, start_date)
        end_p = self.get_price_on_date(ticker, end_date)

        if start_p is None or end_p is None or start_p == 0:
            return {
                "start_price": start_p,
                "end_price": end_p,
                "price_change": None,
                "price_change_pct": None,
            }

        change = round(end_p - start_p, 2)
        pct_change = round(((end_p - start_p) / start_p) * 100, 2)

        return {
            "start_price": start_p,
            "end_price": end_p,
            "price_change": change,
            "price_change_pct": pct_change,
        }

    def enrich_trade(self, trade_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich trade dict with market data:
        price_at_trade, current_price, price_change_pct, company_sector.

        Args:
            trade_dict: Dictionary containing 'ticker' and 'transaction_date' (or 'date').

        Returns:
            Enriched dictionary copy with added market data fields.
        """
        enriched = dict(trade_dict)
        ticker = trade_dict.get("ticker")
        t_date = trade_dict.get("transaction_date") or trade_dict.get("date")

        if not ticker:
            enriched["price_at_trade"] = None
            enriched["current_price"] = None
            enriched["price_change_pct"] = None
            enriched["company_sector"] = trade_dict.get("sector", "Other")
            return enriched

        # Fetch company info & mapped sector
        info = self.get_company_info(ticker)
        enriched["company_sector"] = info.get("mapped_sector", "Other")
        if "company_name" in info and not enriched.get("company_name"):
            enriched["company_name"] = info["company_name"]

        # Fetch prices
        current_p = self.get_current_price(ticker)
        enriched["current_price"] = current_p

        price_at_trade = None
        if t_date:
            price_at_trade = self.get_price_on_date(ticker, t_date)
        enriched["price_at_trade"] = price_at_trade

        # Calculate percentage change from trade date to now
        if price_at_trade and current_p and price_at_trade > 0:
            enriched["price_change_pct"] = round(
                ((current_p - price_at_trade) / price_at_trade) * 100, 2
            )
        else:
            enriched["price_change_pct"] = None

        return enriched
