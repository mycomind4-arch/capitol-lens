"""Natural language research assistant for Congressional Financial Intelligence (CapitolLens).

Supports natural language search filter extraction, trade summary generation,
and objective QA using OpenAI API when available, with deterministic fallback logic.
"""

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Union

from app.market_data.yfinance_client import map_sector

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are CapitolLens Financial Intelligence AI, an objective analyst for public "
    "congressional financial disclosures. Your goal is to highlight patterns, statistics, "
    "timeline correlations, and public disclosure facts without accusing individuals of "
    "wrongdoing or making legal/subjective judgments. Maintain a professional, data-driven, "
    "neutral, and factual tone at all times."
)


class ResearchAssistant:
    """Natural language interface for querying and summarizing congressional trade data."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        """Initialize ResearchAssistant with optional OpenAI API key and model name."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self._client = None

        if self.api_key:
            try:
                import openai

                self._client = openai.OpenAI(api_key=self.api_key)
            except Exception as e:
                logger.warning("Failed to initialize OpenAI client: %s", str(e))
                self._client = None

    def _to_dict(self, obj: Any) -> Dict[str, Any]:
        """Convert ORM model or dict to dictionary representation."""
        if isinstance(obj, dict):
            return obj
        res = {}
        for attr in [
            "id",
            "member_id",
            "ticker",
            "company_name",
            "transaction_type",
            "amount_low",
            "amount_high",
            "transaction_date",
            "disclosure_date",
            "sector",
            "company_sector",
            "name",
            "party",
            "state",
            "chamber",
            "committee_assignments",
        ]:
            if hasattr(obj, attr):
                val = getattr(obj, attr)
                if hasattr(val, "isoformat"):
                    val = val.isoformat()
                res[attr] = val
        return res

    def _fallback_extract_filters(
        self, query: str, members_db: Optional[List[Any]] = None
    ) -> Dict[str, Any]:
        """Deterministic keyword-based filter extraction fallback."""
        query_lower = query.lower()
        filters: Dict[str, Any] = {
            "member_name": None,
            "ticker": None,
            "sector": None,
            "transaction_type": None,
            "min_amount": None,
        }

        # Check for stock ticker (uppercase 1-5 letters in original query or regex match)
        ticker_match = re.search(r"\b[A-Z]{1,5}\b", query)
        if ticker_match and ticker_match.group(0) not in [
            "AI",
            "IN",
            "ON",
            "AT",
            "US",
            "BUY",,
            "SELL",
            "PTR",
        ]:
            filters["ticker"] = ticker_match.group(0)

        # Check transaction type
        if "buy" in query_lower or "purchase" in query_lower:
            filters["transaction_type"] = "purchase"
        elif "sell" in query_lower or "sale" in query_lower:
            filters["transaction_type"] = "sale"

        # Check sector
        for sec in [
            "Defense",
            "Energy",
            "Healthcare",
            "Technology",
            "Finance",
            "Consumer",
            "Industrial",
        ]:
            if sec.lower() in query_lower:
                filters["sector"] = sec
                break

        # Check member names
        if members_db:
            for m in members_db:
                m_dict = self._to_dict(m)
                m_name = m_dict.get("name", "")
                if m_name and m_name.lower() in query_lower:
                    filters["member_name"] = m_name
                    break
                # Try last name
                last_name = m_name.split()[-1] if m_name else ""
                if len(last_name) > 3 and last_name.lower() in query_lower:
                    filters["member_name"] = m_name
                    break

        return filters

    def search_trades(
        self,
        query: str,
        trades_db: List[Union[Dict[str, Any], Any]],
        members_db: Optional[List[Union[Dict[str, Any], Any]]] = None,
    ) -> Dict[str, Any]:
        """Extract structured search filters from natural language query and filter trade database.

        Args:
            query: Natural language query (e.g. 'Show me defense purchases by Nancy Peloton').
            trades_db: List of trade dicts or ORM objects.
            members_db: Optional list of member records for entity matching.

        Returns:
            Dict containing original query, extracted filters, matching results, and result count.
        """
        filters = None

        if self._client:
            try:
                prompt = (
                    f"Extract structured search filters from this user query: '{query}'.\n"
                    "Return JSON with keys: member_name (string or null), ticker (string or null), "
                    "sector (Defense, Energy, Healthcare, Technology, Finance, Consumer, Industrial or null), "
                    "transaction_type ('purchase', 'sale', or null), min_amount (number or null)."
                )

                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.0,
                )

                raw_json = response.choices[0].message.content
                if raw_json:
                    filters = json.loads(raw_json)
            except Exception as e:
                logger.warning("OpenAI search_trades extraction failed: %s", str(e))
                filters = None

        if not filters:
            filters = self._fallback_extract_filters(query, members_db)

        # Apply extracted filters to trades_db
        results = []
        for trade in trades_db:
            t_dict = self._to_dict(trade)
            match = True

            # Member filter
            if filters.get("member_name"):
                target_m = str(filters["member_name"]).lower()
                trade_m = str(
                    t_dict.get("member_name") or t_dict.get("name", "")
                ).lower()
                if target_m not in trade_m and trade_m not in target_m:
                    # Check against member_id if lookup mapping available
                    match = False

            # Ticker filter
            if match and filters.get("ticker"):
                target_ticker = str(filters["ticker"]).upper()
                trade_ticker = str(t_dict.get("ticker", "")).upper()
                if target_ticker != trade_ticker:
                    match = False

            # Transaction type filter
            if match and filters.get("transaction_type"):
                target_tt = str(filters["transaction_type"]).lower()
                trade_tt = str(t_dict.get("transaction_type", "")).lower()
                if (
                    "buy" in target_tt or "purchase" in target_tt
                ) and "purchase" not in trade_tt and "buy" not in trade_tt:
                    match = False
                elif (
                    "sell" in target_tt or "sale" in target_tt
                ) and "sale" not in trade_tt and "sell" not in trade_tt:
                    match = False

            # Sector filter
            if match and filters.get("sector"):
                target_sec = map_sector(filters["sector"])
                trade_sec = map_sector(
                    t_dict.get("company_sector")
                    or t_dict.get("sector")
                    or t_dict.get("company_name")
                )
                if target_sec != trade_sec:
                    match = False

            if match:
                results.append(t_dict)

        return {
            "query": query,
            "filters": filters,
            "count": len(results),
            "results": results,
        }

    def generate_summary(
        self,
        trades: List[Union[Dict[str, Any], Any]],
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate a natural language summary of congressional trade activity.

        Args:
            trades: List of trade dicts or ORM objects.
            context: Optional context string (e.g. timeframe, committee focus).

        Returns:
            Dict with metrics breakdown and natural language summary string.
        """
        if not trades:
            return {
                "total_trades": 0,
                "summary": "No trade data available for the specified context.",
                "metrics": {},
            }

        total_trades = len(trades)
        purchases = 0
        sales = 0
        tickers: Dict[str, int] = {}
        sectors: Dict[str, int] = {}
        members: set = set()

        for t in trades:
            t_dict = self._to_dict(t)
            tt = str(t_dict.get("transaction_type", "")).lower()
            if "sale" in tt or "sell" in tt:
                sales += 1
            else:
                purchases += 1

            ticker = t_dict.get("ticker")
            if ticker:
                tickers[ticker] = tickers.get(ticker, 0) + 1

            sec = map_sector(
                t_dict.get("company_sector")
                or t_dict.get("sector")
                or t_dict.get("company_name")
            )
            sectors[sec] = sectors.get(sec, 0) + 1

            m_name = t_dict.get("member_name") or t_dict.get("member_id")
            if m_name:
                members.add(str(m_name))

        top_tickers = sorted(tickers.items(), key=lambda x: x[1], reverse=True)[:3]
        top_sectors = sorted(sectors.items(), key=lambda x: x[1], reverse=True)[:3]

        metrics = {
            "total_trades": total_trades,
            "purchases": purchases,
            "sales": sales,
            "active_members_count": len(members),
            "top_tickers": [t[0] for t in top_tickers],
            "top_sectors": [s[0] for s in top_sectors],
        }

        # Format fallback text summary
        top_t_str = ", ".join([f"{t[0]} ({t[1]})" for t in top_tickers]) or "N/A"
        top_s_str = ", ".join([f"{s[0]} ({s[1]})" for s in top_sectors]) or "N/A"
        context_str = f" Context: {context}." if context else ""

        fallback_summary = (
            f"Analyzed {total_trades} trade disclosure(s) across {len(members)} member(s).{context_str} "
            f"Breakdown: {purchases} purchase(s) and {sales} sale(s). "
            f"Most traded tickers: {top_t_str}. Primary sectors: {top_s_str}."
        )

        if self._client:
            try:
                prompt = (
                    f"Generate a professional, objective, 2-3 sentence financial analysis summary based on this trade activity:\n"
                    f"Total Trades: {total_trades}, Purchases: {purchases}, Sales: {sales}.\n"
                    f"Top Tickers: {top_t_str}.\n"
                    f"Top Sectors: {top_s_str}.\n"
                    f"Context: {context or 'General disclosure review'}.\n\n"
                    "Remember: maintain an objective tone, flagging patterns without accusing individuals."
                )

                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                )

                llm_summary = response.choices[0].message.content
                if llm_summary:
                    return {
                        "total_trades": total_trades,
                        "metrics": metrics,
                        "summary": llm_summary.strip(),
                    }
            except Exception as e:
                logger.warning("OpenAI summary generation failed: %s", str(e))

        return {
            "total_trades": total_trades,
            "metrics": metrics,
            "summary": fallback_summary,
        }

    def answer_question(
        self,
        question: str,
        trades: List[Union[Dict[str, Any], Any]],
        members: Optional[List[Union[Dict[str, Any], Any]]] = None,
        committees: Optional[List[Union[Dict[str, Any], Any]]] = None,
        votes: Optional[List[Union[Dict[str, Any], Any]]] = None,
    ) -> Dict[str, Any]:
        """Answer user's question about congressional trading patterns using context data.

        Args:
            question: User's research question.
            trades: List of trade records.
            members: List of member records.
            committees: List of committee records.
            votes: List of vote records.

        Returns:
            Dict containing question, response answer string, and context data metrics.
        """
        # Build concise context summary
        summary_res = self.generate_summary(trades, context=f"Question: {question}")

        if self._client:
            try:
                # Prepare context payload sample (max 25 trades for token limit safety)
                sample_trades = [self._to_dict(t) for t in trades[:25]]
                sample_members = (
                    [self._to_dict(m) for m in members[:15]] if members else []
                )

                context_json = json.dumps(
                    {
                        "summary_metrics": summary_res["metrics"],
                        "trades_sample": sample_trades,
                        "members_sample": sample_members,
                    },
                    default=str,
                )

                prompt = (
                    f"User Question: '{question}'\n\n"
                    f"Disclosure Data Context:\n{context_json}\n\n"
                    "Provide a factual, clear, and objective answer based strictly on the provided disclosure data. "
                    "Do not make accusations or speculate on intent."
                )

                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.1,
                )

                answer_text = response.choices[0].message.content
                if answer_text:
                    return {
                        "question": question,
                        "answer": answer_text.strip(),
                        "metrics": summary_res["metrics"],
                    }
            except Exception as e:
                logger.warning("OpenAI answer_question failed: %s", str(e))

        # Fallback response generation
        fallback_answer = (
            f"Based on available public disclosures, {summary_res['summary']} "
            f"When evaluating '{question}', disclosure records show key activity in sectors: "
            f"{', '.join(summary_res['metrics'].get('top_sectors', ['N/A']))} across "
            f"{summary_res['metrics'].get('total_trades', 0)} logged transactions."
        )

        return {
            "question": question,
            "answer": fallback_answer,
            "metrics": summary_res["metrics"],
        }
