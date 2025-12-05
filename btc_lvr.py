import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

st.title("BTC Loan Simulation App")
st.write("Model LVR, collateral, liquidation risk and net worth under different BTC paths.")

# --------------------------------------------------------------------
# Simulation Logic
# --------------------------------------------------------------------
def simulate_btc_loan(
    btc_prices,
    loan_amount,
    LVR_target,
    LVR_liquidation,
    interest_rate,
    btc_reserve_initial
):
    n = len(btc_prices)

    loan_balance = np.zeros(n)
    collateral_btc = np.zeros(n)
    net_worth = np.zeros(n)

    btc_reserve = btc_reserve_initial
    loan_balance[0] = loan_amount

    # Initial collateral
    collateral_btc[0] = loan_amount / (btc_prices[0] * LVR_target)

    liquidated = False

    for t in range(1, n):

        # Loan grows
        loan_balance[t] = loan_balance[t-1] * (1 + interest_rate/365)

        # Collateral stays unless topped-up
        collateral_btc[t] = collateral_btc[t-1]

        # Collateral value
        collateral_value = collateral_btc[t] * btc_prices[t]
        current_LVR = loan_balance[t] / collateral_value

        # ----------------------------------------------------
        # LIQUIDATION AT THRESHOLD
        # ----------------------------------------------------
        if current_LVR >= LVR_liquidation:
            liquidated = True
            collateral_btc[t] = 0
            loan_balance[t] = 0
            net_worth[t] = btc_reserve * btc_prices[t]  # You keep reserves
            break

        # ----------------------------------------------------
        # TOP-UP MECHANISM TO MAINTAIN TARGET LVR
        # ----------------------------------------------------
        if current_LVR > LVR_target:
            required_value = loan_balance[t] / LVR_target
            needed_btc = (required_value - collateral_value) / btc_prices[t]

            if needed_btc <= btc_reserve:
                # Use reserve to top up collateral
                btc_reserve -= needed_btc
                collateral_btc[t] += needed_btc
            else:
                # Not enough BTC → liquidation
                liquidated = True
                collateral_btc[t] = 0
                loan_balance[t] = 0
                net_worth[t] = btc_reserve * btc_prices[t]
                break

        # Net worth
        net_worth[t] = btc_reserve * btc_prices[t] + collateral_btc[t] * btc_prices[t] - loan_balance[t]

    if not liquidated:
        net_worth[-1] = btc_reserve * btc_prices[-1] + collateral_btc[-1] * btc_prices[-1] - loan_balance[-1]

    return loan_balance, collateral_btc, net_worth, liquidated


# --------------------------------------------------------------------
# Example Input Data
# --------------------------------------------------------------------
st.header("BTC Paths")

df = pd.read_csv("btc_simulated_paths.csv", index_col=0)
df.columns = ["moderate", "bearish", "bullish"]


st.line_chart(df)

saved_paths = df.values.T  # shape (3, T)

# --------------------------------------------------------------------
# User Inputs
# --------------------------------------------------------------------
st.header("Simulation Controls")

loan_amount = st.number_input("Loan Amount ($)", 10000, 1_000_000, 100000)
LVR_target = st.slider("Target LVR", 0.1, 0.9, 0.5, 0.01)
LVR_liquidation = st.slider("Liquidation LVR Threshold", 0.2, 1.0, 0.8, 0.01)
interest_rate = st.slider("Interest Rate (annual %)", 0.0, 30.0, 10.0) / 100
btc_reserve_initial = st.number_input("Initial BTC Reserve", 0.0, 100.0, 5.0, 0.1)

run_sim = st.button("Run Simulations")

# --------------------------------------------------------------------
# Simulation Outputs
# --------------------------------------------------------------------
if run_sim:

    for i, btc_prices in enumerate(saved_paths):
        loan_balance, collateral_btc, net_worth, liquidated = simulate_btc_loan(
            btc_prices=btc_prices,
            loan_amount=loan_amount,
            LVR_target=LVR_target,
            LVR_liquidation=LVR_liquidation,
            interest_rate=interest_rate,
            btc_reserve_initial=btc_reserve_initial
        )

        st.subheader(f"Scenario {i+1} - {df.columns[i]} — Liquidated: {liquidated}")

        # Plot
        fig, ax1 = plt.subplots(figsize=(10,5))

        ax1.plot(btc_prices, label="BTC Price")
        ax1.plot(collateral_btc * btc_prices, label="Collateral Value")
        ax1.plot(loan_balance, label="Loan Balance")
        ax1.plot(net_worth, label="Net Worth")

        ax1.legend()
        ax1.set_title(f"BTC Loan Performance — Scenario {df.columns[i]}")
        st.pyplot(fig)
