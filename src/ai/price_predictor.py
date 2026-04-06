"""Price trend prediction using Prophet or simple linear regression."""
from __future__ import annotations

import datetime
from typing import Dict, List, Optional

from src.database.db_manager import db_manager
from src.database.models import PriceHistory
from src.utils.logger import get_logger

log = get_logger(__name__)


class PricePredictor:
    """Predict future price trends for a tracked product.

    Uses Facebook Prophet when available; falls back to simple
    linear regression via numpy.
    """

    def predict(
        self,
        product_id: str,
        days_ahead: int = 30,
    ) -> Dict:
        """Return a price forecast for *product_id* over the next *days_ahead* days."""
        with db_manager.session() as db:
            history = (
                db.query(PriceHistory)
                .filter(PriceHistory.product_id == product_id)
                .order_by(PriceHistory.recorded_at.asc())
                .all()
            )

        if not history:
            return {"error": "No price history available for prediction."}

        timestamps = [h.recorded_at for h in history]
        prices = [h.price for h in history]

        if len(prices) < 3:
            return {
                "product_id": product_id,
                "method": "insufficient_data",
                "message": "Need at least 3 data points for prediction.",
                "current_price": prices[-1] if prices else None,
            }

        return self._predict_with_best_method(product_id, timestamps, prices, days_ahead)

    # ---------------------------------------------------------------- private
    def _predict_with_best_method(
        self,
        product_id: str,
        timestamps: List[datetime.datetime],
        prices: List[float],
        days_ahead: int,
    ) -> Dict:
        # Try Prophet first
        try:
            return self._predict_prophet(product_id, timestamps, prices, days_ahead)
        except Exception as exc:
            log.debug(f"Prophet unavailable ({exc}), falling back to linear regression.")

        # Fallback: linear regression
        return self._predict_linear(product_id, timestamps, prices, days_ahead)

    @staticmethod
    def _predict_prophet(
        product_id: str,
        timestamps: List[datetime.datetime],
        prices: List[float],
        days_ahead: int,
    ) -> Dict:
        import pandas as pd
        from prophet import Prophet  # type: ignore

        df = pd.DataFrame({"ds": timestamps, "y": prices})
        model = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False)
        model.fit(df)

        future = model.make_future_dataframe(periods=days_ahead)
        forecast = model.predict(future)

        last = forecast.tail(days_ahead)
        predictions = [
            {
                "date": str(row["ds"].date()),
                "predicted_price": round(max(0, row["yhat"]), 2),
                "lower_bound": round(max(0, row["yhat_lower"]), 2),
                "upper_bound": round(max(0, row["yhat_upper"]), 2),
            }
            for _, row in last.iterrows()
        ]

        return {
            "product_id": product_id,
            "method": "prophet",
            "current_price": prices[-1],
            "forecast": predictions,
            "trend": _price_trend(prices[-1], predictions[-1]["predicted_price"]),
        }

    @staticmethod
    def _predict_linear(
        product_id: str,
        timestamps: List[datetime.datetime],
        prices: List[float],
        days_ahead: int,
    ) -> Dict:
        import numpy as np

        # Convert timestamps to numeric (days since first timestamp)
        t0 = timestamps[0]
        x = np.array([(t - t0).total_seconds() / 86400 for t in timestamps])
        y = np.array(prices)

        # Least-squares linear fit
        coeffs = np.polyfit(x, y, 1)
        slope, intercept = coeffs[0], coeffs[1]

        last_x = x[-1]
        predictions = []
        for i in range(1, days_ahead + 1):
            xi = last_x + i
            predicted = max(0, slope * xi + intercept)
            future_date = timestamps[-1] + datetime.timedelta(days=i)
            predictions.append(
                {
                    "date": str(future_date.date()),
                    "predicted_price": round(predicted, 2),
                }
            )

        return {
            "product_id": product_id,
            "method": "linear_regression",
            "current_price": prices[-1],
            "slope_per_day": round(slope, 4),
            "forecast": predictions,
            "trend": _price_trend(prices[-1], predictions[-1]["predicted_price"]),
        }


def _price_trend(current: float, predicted: float) -> str:
    if predicted < current * 0.97:
        return "decreasing"
    elif predicted > current * 1.03:
        return "increasing"
    return "stable"
