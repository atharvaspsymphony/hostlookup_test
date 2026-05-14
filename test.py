# app.py

import json
from pathlib import Path

import requests
import streamlit as st
import urllib3

# Disable SSL warnings when verify=False
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --------------------------------------------------
# Constants
# --------------------------------------------------
CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "hostlookup_url": "https://smartweb.jmfinancialservices.in:4000/hostlookup",
    "ssl_verify": False,
    "version": "interactive_1.0.1"
}


# --------------------------------------------------
# Config Functions
# --------------------------------------------------
def load_config():
    """Load config from config.json, or use defaults if file doesn't exist."""
    if Path(CONFIG_FILE).exists():
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()


def save_config(config):
    """Save config to config.json."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


# --------------------------------------------------
# API Functions
# --------------------------------------------------
def hostlookup(config):
    """
    Call HostLookup API and return:
    (connection_string, unique_key)
    """
    payload = {
        "accesspassword": "2021HostLookUpAccess",
        "version": config["version"]
    }

    headers = {
        "Content-Type": "application/json"
    }

    response = requests.post(
        config["hostlookup_url"],
        headers=headers,
        json=payload,
        verify=config["ssl_verify"],
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    return (
        data["result"]["connectionString"],
        data["result"]["uniqueKey"]
    )


def check_login(connection_url, unique_key, ssl_verify):
    """
    Validate uniqueKey using /user/session endpoint.

    Returns:
        str | None: Only returns messages that match the original print statements.
    """
    url = f"{connection_url}/user/session"

    payload = {
        "secretKey": "Yshu453@zk",
        "appKey": "73cb60b04cfe94080cb427",
        "uniqueKey": unique_key
    }

    headers = {
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            verify=ssl_verify,
            timeout=15
        )

        # Do not raise HTTP errors
        data = response.json()

        if (
            data.get("type") == "error"
            and data.get("description") == "Data Not found."
        ):
            return (
                f"Hostlookup running properly for url: {url} "
                f"with uniqueKey: {unique_key}"
            )

        elif (
            data.get("type") == "error"
            and data.get("description")
            == "Invalid uniqueKey provided by user"
        ):
            return "Hostlookup failed, restart the Main Hostlookup service"

        # Ignore all other responses
        return None

    except Exception:
        # Suppress all technical errors (400, timeout, SSL, etc.)
        return None


# --------------------------------------------------
# Streamlit App
# --------------------------------------------------
def main():
    st.set_page_config(
        page_title="HostLookup Tester",
        page_icon="🌐",
        layout="wide"
    )

    st.title("🌐 HostLookup Tester")
    st.write("Run HostLookup multiple times and validate returned unique keys.")

    # Load config
    config = load_config()

    # ----------------------------------------------
    # Sidebar Configuration
    # ----------------------------------------------
    st.sidebar.header("⚙️ Configuration")

    hostlookup_url = st.sidebar.text_input(
        "HostLookup URL",
        value=config.get("hostlookup_url", DEFAULT_CONFIG["hostlookup_url"])
    )

    version = st.sidebar.text_input(
        "Version",
        value=config.get("version", DEFAULT_CONFIG["version"])
    )

    ssl_verify = st.sidebar.checkbox(
        "Verify SSL Certificate",
        value=config.get("ssl_verify", DEFAULT_CONFIG["ssl_verify"])
    )

    if st.sidebar.button("💾 Save Configuration"):
        updated_config = {
            "hostlookup_url": hostlookup_url,
            "ssl_verify": ssl_verify,
            "version": version
        }
        save_config(updated_config)
        st.sidebar.success("Configuration saved successfully.")

    # Current config
    current_config = {
        "hostlookup_url": hostlookup_url,
        "ssl_verify": ssl_verify,
        "version": version
    }

    # ----------------------------------------------
    # Show Editable Config
    # ----------------------------------------------
    st.subheader("📄 Current Configuration")
    st.json(current_config)

    # ----------------------------------------------
    # Execution Settings
    # ----------------------------------------------
    st.subheader("▶️ Run Test")

    num_requests = st.number_input(
        "Number of HostLookup Requests",
        min_value=1,
        max_value=100,
        value=10,
        step=1
    )

    # ----------------------------------------------
    # Start Test
    # ----------------------------------------------
    if st.button("🚀 Start Test", type="primary"):
        ports = []

        progress_bar = st.progress(0)
        status_placeholder = st.empty()
        output_container = st.container()

        # Step 1: Run HostLookup multiple times
        try:
            for i in range(num_requests):
                status_placeholder.info(
                    f"Running HostLookup request {i + 1}/{num_requests}..."
                )

                connection_url, unique_key = hostlookup(current_config)
                ports.append((connection_url, unique_key))

                progress_bar.progress((i + 1) / num_requests)

        except Exception as e:
            st.error(f"HostLookup failed: {e}")
            return

        # Remove duplicates
        unique_ports = list(set(ports))

        status_placeholder.success(
            f"HostLookup completed. "
            f"Found {len(unique_ports)} unique connection(s)."
        )

        # Step 2: Validate each unique connection
        with output_container:
            st.subheader("📋 Results")

            any_output = False

            for connection_url, unique_key in unique_ports:
                message = check_login(
                    connection_url,
                    unique_key,
                    current_config["ssl_verify"]
                )

                # Show only the same messages as original print()
                if message:
                    any_output = True

                    if "running properly" in message:
                        st.success(message)
                    elif "failed" in message:
                        st.error(message)

            if not any_output:
                st.info("No matching output messages were returned.")

        st.balloons()


# --------------------------------------------------
# Entry Point
# --------------------------------------------------
if __name__ == "__main__":
    main()