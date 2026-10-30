"""
Formatting utilities and custom responsive CSS injection for PeopleHub HRMS.
Provides modern Figma-inspired design elements, responsive layout, and status badges.
"""
import streamlit as st
from datetime import datetime, date

def inject_custom_css():
    """Injects high quality modern SaaS styling matching Figma designs."""
    st.markdown("""
    <style>
        /* Import Inter font */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

        /* Clean typography without breaking Material Symbols icon fonts */
        html, body, .stApp {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        /* Explicitly protect Material Symbols / Material Icons webfonts */
        [data-testid*="Icon"], 
        [class*="material-symbols"], 
        [class*="material-icons"],
        button[data-testid="stTextInputPasswordVisibilityToggle"] span,
        [data-testid="stExpander"] span:first-child {
            font-family: 'Material Symbols Rounded', 'Material Icons', sans-serif !important;
        }

        /* App Background */
        .stApp {
            background-color: #f8fafc;
        }

        /* Top container padding */
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 2.5rem !important;
            padding-right: 2.5rem !important;
            max-width: 1350px;
        }

        /* Figma Modern Cards */
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            background-color: #ffffff;
            border-radius: 14px;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.04), 0 1px 2px -1px rgba(0, 0, 0, 0.04);
            padding: 1.25rem 1.5rem;
            transition: all 0.2s ease-in-out;
        }

        /* Metric Boxes matching Figma */
        [data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1rem 1.25rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            color: #64748b !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.85rem !important;
            font-weight: 700 !important;
            color: #0f172a !important;
            margin-top: 4px;
        }

        /* Modern Figma Buttons (excluding text input toggles) */
        div.stButton > button {
            border-radius: 10px;
            font-weight: 600;
            padding: 0.55rem 1.2rem;
            border: 1px solid #e2e8f0;
            background-color: #ffffff;
            color: #1e293b;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
            transition: all 0.15s ease-in-out;
        }
        div.stButton > button:hover {
            border-color: #cbd5e1;
            background-color: #f8fafc;
            color: #0f172a;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
            color: #ffffff !important;
            border: none !important;
            box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3) !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%) !important;
            box-shadow: 0 4px 10px rgba(37, 99, 235, 0.4) !important;
        }

        /* Reset and fix password visibility toggle button inside input */
        button[data-testid="stTextInputPasswordVisibilityToggle"],
        [data-baseweb="input"] button {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: #64748b !important;
            padding: 0 8px !important;
            margin: 0 !important;
            width: auto !important;
            min-width: auto !important;
        }

        /* Figma Status Badges */
        .badge {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            padding: 0.3rem 0.75rem;
            font-size: 0.75rem;
            font-weight: 600;
            border-radius: 9999px;
            letter-spacing: 0.03em;
        }
        .badge-success { background-color: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
        .badge-warning { background-color: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
        .badge-danger  { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
        .badge-info    { background-color: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; }
        .badge-purple  { background-color: #faf5ff; color: #6b21a8; border: 1px solid #e9d5ff; }
        .badge-gray    { background-color: #f8fafc; color: #475569; border: 1px solid #e2e8f0; }

        /* Clean Sidebar */
        [data-testid="stSidebar"] {
            background-color: #ffffff !important;
            border-right: 1px solid #e2e8f0;
        }

        /* Clean Input Boxes */
        div[data-baseweb="input"] {
            border-radius: 10px !important;
        }
    </style>
    """, unsafe_allow_html=True)

def render_badge(text: str, badge_type: str = "info") -> str:
    """Returns HTML for a status pill badge."""
    return f'<span class="badge badge-{badge_type}">{text}</span>'

def format_currency(amount: float) -> str:
    """Formats monetary amounts nicely."""
    return f"₹{amount:,.2f}"

def format_date(dt) -> str:
    """Formats date cleanly."""
    if not dt:
        return "N/A"
    if isinstance(dt, (datetime, date)):
        return dt.strftime("%b %d, %Y")
    return str(dt)
