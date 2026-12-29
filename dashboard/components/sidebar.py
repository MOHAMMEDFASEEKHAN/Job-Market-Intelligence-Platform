"""Shared sidebar for DB health status, ETL metadata, and global filters."""

from typing import Dict, List, Tuple

import streamlit as st

from analytics.market_analysis import get_filter_options, get_latest_etl_status
from database.connection import check_db_connection


def render_sidebar() -> Tuple[bool, Dict[str, List[str]]]:
    """Render sidebar connection status, ETL info, and global filters."""
    st.sidebar.title("Job Market Intelligence")
    st.sidebar.caption("India Entry-Level Analytics")

    is_connected, status_msg = check_db_connection()
    if is_connected:
        st.sidebar.success("PostgreSQL: Connected")
    else:
        st.sidebar.error("PostgreSQL: Disconnected")
        st.sidebar.caption(status_msg)
        return False, {"roles": [], "regions": [], "source_types": []}

    etl_status = get_latest_etl_status()
    with st.sidebar.expander("Dataset & ETL Status", expanded=True):
        if etl_status:
            st.write(f"**Source:** {etl_status.get('source_name')}")
            st.write(f"**Type:** `{etl_status.get('source_type')}`")
            st.write(f"**License:** {etl_status.get('license_name') or 'Unspecified'}")
            st.write(f"**Last Run:** {str(etl_status.get('started_at'))[:19]}")
            st.write(f"**Inserted:** {etl_status.get('records_inserted', 0)}")
        else:
            st.info("No ETL runs recorded yet. Run `python -m etl.pipeline` to load data.")

    options = get_filter_options()
    st.sidebar.subheader("Global Filters")
    selected_roles = st.sidebar.multiselect(
        "Target Roles",
        options=options["roles"],
        default=[],
        help="Leave empty to include all target roles.",
    )
    selected_regions = st.sidebar.multiselect(
        "Target Locations",
        options=options["regions"],
        default=[],
        help="Leave empty to include all Indian regions.",
    )
    selected_sources = st.sidebar.multiselect(
        "Data Source Type",
        options=options["source_types"],
        default=[],
        help="Distinguish historical datasets from live APIs.",
    )

    return True, {
        "roles": selected_roles,
        "regions": selected_regions,
        "source_types": selected_sources,
    }
