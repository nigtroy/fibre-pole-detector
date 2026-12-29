import streamlit as st


def show_about():
    st.sidebar.title("Team")
    st.sidebar.info(
        "EDSA Team 14: "
        "[GitHub](https://github.com/tomiwa101/STREET-VIEW-FIBRE-POLE-DECTECTOR.git)"
    )
    st.sidebar.title("Members")
    st.sidebar.markdown(
        """
        1. [Samuel Nignamon Gyimah](https://github.com/nigtroy)
        2. [Tomiwa Famutimi](https://github.com/tomiwa101)
        3. [Tochukwu Okafor](https://github.com/tokstochi)
        4. [Anthony Ilozor](https://github.com/equitycute)
        5. [Stephen Quimpo](https://github.com/StephenGQuimpo)
        """
    )
