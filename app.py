
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Electricity Bill Estimator",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ Household Electricity Consumption & Bill Estimator")

st.write(
    "Estimate your household electricity consumption "
    "and electricity bill based on appliance usage."
)

# Appliance database
appliances = {
    "LED Bulb": 9,
    "Tube Light": 40,
    "Ceiling Fan": 75,
    "Television": 100,
    "Refrigerator": 200,
    "Air Conditioner": 1500,
    "Washing Machine": 500,
    "Water Heater": 2000,
    "Laptop": 65,
    "Desktop Computer": 200,
    "Electric Iron": 1000,
    "Water Pump": 750,
    "Mixer Grinder": 500,
    "Electric Cooker": 1000
}

# Tamil Nadu domestic bill estimation
# Provisional tariff rates - verify before final use

def calculate_tn_domestic_bill(units):

    if units <= 500:
        free_units = 200

        bill = (
            min(max(units - 200, 0), 200) * 4.70
            + min(max(units - 400, 0), 100) * 6.30
        )

    else:
        free_units = 100

        bill = (
            min(max(units - 100, 0), 300) * 4.70
            + min(max(units - 400, 0), 100) * 6.30
            + min(max(units - 500, 0), 100) * 8.40
            + min(max(units - 600, 0), 200) * 9.45
            + min(max(units - 800, 0), 200) * 10.50
            + max(units - 1000, 0) * 11.55
        )

    return round(bill, 2), free_units


# Household appliance selection
st.subheader("🏠 Enter Your Household Appliances")


appliance_options = list(appliances.keys()) + ["Other (Custom Appliance)"]

appliance = st.selectbox(
    "Select Appliance",
    appliance_options
)

if appliance == "Other (Custom Appliance)":
    appliance = st.text_input("Enter Appliance Name")

    default_power = 100
else:
    default_power = appliances[appliance]


quantity = st.number_input(
    "Number of Appliances",
    min_value=1,
    value=1,
    step=1
)

hours = st.number_input(
    "Daily Usage (Hours)",
    min_value=0.0,
    max_value=24.0,
    value=1.0,
    step=0.5
)


power = st.number_input(
    "Power Rating (Watts)",
    min_value=1,
    value=default_power,
    step=1
)


# Store selected appliances
if "household" not in st.session_state:
    st.session_state.household = []

if st.button("Add Appliance"):

    st.session_state.household.append({
        "Appliance": appliance,
        "Quantity": quantity,
        "Power (W)": power,
        "Hours/Day": hours
    })

    st.success(f"{appliance} added successfully!")


# Display selected appliances
st.subheader("Selected Household Appliances")

if st.session_state.household:

    display_df = pd.DataFrame(st.session_state.household)
    st.dataframe(display_df, use_container_width=True)

    selected_index = st.selectbox(
        "Select Appliance",
        range(len(st.session_state.household)),
        format_func=lambda i: (
            f"{i + 1}. {st.session_state.household[i]['Appliance']}"
        )
    )

    selected = st.session_state.household[selected_index]

    # Edit Appliance
    st.subheader("✏️ Edit Appliance")

    with st.form("edit_appliance_form"):

        edit_name = st.text_input(
            "Appliance Name",
            value=selected["Appliance"],
            key=f"edit_name_{selected_index}_{selected['Appliance']}"
        )

        edit_quantity = st.number_input(
            "Quantity",
            min_value=1,
            value=int(selected["Quantity"]),
            step=1,
            key=f"edit_quantity_{selected_index}_{selected['Appliance']}"
        )

        edit_power = st.number_input(
            "Power Rating (Watts)",
            min_value=1,
            value=int(selected["Power (W)"]),
            step=1,
            key=f"edit_power_{selected_index}_{selected['Appliance']}"
        )

        edit_hours = st.number_input(
            "Daily Usage (Hours)",
            min_value=0.0,
            max_value=24.0,
            value=float(selected["Hours/Day"]),
            step=0.5,
            key=f"edit_hours_{selected_index}_{selected['Appliance']}"
        )

        update_button = st.form_submit_button("Update Appliance")

    if update_button:

        if edit_name.strip():

            st.session_state.household[selected_index] = {
                "Appliance": edit_name.strip(),
                "Quantity": edit_quantity,
                "Power (W)": edit_power,
                "Hours/Day": edit_hours
            }

            st.success("Appliance updated successfully!")
            st.rerun()

        else:
            st.warning("Please enter an appliance name.")

    # Remove Appliance
    if st.button("Remove Selected Appliance"):

        removed = st.session_state.household.pop(selected_index)

        st.success(f"{removed['Appliance']} removed successfully!")
        st.rerun()

else:

    st.info("No appliances added yet.")



# Calculate electricity consumption
st.subheader("📊 Electricity Consumption")

if st.button("Calculate Consumption"):

    if st.session_state.household:

        results = pd.DataFrame(st.session_state.household)

        # Daily consumption
        results["Daily Consumption (kWh)"] = (
            results["Power (W)"] *
            results["Quantity"] *
            results["Hours/Day"]
        ) / 1000

        # Monthly consumption
        results["Monthly Consumption (kWh)"] = (
            results["Daily Consumption (kWh)"] * 30
        )

        # Two-month consumption
        results["Two-Month Consumption (kWh)"] = (
            results["Daily Consumption (kWh)"] * 60
        )

        # Total consumption
        total_daily = results["Daily Consumption (kWh)"].sum()

        total_monthly = results["Monthly Consumption (kWh)"].sum()

        total_bimonthly = results["Two-Month Consumption (kWh)"].sum()

        # Appliance-wise results
        st.subheader("⚡ Appliance-wise Consumption")

        st.dataframe(results, use_container_width=True)

        # Appliance-wise consumption chart
        import plotly.express as px

        st.subheader("📊 Appliance-wise Consumption Chart")

        fig = px.bar(
                results,
                x="Appliance",
                y="Two-Month Consumption (kWh)",
                color="Appliance",
                title="Two-Month Electricity Consumption by Appliance",
                text_auto=".2f"
                )
        fig.update_layout(
            xaxis_title="Appliance",
            yaxis_title="Consumption (kWh)",
            showlegend=False
            )
        st.plotly_chart(fig, use_container_width=True)



        # Consumption summary
        st.subheader("📈 Total Electricity Consumption")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Daily Consumption",
            f"{total_daily:.2f} kWh"
        )

        col2.metric(
            "Monthly Consumption",
            f"{total_monthly:.2f} kWh"
        )

        col3.metric(
            "Two-Month Consumption",
            f"{total_bimonthly:.2f} kWh"
        )

        # Electricity bill estimation
        estimated_bill, free_units = calculate_tn_domestic_bill(
            total_bimonthly
        )

        st.subheader("💰 Estimated Electricity Bill")

        st.metric(
            "Estimated Two-Month Bill",
            f"₹{estimated_bill:,.2f}"
        )

        st.write(f"Estimated consumption: {total_bimonthly:.2f} units")

        st.caption(
            f"Provisional free-unit allowance used: {free_units} units. "
            "Tariff and subsidy rules must be verified against "
            "the current official Tamil Nadu domestic tariff."
        )

    else:

        st.warning("Please add appliances first.")

