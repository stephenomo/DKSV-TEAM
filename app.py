# app.py
"""Streamlit app with improved authentication layout"""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# Import from modules
from config import EXPECTED_PER_MEMBER
from auth import (
    setup_authentication, 
    register_user_ui, 
    load_users_from_db,
    get_user_count,
    get_all_users,
    get_user_role
)
from database import (
    init_db, get_all_contributions, add_contribution, delete_entry, 
    import_contributions_from_excel, export_contributions_to_excel,
    create_special_project, get_all_special_projects, get_special_project_contributions,
    add_special_project_contribution, delete_special_project, delete_special_project_contribution,
    update_project_status, add_project_income, get_project_income, delete_project_income,
    get_project_financial_summary
)

# ==================== PAGE CONFIG ====================
st.set_page_config(page_title="💰 Group Contribution Tracker", layout="wide")

# ==================== AUTHENTICATION SETUP ====================
# Setup authentication (store in session state)
if 'authenticator' not in st.session_state:
    st.session_state.authenticator, st.session_state.users = setup_authentication()

authenticator = st.session_state.authenticator

# Get authentication status
authentication_status = st.session_state.get("authentication_status")
username = st.session_state.get("username")
name = st.session_state.get("name")


# ==================== HEADER WITH AUTHENTICATION ====================
if authentication_status:
    # Logged in user - show account info and logout
    header_col1, header_col2 = st.columns([8, 1])
    
    with header_col1:
        st.title("💰 DKSV TEAM")
        st.markdown("""
            <p style='font-size: 1.2em; color: #4CAF50; font-weight: 500; margin-top: -10px;'>
                🤝 <i>Together We Grow, Together We Prosper</i> ✨
            </p>
        """, unsafe_allow_html=True)
    
    with header_col2:
        st.write("")  # Spacing
        with st.popover("⚙️"):
            user_role = get_user_role(username)
            if user_role is None:
                user_role = "viewer"
            
            st.write("### Account Info")
            st.write(f"**Name:** {name}")
            st.write(f"**Username:** {username}")
            st.write(f"**Role:** {user_role.upper()}")
            st.divider()
            authenticator.logout("🚪 Logout", "main")
    
    st.divider()

else:
    # Not logged in - show authentication options
    header_col1, header_col2 = st.columns([8, 1])
    
    with header_col1:
        st.title("💰 DKSV TEAM")
        st.markdown("""
            <p style='font-size: 1.2em; color: #2196F3; font-weight: 500; margin-top: -10px;'>
                🌟 <i>One Team, One Vision, Stronger Together</i> 💪
            </p>
        """, unsafe_allow_html=True)
    
    with header_col2:
        st.write("")  # Spacing
        with st.popover("👤 Login"):
            # Login form
            st.write("### 🔐 Login")
            authenticator.login(location="main")
            
            if authentication_status is False:
                st.error("❌ Incorrect username or password")
            elif authentication_status is None:
                st.info("👆 Please enter your credentials")
            
            st.divider()
            
            # Registration popover button
            with st.popover("🆕 Register New User"):
                st.write("### Create New Account")
                register_user_ui()
            
            st.divider()
            
            # Password reset popover button
            with st.popover("🔄 Reset Password"):
                st.write("### Reset Your Password")
                st.caption("⚠️ Email functionality is not configured")
                
                reset_username = st.text_input("Enter your username", key="reset_username_input")
                
                if st.button("🔄 Request Password Reset", use_container_width=True):
                    if reset_username:
                        import sqlite3
                        
                        # Check if username exists
                        conn = sqlite3.connect("users.db")
                        cursor = conn.cursor()
                        cursor.execute("SELECT username, name FROM users WHERE username = ?", (reset_username,))
                        user = cursor.fetchone()
                        conn.close()
                        
                        if user:
                            st.success("✅ Reset request submitted!")
                            st.warning("📧 **Email is NOT configured**")
                            st.info(f"""
                            **Please contact your administrator:**
                            
                            - Username: `{user[0]}`
                            - Name: `{user[1]}`
                            
                            The admin can reset your password manually.
                            """)
                        else:
                            st.error("❌ Username not found")
                    else:
                        st.error("Please enter your username")
    
    st.divider()
    st.stop()


