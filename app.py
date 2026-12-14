
import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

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


# --------------------------------------------------
# SUPABASE CONNECTION
# --------------------------------------------------

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

except Exception:
    st.error(
        "Supabase connection settings are missing. "
        "Please check Streamlit Secrets."
    )
    st.stop()


# --------------------------------------------------
# SESSION MANAGEMENT
# --------------------------------------------------

def save_session(session):
    st.session_state["access_token"] = session.access_token
    st.session_state["refresh_token"] = session.refresh_token


def clear_session():
    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)


# Restore the user's authenticated session
user = None

if (
    "access_token" in st.session_state
    and "refresh_token" in st.session_state
):
    try:
        session_response = supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )

        if session_response.session:
            save_session(session_response.session)

        user_response = supabase.auth.get_user()
        user = user_response.user

    except Exception:
        clear_session()
        st.warning("Your session expired. Please log in again.")


# --------------------------------------------------
# LOGIN AND SIGNUP
# --------------------------------------------------

if user is None:

    st.subheader("🔐 User Authentication")

    login_tab, signup_tab = st.tabs(
        ["Login", "Create Account"]
    )

    with login_tab:

        with st.form("login_form"):

            login_email = st.text_input("Email Address")

            login_password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not login_email or not login_password:
                st.warning("Please enter your email and password.")

            else:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": login_email,
                        "password": login_password
                    })

                    if response.session:
                        save_session(response.session)
                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Login session could not be created.")

                except Exception as e:
                    st.error(f"Login failed: {e}")

    with signup_tab:

        with st.form("signup_form"):

            signup_email = st.text_input(
                "Email Address",
                key="signup_email"
            )

            signup_password = st.text_input(
                "Create Password",
                type="password",
                key="signup_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_button:

            if not signup_email or not signup_password:
                st.warning("Please enter your email and password.")

            elif len(signup_password) < 8:
                st.warning("Password must contain at least 8 characters.")

            elif signup_password != confirm_password:
                st.warning("Passwords do not match.")

            else:
                try:
                    response = supabase.auth.sign_up({
                        "email": signup_email,
                        "password": signup_password
                    })

                    if response.session:
                        save_session(response.session)
                        st.success("Account created successfully!")
                        st.rerun()

                    else:
                        st.success(
                            "Account created! Please check your email "
                            "and confirm your account. Then return here "
                            "and log in."
                        )

                except Exception as e:
                    st.error(f"Registration failed: {e}")

    st.stop()


# --------------------------------------------------
# AUTHENTICATED USER
# --------------------------------------------------

st.sidebar.success("Logged in successfully")

st.sidebar.write(f"**Email:** {user.email}")

if st.sidebar.button("Logout"):

    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    clear_session()
    st.rerun()


# --------------------------------------------------
# APPLIANCE DATABASE
# --------------------------------------------------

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


# --------------------------------------------------
# TAMIL NADU ELECTRICITY BILL ESTIMATION
# --------------------------------------------------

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


# --------------------------------------------------
# LOAD USER'S APPLIANCES FROM SUPABASE
# --------------------------------------------------

try:

    response = (
        supabase.table("household_appliances")
        .select("*")
        .order("created_at")
        .execute()
    )

    household = response.data

except Exception as e:

    st.error(f"Unable to load appliances: {e}")
    st.stop()


# --------------------------------------------------
# ADD APPLIANCE
# --------------------------------------------------

st.subheader("🏠 Enter Your Household Appliances")

appliance_options = (
    list(appliances.keys()) + ["Other (Custom Appliance)"]
)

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


if st.button("Add Appliance"):

    if not appliance.strip():

        st.warning("Please enter an appliance name.")

    else:

        try:

            supabase.table("household_appliances").insert({

                "user_id": user.id,
                "appliance": appliance.strip(),
                "quantity": int(quantity),
                "power_w": int(power),
                "hours_per_day": float(hours)

            }).execute()

            st.success(f"{appliance} added successfully!")
            st.rerun()

        except Exception as e:

            st.error(f"Unable to add appliance: {e}")


# --------------------------------------------------
# DISPLAY SELECTED APPLIANCES
# --------------------------------------------------

st.subheader("Selected Household Appliances")

if household:

    display_df = pd.DataFrame([
        {
            "Appliance": item["appliance"],
            "Quantity": item["quantity"],
            "Power (W)": item["power_w"],
            "Hours/Day": item["hours_per_day"]
        }
        for item in household
    ])

    st.dataframe(display_df, use_container_width=True)

    selected_index = st.selectbox(
        "Select Appliance to Edit or Remove",
        range(len(household)),
        format_func=lambda i: (
            f"{i + 1}. {household[i]['appliance']}"
        )
    )

    selected = household[selected_index]


    # --------------------------------------------------
    # EDIT APPLIANCE
    # --------------------------------------------------

    st.subheader("✏️ Edit Appliance")

    with st.form("edit_appliance_form"):

        edit_name = st.text_input(
            "Appliance Name",
            value=selected["appliance"],
            key=f"edit_name_{selected['id']}"
        )

        edit_quantity = st.number_input(
            "Quantity",
            min_value=1,
            value=int(selected["quantity"]),
            step=1,
            key=f"edit_quantity_{selected['id']}"
        )

        edit_power = st.number_input(
            "Power Rating (Watts)",
            min_value=1,
            value=int(selected["power_w"]),
            step=1,
            key=f"edit_power_{selected['id']}"
        )

        edit_hours = st.number_input(
            "Daily Usage (Hours)",
            min_value=0.0,
            max_value=24.0,
            value=float(selected["hours_per_day"]),
            step=0.5,
            key=f"edit_hours_{selected['id']}"
        )

        update_button = st.form_submit_button(
            "Update Appliance"
        )


    if update_button:

        if edit_name.strip():

            try:

                supabase.table("household_appliances").update({

                    "appliance": edit_name.strip(),
                    "quantity": int(edit_quantity),
                    "power_w": int(edit_power),
                    "hours_per_day": float(edit_hours)

                }).eq("id", selected["id"]).execute()

                st.success("Appliance updated successfully!")
                st.rerun()

            except Exception as e:

                st.error(f"Unable to update appliance: {e}")

        else:

            st.warning("Please enter an appliance name.")


    # --------------------------------------------------
    # DELETE APPLIANCE
    # --------------------------------------------------

    if st.button("Remove Selected Appliance"):

        try:

            supabase.table("household_appliances") \
                .delete() \
                .eq("id", selected["id"]) \
                .execute()

            st.success(
                f"{selected['appliance']} removed successfully!"
            )

            st.rerun()

        except Exception as e:

            st.error(f"Unable to remove appliance: {e}")


else:

    st.info("No appliances added yet.")


# --------------------------------------------------
# ELECTRICITY CONSUMPTION
# --------------------------------------------------

st.subheader("📊 Electricity Consumption")

if st.button("Calculate Consumption"):

    if household:

        results = pd.DataFrame([
            {
                "Appliance": item["appliance"],
                "Quantity": item["quantity"],
                "Power (W)": item["power_w"],
                "Hours/Day": item["hours_per_day"]
            }
            for item in household
        ])

        # Daily consumption
        results["Daily Consumption (kWh)"] = (
            results["Power (W)"]
            * results["Quantity"]
            * results["Hours/Day"]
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

        total_bimonthly = results[
            "Two-Month Consumption (kWh)"
        ].sum()


        # Appliance-wise results
        st.subheader("⚡ Appliance-wise Consumption")

        st.dataframe(
            results,
            use_container_width=True
        )


        # Appliance-wise chart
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

        st.plotly_chart(
            fig,
            use_container_width=True
        )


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

        st.write(
            f"Estimated consumption: {total_bimonthly:.2f} units"
        )

        st.caption(
            f"Provisional free-unit allowance used: {free_units} units. "
            "Tariff and subsidy rules must be verified against "
            "the current official Tamil Nadu domestic tariff."
        )

    else:

        st.warning("Please add appliances first.")
