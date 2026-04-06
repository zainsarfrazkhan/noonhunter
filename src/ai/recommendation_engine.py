"""ML-based product recommendation engine."""
from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from src.database.db_manager import db_manager
from src.database.models import Product
from src.utils.logger import get_logger

log = get_logger(__name__)


class RecommendationEngine:
    """Content-based product recommendation engine using cosine similarity.

    Features used: category, brand, price_range, rating, discount_pct.
    """

    def __init__(self):
        self._model_fitted = False
        self._df: Optional[pd.DataFrame] = None
        self._feature_matrix = None

    # ---------------------------------------------------------------- public
    def fit(self) -> None:
        """Build the feature matrix from the product database."""
        with db_manager.session() as db:
            products = db.query(Product).all()
            if not products:
                log.warning("No products in DB – recommendation engine not fitted.")
                return

            records = [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "brand": p.brand or "unknown",
                    "category": p.category or "unknown",
                    "price": p.current_price or 0,
                    "rating": p.rating or 0,
                    "discount_pct": p.discount_pct or 0,
                    "review_count": p.review_count or 0,
                }
                for p in products
            ]

        self._df = pd.DataFrame(records)
        self._feature_matrix = self._build_features(self._df)
        self._model_fitted = True
        log.info(f"Recommendation engine fitted with {len(records)} products.")

    def recommend(
        self,
        product_id: str,
        top_n: int = 10,
        exclude_same: bool = True,
    ) -> List[Dict]:
        """Return top-N similar products for *product_id*."""
        if not self._model_fitted:
            self.fit()

        if self._df is None or self._feature_matrix is None:
            return []

        matches = self._df[self._df["product_id"] == product_id]
        if matches.empty:
            log.warning(f"Product {product_id} not found in recommendation index.")
            return []

        idx = matches.index[0]
        scores = self._cosine_similarity_row(self._feature_matrix, idx)

        # Sort descending, exclude self
        top_indices = np.argsort(scores)[::-1]
        results: List[Dict] = []
        for i in top_indices:
            if i == idx and exclude_same:
                continue
            row = self._df.iloc[i]
            results.append(
                {
                    "product_id": row["product_id"],
                    "name": row["name"],
                    "brand": row["brand"],
                    "category": row["category"],
                    "price": row["price"],
                    "rating": row["rating"],
                    "similarity_score": round(float(scores[i]), 4),
                }
            )
            if len(results) >= top_n:
                break

        return results

    def recommend_by_preferences(
        self,
        max_price: float = 1000,
        category: str = "",
        min_rating: float = 3.5,
        top_n: int = 10,
    ) -> List[Dict]:
        """Return top products matching the given preference filters."""
        if not self._model_fitted:
            self.fit()

        if self._df is None:
            return []

        mask = (
            (self._df["price"] <= max_price)
            & (self._df["rating"] >= min_rating)
        )
        if category:
            mask &= self._df["category"].str.contains(category, case=False, na=False)

        filtered = self._df[mask].copy()
        # Score = rating * log(review_count+1) * (1 + discount_pct/100)
        filtered["score"] = (
            filtered["rating"]
            * np.log1p(filtered["review_count"])
            * (1 + filtered["discount_pct"] / 100)
        )
        filtered = filtered.sort_values("score", ascending=False).head(top_n)

        return filtered[["product_id", "name", "brand", "category", "price", "rating"]].to_dict(
            orient="records"
        )

    # ---------------------------------------------------------------- private
    @staticmethod
    def _build_features(df: pd.DataFrame) -> np.ndarray:
        from sklearn.preprocessing import MinMaxScaler  # type: ignore

        numeric = df[["price", "rating", "discount_pct", "review_count"]].fillna(0)
        scaler = MinMaxScaler()
        return scaler.fit_transform(numeric)

    @staticmethod
    def _cosine_similarity_row(matrix: np.ndarray, idx: int) -> np.ndarray:
        row = matrix[idx]
        norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(row)
        norms = np.where(norms == 0, 1, norms)  # avoid division by zero
        return matrix.dot(row) / norms
