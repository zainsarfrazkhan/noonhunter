"""Streamlit dashboard for NoonHunter."""
from __future__ import annotations

import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import List, Dict, Any

from config.settings import settings
from src.scraper.search_engine import SearchEngine
from src.tracker.price_tracker import PriceTracker
from src.tracker.price_history import PriceHistoryManager
from src.analyzer.deal_detector import DealDetector
from src.analyzer.trend_analyzer import TrendAnalyzer
from src.alerts.alert_manager import AlertManager
from src.ai.chat_assistant import ChatAssistant
from src.database.db_manager import db_manager
from src.database.migrations import init_db

# ──────────────────────────────── Config
st.set_page_config(
    page_title="🛒 NoonHunter",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Init DB once
init_db()

# ──────────────────────────────── Cached resources
@st.cache_resource
def get_search_engine():
    return SearchEngine()

@st.cache_resource
def get_tracker():
    return PriceTracker()

@st.cache_resource
def get_deal_detector():
    return DealDetector()

@st.cache_resource
def get_trend_analyzer():
    return TrendAnalyzer()

@st.cache_resource
def get_alert_manager():
    return AlertManager()

@st.cache_resource
def get_chat_assistant():
    return ChatAssistant()

@st.cache_resource
def get_history_manager():
    return PriceHistoryManager()


# ──────────────────────────────── Sidebar
with st.sidebar:
    st.image(
        "https://f.nooncdn.com/s/app/com/noon/nimbus/static/images/noon_logo.svg",
        width=150,
    )
    st.markdown("## 🛒 NoonHunter")
    st.markdown("*Ultimate AI Product Hunter for noon.com UAE*")
    st.divider()
    page = st.radio(
        "Navigate",
        [
            "🔍 Search",
            "💰 Price Tracker",
            "🔥 Deals",
            "📈 Trends",
            "🔔 Alerts",
            "🤖 AI Chat",
        ],
    )
    st.divider()
    ai_status = "✅ OpenAI Connected" if settings.openai_enabled else "⚠️ No OpenAI Key"
    st.caption(ai_status)
    st.caption("Prices in AED 🇦🇪")


# ──────────────────────────────── Pages
def page_search():
    st.title("🔍 Product Search")
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("Search noon.com", placeholder="e.g. iPhone 15, Samsung TV…")
    with col2:
        sort_by = st.selectbox("Sort by", ["popularity", "price_asc", "price_desc", "rating"])

    with st.expander("Filters"):
        c1, c2, c3, c4 = st.columns(4)
        min_price = c1.number_input("Min Price (AED)", value=0, min_value=0)
        max_price = c2.number_input("Max Price (AED)", value=10000, min_value=0)
        min_rating = c3.number_input("Min Rating", value=0.0, min_value=0.0, max_value=5.0, step=0.5)
        brand = c4.text_input("Brand")

    if st.button("🔍 Search", type="primary") and query:
        with st.spinner("Searching noon.com…"):
            engine = get_search_engine()
            results = engine.search(
                query=query,
                min_price=min_price if min_price > 0 else None,
                max_price=max_price if max_price < 10000 else None,
                min_rating=min_rating if min_rating > 0 else None,
                brand=brand or None,
                sort_by=sort_by,
            )

        if not results:
            st.warning("No products found. Try a different query.")
            return

        st.success(f"Found {len(results)} products")

        # Display as cards
        cols = st.columns(3)
        for i, p in enumerate(results):
            with cols[i % 3]:
                with st.container():
                    if p.image_url:
                        st.image(p.image_url, width=150)
                    st.markdown(f"**{p.name[:60]}{'…' if len(p.name) > 60 else ''}**")
                    if p.current_price:
                        price_str = f"AED {p.current_price:.2f}"
                        if p.discount_pct:
                            price_str += f" 🏷️ -{p.discount_pct:.0f}%"
                        st.metric("Price", price_str)
                    if p.rating:
                        st.caption(f"⭐ {p.rating} ({p.review_count or 0} reviews)")
                    if p.product_url:
                        st.link_button("View on noon.com ↗", p.product_url)
                    st.divider()


def page_tracker():
    st.title("💰 Price Tracker")

    tracker = get_tracker()

    with st.form("track_form"):
        url = st.text_input(
            "noon.com Product URL",
            placeholder="https://www.noon.com/uae-en/…",
        )
        submitted = st.form_submit_button("📌 Track This Product", type="primary")
        if submitted and url:
            with st.spinner("Fetching product…"):
                pid = tracker.add_product(url)
            if pid:
                st.success(f"✅ Now tracking product: **{pid}**")
            else:
                st.error("❌ Failed to track product. Check the URL.")

    st.subheader("Tracked Products")
    products = tracker.get_tracked_products()
    if not products:
        st.info("No products tracked yet. Add a product URL above.")
        return

    for p in products:
        with st.expander(f"{p['name']} — AED {p.get('current_price', 'N/A')}"):
            st.write(f"Product ID: `{p['product_id']}`")
            st.write(f"Available: {'✅' if p.get('is_available') else '❌'}")

            # Price chart
            history_mgr = get_history_manager()
            with db_manager.session() as db:
                history = history_mgr.get_history(db, p["product_id"], limit=100)
                stats = history_mgr.get_stats(db, p["product_id"])

            if history:
                df = pd.DataFrame(
                    [{"date": h.recorded_at, "price": h.price} for h in reversed(history)]
                )
                fig = px.line(
                    df, x="date", y="price",
                    title=f"Price History – {p['name'][:40]}",
                    labels={"price": "Price (AED)", "date": "Date"},
                )
                st.plotly_chart(fig, use_container_width=True)

                c1, c2, c3 = st.columns(3)
                c1.metric("Min Price", f"AED {stats.get('min', 0):.2f}" if stats.get('min') else "N/A")
                c2.metric("Max Price", f"AED {stats.get('max', 0):.2f}" if stats.get('max') else "N/A")
                c3.metric("Avg Price", f"AED {stats.get('avg', 0):.2f}" if stats.get('avg') else "N/A")
            else:
                st.caption("No price history recorded yet.")


def page_deals():
    st.title("🔥 Best Deals")

    col1, col2 = st.columns([2, 1])
    query = col1.text_input("Filter deals by category/keyword", value="")
    min_discount = col2.slider("Min discount %", 5, 80, 10)

    if st.button("🔥 Fetch Deals", type="primary"):
        detector = get_deal_detector()
        with st.spinner("Scanning for deals…"):
            deals = detector.get_top_deals(query=query, min_discount=min_discount, limit=30)

        if not deals:
            st.warning("No deals found matching your criteria.")
            return

        # Deal leaderboard
        df = pd.DataFrame(
            [
                {
                    "Name": p.name[:50],
                    "Price (AED)": p.current_price,
                    "Original (AED)": p.original_price,
                    "Discount %": p.discount_pct,
                    "Rating": p.rating,
                    "URL": p.product_url,
                }
                for p in deals
                if p.current_price
            ]
        )

        st.subheader(f"🏆 Top {len(deals)} Deals")
        st.dataframe(df, use_container_width=True)

        # Bar chart
        if not df.empty and "Discount %" in df.columns:
            fig = px.bar(
                df.head(15),
                x="Name",
                y="Discount %",
                color="Discount %",
                color_continuous_scale="Reds",
                title="Top Discounts",
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)


def page_trends():
    st.title("📈 Trending Products")

    category = st.text_input("Category (optional)", placeholder="smartphones, laptops, beauty…")

    col1, col2, col3 = st.columns(3)

    if col1.button("🔥 Trending Now"):
        analyzer = get_trend_analyzer()
        with st.spinner("Fetching trends…"):
            products = analyzer.get_trending(category=category, limit=20)
        _show_product_list(products, "Trending Products")

    if col2.button("⭐ Bestsellers"):
        analyzer = get_trend_analyzer()
        with st.spinner("Fetching bestsellers…"):
            products = analyzer.get_bestsellers(category=category, limit=20)
        _show_product_list(products, "Bestsellers")

    if col3.button("✨ New Arrivals"):
        analyzer = get_trend_analyzer()
        with st.spinner("Fetching new arrivals…"):
            products = analyzer.get_new_arrivals(category=category, limit=20)
        _show_product_list(products, "New Arrivals")


def _show_product_list(products, title: str):
    if not products:
        st.warning("No products found.")
        return
    st.subheader(f"{title} ({len(products)})")
    for p in products:
        with st.container():
            c1, c2 = st.columns([4, 1])
            c1.markdown(f"**{p.name}**")
            if p.current_price:
                c1.caption(
                    f"AED {p.current_price:.2f}"
                    + (f" | -{p.discount_pct:.0f}%" if p.discount_pct else "")
                    + (f" | ⭐ {p.rating}" if p.rating else "")
                )
            if p.product_url:
                c2.link_button("View ↗", p.product_url)


def page_alerts():
    st.title("🔔 Price Alerts")

    manager = get_alert_manager()

    with st.form("alert_form"):
        st.subheader("Create Alert")
        product_id = st.text_input("Product ID", placeholder="e.g. N12345678A")
        target_price = st.number_input("Target Price (AED)", min_value=0.0, step=1.0)
        email = st.text_input("Email (optional)")
        webhook = st.text_input("Webhook URL (Discord/Slack – optional)")
        submitted = st.form_submit_button("🔔 Create Alert", type="primary")
        if submitted and product_id and target_price > 0:
            result = manager.create_alert(
                product_id=product_id,
                target_price=target_price,
                email=email or None,
                webhook_url=webhook or None,
            )
            if "error" in result:
                st.error(result["error"])
            else:
                st.success(f"✅ Alert #{result['alert_id']} created!")

    st.divider()
    st.subheader("Active Alerts")
    alerts = manager.get_alerts()
    if not alerts:
        st.info("No active alerts. Create one above.")
    else:
        df = pd.DataFrame(alerts)
        st.dataframe(df, use_container_width=True)


def page_ai_chat():
    st.title("🤖 AI Shopping Assistant")
    st.caption("Powered by OpenAI GPT" if settings.openai_enabled else "⚠️ Basic mode – add OPENAI_API_KEY for full AI")

    if "messages" not in st.session_state:
        st.session_state.messages = []
        st.session_state.chat = get_chat_assistant()

    # Display history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask about products, deals, recommendations…"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                result = st.session_state.chat.chat(prompt)
                reply = result["reply"]
            st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})


# ──────────────────────────────── Router
pages = {
    "🔍 Search": page_search,
    "💰 Price Tracker": page_tracker,
    "🔥 Deals": page_deals,
    "📈 Trends": page_trends,
    "🔔 Alerts": page_alerts,
    "🤖 AI Chat": page_ai_chat,
}

pages[page]()
