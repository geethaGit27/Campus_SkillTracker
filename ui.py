
import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).parent

def apply_theme():
    css_path = BASE_DIR / "style.css"

    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )

def show_branding():
    logo_path = BASE_DIR / "assets" / "faceprep_logo.png"

    with st.sidebar:
        if logo_path.exists():
            st.image(str(logo_path), width=170)
        else:
            st.markdown(
                """
                <div style="padding:12px 0;">
                    <h2 style="color:white;margin-bottom:0;">
                        FACEPrep
                    </h2>
                    <p style="color:#BFDBFE;margin-top:3px;">
                        CAMPUS SKILLTRACK
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("---")
        st.caption("SDNB Vaishnav College for Women")
        st.caption("Skill Development & Placement Portal")