# ==================== MAIN APP (ONLY SHOWN AFTER LOGIN) ====================
init_db()

# Get user role
user_role = get_user_role(username)
if user_role is None:
    user_role = "viewer"

# Add navigation tabs
main_tab, projects_tab = st.tabs(["📊 Regular Monthly Contributions", "🎯 Special Projects"])

# Get all contributions
df = get_all_contributions()

# ==================== ADMIN SIDEBAR CONTROLS ====================
if user_role == "admin":
    with st.sidebar:
        st.header("🛠️ Admin Controls")
        
        # Database Management Section
        with st.expander("🗑️ Database Management", expanded=False):
            st.warning("⚠️ **DANGER ZONE** - These actions cannot be undone!")
            
            # Database Info
            with st.expander("ℹ️ View Database Info", expanded=False):
                try:
                    import sqlite3
                    
                    # Check contributions database
                    st.write("**Contributions Database:**")
                    conn = sqlite3.connect("contributions.db")
                    cursor = conn.cursor()
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    st.write("Tables:", [t[0] for t in tables])
                    
                    # Count records in each table
                    for table in tables:
                        try:
                            cursor.execute(f'SELECT COUNT(*) FROM "{table[0]}"')
                            count = cursor.fetchone()[0]
                            st.write(f"  - {table[0]}: {count} records")
                        except:
                            pass
                    conn.close()
                    
                    # Check users database
                    st.write("**Users Database:**")
                    conn = sqlite3.connect("users.db")
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM users")
                    user_count = cursor.fetchone()[0]
                    st.write(f"Total users: {user_count}")
                    conn.close()
                except Exception as e:
                    st.error(f"Error: {e}")
            
            st.divider()
            
            # Clear All Users
            st.write("### Clear All Users")
            st.caption("⚠️ This will delete ALL users except you")
            if st.button("🗑️ Clear All Users (Keep Me)", use_container_width=True, type="secondary"):
                try:
                    import sqlite3
                    conn = sqlite3.connect("users.db")
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM users WHERE username != ?", (username,))
                    deleted_count = cursor.rowcount
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Deleted {deleted_count} users")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed: {e}")
            
            st.divider()
            
            # Clear All Contributions
            st.write("### Clear All Contributions")
            st.caption("⚠️ This will delete ALL monthly contributions")
            if st.button("🗑️ Clear All Contributions", use_container_width=True, type="secondary"):
                try:
                    import sqlite3
                    conn = sqlite3.connect("contributions.db")
                    cursor = conn.cursor()
                    
                    # First, check what tables exist
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    
                    deleted_count = 0
                    # Try to delete from the contributions table (handle different possible names)
                    for table_name in ['contributions', 'monthly_contributions', '"Monthly Contributions"']:
                        try:
                            cursor.execute(f"DELETE FROM {table_name}")
                            deleted_count += cursor.rowcount
                        except:
                            pass  # Table doesn't exist or different name
                    
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Deleted {deleted_count} contributions")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed: {e}")
                    st.info("Try checking your database.py file for the correct table name")
            
            st.divider()
            
            # Clear All Projects
            st.write("### Clear All Special Projects")
            st.caption("⚠️ This will delete ALL projects and their data")
            if st.button("🗑️ Clear All Projects", use_container_width=True, type="secondary"):
                try:
                    import sqlite3
                    conn = sqlite3.connect("contributions.db")
                    cursor = conn.cursor()
                    
                    # Delete related data first
                    cursor.execute("DELETE FROM special_project_contributions")
                    contrib_deleted = cursor.rowcount
                    cursor.execute("DELETE FROM project_income")
                    income_deleted = cursor.rowcount
                    cursor.execute("DELETE FROM special_projects")
                    projects_deleted = cursor.rowcount
                    
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Deleted {projects_deleted} projects, {contrib_deleted} contributions, {income_deleted} income entries")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Failed: {e}")
            
            st.divider()
            
            # Nuclear Option - Clear Everything
            st.write("### ☢️ CLEAR EVERYTHING")
            st.caption("⚠️ Reset entire database (keeps only you as admin)")
            
            confirm_text = st.text_input(
                "Type 'DELETE ALL' to confirm:",
                key="confirm_delete_all"
            )
            
            if st.button("☢️ RESET ENTIRE DATABASE", use_container_width=True, type="primary"):
                if confirm_text == "DELETE ALL":
                    try:
                        import sqlite3
                        
                        # Clear users (keep current admin)
                        conn = sqlite3.connect("users.db")
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM users WHERE username != ?", (username,))
                        users_deleted = cursor.rowcount
                        conn.commit()
                        conn.close()
                        
                        # Clear contributions
                        conn = sqlite3.connect("contributions.db")
                        cursor = conn.cursor()
                        
                        contrib_deleted = 0
                        # Try different possible table names
                        for table_name in ['contributions', 'monthly_contributions', '"Monthly Contributions"']:
                            try:
                                cursor.execute(f"DELETE FROM {table_name}")
                                contrib_deleted += cursor.rowcount
                            except:
                                pass
                        
                        # Clear projects and related data
                        cursor.execute("DELETE FROM special_project_contributions")
                        proj_contrib_deleted = cursor.rowcount
                        cursor.execute("DELETE FROM project_income")
                        income_deleted = cursor.rowcount
                        cursor.execute("DELETE FROM special_projects")
                        projects_deleted = cursor.rowcount
                        
                        conn.commit()
                        conn.close()
                        
                        st.success(f"""
                        ✅ Database Reset Complete!
                        
                        - Users: {users_deleted} deleted
                        - Contributions: {contrib_deleted} deleted
                        - Projects: {projects_deleted} deleted
                        - Project Contributions: {proj_contrib_deleted} deleted
                        - Income Entries: {income_deleted} deleted
                        
                        Your admin account was preserved.
                        """)
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Reset failed: {e}")
                else:
                    st.error("❌ Please type 'DELETE ALL' to confirm")
        
        st.divider()
        
        # Password Reset Section
        with st.expander("🔑 Reset User Password", expanded=False):
            st.write("**Reset any user's password**")
            
            # Get all users
            import sqlite3
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("SELECT username, name FROM users ORDER BY username")
            all_users = cursor.fetchall()
            conn.close()
            
            if all_users:
                user_to_reset = st.selectbox(
                    "Select user:",
                    options=[u[0] for u in all_users],
                    format_func=lambda x: f"{x} ({dict(all_users)[x]})"
                )
                
                new_password = st.text_input("New password", type="password", key="admin_reset_pw")
                confirm_password = st.text_input("Confirm password", type="password", key="admin_confirm_pw")
                
                if st.button("🔄 Reset Password", use_container_width=True):
                    if new_password and confirm_password:
                        if new_password == confirm_password:
                            if len(new_password) >= 6:
                                try:
                                    # Update password in database
                                    import bcrypt
                                    hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
                                    
                                    conn = sqlite3.connect("users.db")
                                    cursor = conn.cursor()
                                    cursor.execute("UPDATE users SET password = ? WHERE username = ?", 
                                                 (hashed.decode('utf-8'), user_to_reset))
                                    conn.commit()
                                    conn.close()
                                    
                                    st.success(f"✅ Password reset for {user_to_reset}")
                                    st.info("User can now login with the new password")
                                except Exception as e:
                                    st.error(f"❌ Reset failed: {e}")
                            else:
                                st.error("Password must be at least 6 characters")
                        else:
                            st.error("Passwords don't match")
                    else:
                        st.error("Please fill all fields")
            else:
                st.info("No users found")
        
        st.divider()
        
        # Excel Import/Export
        st.subheader("📁 Excel Import/Export")
        
        # Export to Excel
        if st.button("📥 Download All Data", use_container_width=True):
            try:
                excel_data = export_contributions_to_excel()
                st.download_button(
                    label="💾 Download Excel File",
                    data=excel_data,
                    file_name=f"contributions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"❌ Export failed: {e}")
        
        # Import from Excel
        uploaded_file = st.file_uploader(
            "📤 Import Excel File",
            type=['xlsx', 'xls'],
            help="Excel must have columns: member, amount, month"
        )
        
        if uploaded_file is not None:
            if st.button("📤 Import Data", use_container_width=True):
                success_count, errors = import_contributions_from_excel(uploaded_file)
                
                if success_count > 0:
                    st.success(f"✅ Imported {success_count} contributions!")
                    if errors:
                        st.warning(f"⚠️ {len(errors)} errors occurred")
                        with st.expander("View errors"):
                            for error in errors:
                                st.write(f"- {error}")
                    st.rerun()
                else:
                    st.error("❌ Import failed")
                    for error in errors:
                        st.error(error)
        
        st.divider()
        
        # Add contribution
        st.subheader("➕ Add Contribution")
        with st.form("add_contribution_form"):
            member_name = st.text_input("Member Name*")
            amount = st.number_input("Amount*", min_value=0.0, format="%.2f")
            month = st.text_input("Month* (e.g., January 2025)")
            submit = st.form_submit_button("➕ Add", use_container_width=True)
            
            if submit:
                if not member_name or not month or amount <= 0:
                    st.error("Please fill all fields")
                else:
                    add_contribution(member_name, amount, month)
                    st.success(f"✅ Added ${amount:.2f}")
                    st.rerun()
        
        st.divider()
        
        # Delete entry
        st.subheader("🗑️ Delete Entry")
        
        if not df.empty:
            df_display = df.copy()
            df_display['display'] = df_display.apply(
                lambda row: f"{row['member']} | {row['month']} | ${row['amount']:.2f}", 
                axis=1
            )
            
            selected_display = st.selectbox(
                "Select entry:",
                options=df_display['display'].tolist()
            )
            
            if selected_display:
                selected_row = df_display[df_display['display'] == selected_display].iloc[0]
                
                if st.button("❌ Delete", use_container_width=True, type="primary"):
                    delete_entry(selected_row['id'])
                    st.success("✅ Deleted!")
                    st.rerun()
        else:
            st.info("No entries to delete")

else:
    # Viewer sidebar
    with st.sidebar:
        st.info("📖 **Viewer Mode**\n\nYou can view all data. Contact admin for changes.")


# ==================== DASHBOARD ====================
with main_tab:
    st.header("📊 All Contributions")
    
    if df.empty:
        st.info("No contributions recorded yet!")
    else:
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("💰 Total Collected", f"${df['amount'].sum():,.2f}")
        with col2:
            st.metric("👥 Contributors", df["member"].nunique())
        with col3:
            st.metric("📝 Entries", len(df))
        
        st.divider()
        
        # Main data view
        col_left, col_right = st.columns([2, 1])
        
        with col_left:
            st.subheader("Recent Contributions")
            st.dataframe(df.sort_values("date", ascending=False), use_container_width=True)
        
        with col_right:
            st.subheader("By Member")
            by_member = df.groupby("member", as_index=False)["amount"].sum()
            by_member = by_member.sort_values("amount", ascending=False)
            st.dataframe(by_member, use_container_width=True)
            
            st.divider()
            st.write(f"**Expected per member:** ${EXPECTED_PER_MEMBER:.2f}")
            
            # Show who's below expected
            defaulters = by_member[by_member["amount"] < EXPECTED_PER_MEMBER]
            if defaulters.empty:
                st.success("✅ Everyone met expectations!")
            else:
                st.warning("⚠️ Below expected amount:")
                for _, row in defaulters.iterrows():
                    remaining = EXPECTED_PER_MEMBER - row["amount"]
                    st.write(f"- {row['member']}: ${remaining:.2f} short")
        
        # Charts
        st.divider()
        st.subheader("📈 Visualizations")
        
        chart_tab1, chart_tab2 = st.tabs(["📊 By Member", "📅 Over Time"])
        
        with chart_tab1:
            fig1 = px.bar(
                by_member, 
                x="member", 
                y="amount", 
                title="Total Contributed per Member",
                color="amount",
                color_continuous_scale="Blues"
            )
            st.plotly_chart(fig1, use_container_width=True)
        
        with chart_tab2:
            df_time = df.copy()
            df_time["date_parsed"] = pd.to_datetime(df_time["date"], errors="coerce")
            df_time = df_time.sort_values("date_parsed")
            
            if not df_time["date_parsed"].isna().all():
                df_daily = df_time.groupby(
                    df_time["date_parsed"].dt.date
                )["amount"].sum().reset_index(name="daily_total")
                
                fig2 = px.line(
                    df_daily, 
                    x="date_parsed", 
                    y="daily_total", 
                    title="Contributions Over Time",
                    markers=True
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No date information available")


# ==================== SPECIAL PROJECTS TAB ====================
with projects_tab:
    st.header("🎯 Special Projects")
    
    # Admin: Create new project
    if user_role == "admin":
        with st.expander("➕ Create New Special Project", expanded=False):
            with st.form("create_project_form"):
                proj_name = st.text_input("Project Name*", max_chars=100)
                proj_desc = st.text_area("Description", height=100)
                
                col1, col2 = st.columns(2)
                with col1:
                    proj_target = st.number_input("Target Amount*", min_value=0.0, format="%.2f")
                with col2:
                    proj_deadline = st.date_input("Deadline (Optional)")
                
                proj_doc = st.file_uploader(
                    "Upload Document (Optional)",
                    type=['pdf', 'docx', 'doc'],
                    help="Upload project proposal or details"
                )
                
                if st.form_submit_button("🚀 Create Project", use_container_width=True):
                    if not proj_name or proj_target <= 0:
                        st.error("Please provide project name and target amount")
                    else:
                        deadline_str = proj_deadline.isoformat() if proj_deadline else None
                        project_id = create_special_project(proj_name, proj_desc, proj_target, deadline_str, proj_doc)
                        if project_id:
                            st.success(f"✅ Project '{proj_name}' created!")
                            st.rerun()
                        else:
                            st.error("Failed to create project")
    
    # Get all projects
    projects_df = get_all_special_projects()
    
    if projects_df.empty:
        st.info("No special projects yet. Contact admin to create one.")
    else:
        # Display each project
        for _, project in projects_df.iterrows():
            with st.container():
                st.divider()
                
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    status_emoji = "✅" if project['status'] == 'completed' else "🔄" if project['status'] == 'active' else "❌"
                    st.subheader(f"{status_emoji} {project['project_name']}")
                    if project['description']:
                        st.write(project['description'])
                    
                    # Show deadline
                    if project['deadline']:
                        from datetime import datetime, date
                        try:
                            deadline_date = datetime.fromisoformat(project['deadline']).date()
                            days_left = (deadline_date - date.today()).days
                            
                            if days_left < 0:
                                st.error(f"⏰ Deadline passed ({abs(days_left)} days ago)")
                            elif days_left == 0:
                                st.warning(f"⏰ Deadline is TODAY")
                            elif days_left <= 7:
                                st.warning(f"⏰ {days_left} days left")
                            else:
                                st.info(f"📅 {days_left} days left")
                        except:
                            pass
                
                with col2:
                    st.metric("🎯 Target", f"${project['target_amount']:,.2f}")
                    st.caption(f"Status: {project['status'].upper()}")
                
                # Financial summary
                financial_summary = get_project_financial_summary(project['id'])
                total_funds = financial_summary['total']
                progress = (total_funds / project['target_amount'] * 100) if project['target_amount'] > 0 else 0
                
                st.progress(min(progress / 100, 1.0))
                
                fin_col1, fin_col2, fin_col3 = st.columns(3)
                with fin_col1:
                    st.metric("💰 Contributions", f"${financial_summary['contributions']:,.2f}")
                with fin_col2:
                    st.metric("📈 Income", f"${financial_summary['income']:,.2f}")
                with fin_col3:
                    st.metric("💵 Total", f"${total_funds:,.2f}")
                
                st.caption(f"Progress: ${total_funds:,.2f} / ${project['target_amount']:,.2f} ({progress:.1f}%)")
                
                # Document download
                if project['document_path'] and project['document_name']:
                    import os
                    if os.path.exists(project['document_path']):
                        with open(project['document_path'], 'rb') as f:
                            st.download_button(
                                label=f"📄 {project['document_name']}",
                                data=f.read(),
                                file_name=project['document_name'],
                                mime="application/octet-stream"
                            )
                
                # Contributions and Income tabs
                contrib_tab, income_tab = st.tabs(["💰 Contributions", "📈 Income"])
                
                with contrib_tab:
                    if user_role == "admin":
                        with st.form(f"contrib_{project['id']}"):
                            admin_member = st.text_input("Member Name*")
                            admin_amount = st.number_input("Amount*", min_value=0.0)
                            if st.form_submit_button("➕ Add", use_container_width=True):
                                if admin_member and admin_amount > 0:
                                    add_special_project_contribution(project['id'], admin_member, admin_amount)
                                    st.success(f"✅ Added ${admin_amount:.2f}")
                                    st.rerun()
                    else:
                        st.info("Contact admin to add your contribution")
                    
                    proj_contributions = get_special_project_contributions(project['id'])
                    if not proj_contributions.empty:
                        st.dataframe(proj_contributions, use_container_width=True)
                        
                        if user_role == "admin":
                            contrib_to_delete = st.selectbox(
                                "Delete:",
                                options=proj_contributions['id'].tolist(),
                                format_func=lambda x: f"{proj_contributions[proj_contributions['id']==x].iloc[0]['member']} - ${proj_contributions[proj_contributions['id']==x].iloc[0]['amount']:.2f}",
                                key=f"del_c_{project['id']}"
                            )
                            if st.button("🗑️ Delete", key=f"del_cb_{project['id']}"):
                                if delete_special_project_contribution(contrib_to_delete):
                                    st.success("Deleted!")
                                    st.rerun()
                    else:
                        st.info("No contributions yet")
                
                with income_tab:
                    if user_role == "admin":
                        with st.form(f"income_{project['id']}"):
                            income_source = st.text_input("Source*")
                            income_amount = st.number_input("Amount*", min_value=0.0)
                            income_desc = st.text_area("Description")
                            
                            if st.form_submit_button("➕ Add Income", use_container_width=True):
                                if income_source and income_amount > 0:
                                    if add_project_income(project['id'], income_source, income_amount, income_desc):
                                        st.success(f"✅ Added ${income_amount:.2f}")
                                        st.rerun()
                    
                    proj_income = get_project_income(project['id'])
                    if not proj_income.empty:
                        st.dataframe(proj_income, use_container_width=True)
                        
                        if user_role == "admin":
                            income_to_delete = st.selectbox(
                                "Delete income:",
                                options=proj_income['id'].tolist(),
                                format_func=lambda x: f"{proj_income[proj_income['id']==x].iloc[0]['income_source']} - ${proj_income[proj_income['id']==x].iloc[0]['amount']:.2f}",
                                key=f"del_i_{project['id']}"
                            )
                            if st.button("🗑️ Delete Income", key=f"del_ib_{project['id']}"):
                                if delete_project_income(income_to_delete):
                                    st.success("Deleted!")
                                    st.rerun()
                    else:
                        st.info("No income recorded yet")
                
                # Admin project controls
                if user_role == "admin":
                    st.divider()
                    admin_col1, admin_col2 = st.columns(2)
                    
                    with admin_col1:
                        new_status = st.selectbox(
                            "Update Status",
                            ["active", "completed", "cancelled"],
                            index=["active", "completed", "cancelled"].index(project['status']),
                            key=f"stat_{project['id']}"
                        )
                        if st.button("Update", key=f"upd_{project['id']}"):
                            if update_project_status(project['id'], new_status):
                                st.success("Updated!")
                                st.rerun()
                    
                    with admin_col2:
                        if st.button("🗑️ Delete Project", key=f"del_p_{project['id']}", type="secondary"):
                            if delete_special_project(project['id']):
                                st.success("Deleted!")
                                st.rerun()