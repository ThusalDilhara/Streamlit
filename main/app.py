import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="NextGen Cricket",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS ---
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #ff4b4b;
    }
    .big-name {
        font-size: 28px;
        font-weight: bold;
        color: #0e1117;
    }
    .role-badge {
        background-color: #dbeafe;
        color: #1e40af;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# --- LOAD DATA ---
@st.cache_data
def load_data():
    results = pd.read_csv('shadow_results.csv')
    intl = pd.read_csv('international_stats.csv')
    dom = pd.read_csv('domestic_stats.csv')
    return results, intl, dom

try:
    results_df, intl_df, dom_df = load_data()
except FileNotFoundError:
    st.error("❌ Data files not found!")
    st.stop()

# --- HELPER FUNCTIONS ---
def get_radar_chart(p1_name, p2_name, p1_stats, p2_stats, title="Style Comparison"):
    features = ['Ave', 'SR', 'Boundary%', 'Hard_Hitting_Index', 'Consistency']
    
    # Check if inputs are series or row dictionaries
    def get_val(source, key):
        return source[key] if key in source else 0

    max_vals = [max(get_val(p1_stats, f), get_val(p2_stats, f)) * 1.1 for f in features]
    
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=[get_val(p1_stats, f) for f in features],
        theta=features,
        fill='toself',
        name=p1_name,
        line_color='#0068C9',
        opacity=0.6
    ))
    fig.add_trace(go.Scatterpolar(
        r=[get_val(p2_stats, f) for f in features],
        theta=features,
        fill='toself',
        name=p2_name,
        line_color='#FF4B4B',
        opacity=0.6
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, max(max_vals)])),
        title=title,
        height=400,
        margin=dict(t=30, b=20, l=40, r=40)
    )
    return fig

# ==============================================================================
# NAVIGATION SYSTEM
# ==============================================================================
st.sidebar.title("Cricket Analytics Engine")
app_mode = st.sidebar.radio(
    "Select Module:",
    ["Shadow Finder", "Development Pathways", "Team Composition Analysis"]
)
st.sidebar.markdown("---")

# ==============================================================================
# MODE 1: SHADOW FINDER (Term: Player Category)
# ==============================================================================
if app_mode == "Shadow Finder":
   
    
    # 1. Selection
    sorted_players = sorted(results_df['International_Player'].unique())
    selected_player = st.sidebar.selectbox("Select International Star:", sorted_players)

    st.title(f"International Shadow Finder: {selected_player}")
    st.markdown("### Top 3 Domestic Matches based on Stylistic Similarity")
    
    # 2. Logic
    player_matches = results_df[results_df['International_Player'] == selected_player]
    intl_stats = intl_df[intl_df['Player'] == selected_player].iloc[0]
    
    # 3. Header Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("International Average", round(intl_stats['Ave'], 2))
    col2.metric("International SR", round(intl_stats['SR'], 2))
    col3.metric("Boundary %", round(intl_stats['Boundary%'], 1))
    
    # --- Player Category ---
    col4.metric("Player Category", f"{intl_stats['Cluster_ID']}") 
    
    st.markdown("---")
    
    # 4. Shadow Tabs
    tab1, tab2, tab3 = st.tabs(["🥇 Best Match", "🥈 Second Option", "🥉 Third Option"])
    tabs = [tab1, tab2, tab3]
    
    for i, tab in enumerate(tabs):
        with tab:
            if i < len(player_matches):
                match_row = player_matches.iloc[i]
                shadow_name = match_row['Domestic_Shadow']
                dom_stats = dom_df[dom_df['Player'] == shadow_name].iloc[0]
                
                c1, c2 = st.columns([1, 1.5])
                
                with c1:
                    st.markdown(f"<div class='shadow-name'>{shadow_name}</div>", unsafe_allow_html=True)
                    st.caption(f"Similarity Score: {match_row['Similarity_Score']} (Lower is better)")
                    
                    st.markdown("#### Key Stats Comparison")
                    comp_data = {
                        'Stat': ['Average', 'Strike Rate', 'Boundary %', 'Hard Hitting Idx'],
                        f'{selected_player}': [
                            round(intl_stats['Ave'], 2), 
                            round(intl_stats['SR'], 2),
                            round(intl_stats['Boundary%'], 1),
                            round(intl_stats['Hard_Hitting_Index'], 1)
                        ],
                        f'{shadow_name}': [
                            round(dom_stats['Ave'], 2), 
                            round(dom_stats['SR'], 2),
                            round(dom_stats['Boundary%'], 1),
                            round(dom_stats['Hard_Hitting_Index'], 1)
                        ]
                    }
                    st.dataframe(pd.DataFrame(comp_data), hide_index=True)
                    
                    # --- CHANGED HERE: Updated Success/Warning Messages ---
                    if match_row['Same_Archetype'] == 'Yes':
                        st.success(f"✅ Exact Category Match (Both in Group {match_row['International_Archetype']})")
                    else:
                        st.warning(f"⚠️ Category Variation (Intl Group: {match_row['International_Archetype']} vs Dom: {match_row['Domestic_Archetype']})")

                with c2:
                    fig = get_radar_chart(selected_player, shadow_name, intl_stats, dom_stats)
                    st.plotly_chart(fig, use_container_width=True)

    # 5. Global Scatter Plot
    st.markdown("---")
    st.subheader("Global Player Landscape")
    st.markdown("Where does the selected player sit compared to the domestic pool?")

    fig_scatter = px.scatter(
        dom_df, x='SR', y='Ave', color='Cluster_ID', 
        title="Strike Rate vs Average (Domestic Pool)",
        labels={'SR': 'Strike Rate', 'Ave': 'Batting Average'},
        color_continuous_scale='Viridis',
        opacity=0.3
    )

    fig_scatter.add_trace(go.Scatter(
        x=[intl_stats['SR']], y=[intl_stats['Ave']],
        mode='markers+text',
        marker=dict(color='red', size=15, symbol='star'),
        name=selected_player,
        text=[selected_player],
        textposition="top center"
    ))

    shadow_1_name = player_matches.iloc[0]['Domestic_Shadow']
    shadow_1_stats = dom_df[dom_df['Player'] == shadow_1_name].iloc[0]

    fig_scatter.add_trace(go.Scatter(
        x=[shadow_1_stats['SR']], y=[shadow_1_stats['Ave']],
        mode='markers+text',
        marker=dict(color='blue', size=12, symbol='circle'),
        name=shadow_1_name,
        text=[shadow_1_name],
        textposition="bottom center"
    ))

    st.plotly_chart(fig_scatter, use_container_width=True)
# ==============================================================================
# MODE 2: THE REVERSE SCOUT (Domestic -> International)
# ==============================================================================
elif app_mode == "Development Pathways":
   
    
    # Selection
    sorted_dom = sorted(dom_df['Player'].unique())
    selected_dom = st.sidebar.selectbox("Select Domestic Talent:", sorted_dom)

    st.title(f"Player Development: {selected_dom}")
    st.markdown("Select a domestic player to identify their **International Template**.")
    
    # Logic
    dom_p_stats = dom_df[dom_df['Player'] == selected_dom].iloc[0]
    p_cluster = dom_p_stats['Cluster_ID']
    
    # Find International players in the SAME cluster
    possible_mentors = intl_df[intl_df['Cluster_ID'] == p_cluster]
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Player Profile")
        st.metric("Domestic Avg", round(dom_p_stats['Ave'], 2))
        st.metric("Domestic SR", round(dom_p_stats['SR'], 2))
        st.info(f"Player Category: {p_cluster}")
        st.markdown("**Scouting Note:** Matching reflect stylistic similarity relative to each player leagues.")

    with col2:
        st.subheader("Closest International Templates")
        if not possible_mentors.empty:
            # Simple Euclidean distance on key stats for sorting
            possible_mentors = possible_mentors.copy()
            possible_mentors['Dist'] = (
                abs(possible_mentors['SR'] - dom_p_stats['SR'])*2 + 
                abs(possible_mentors['Ave'] - dom_p_stats['Ave'])*2
            )
            top_mentors = possible_mentors.sort_values('Dist').head(3)
            
            for index, row in top_mentors.iterrows():
                with st.expander(f"⭐ Template: {row['Player']}", expanded=(index == top_mentors.index[0])):
                    c_x, c_y = st.columns([1, 1])
                    with c_x:
                        st.write(f"**Intl SR:** {round(row['SR'], 1)}")
                        st.write(f"**Intl Avg:** {round(row['Ave'], 1)}")
                    with c_y:
                        # Mini Radar
                        fig_mini = get_radar_chart(row['Player'], selected_dom, row, dom_p_stats, title="")
                        fig_mini.update_layout(height=200, margin=dict(t=0,b=0,l=20,r=20))
                        st.plotly_chart(fig_mini, use_container_width=True)
        else:
            st.warning("No direct international matches found in this specific archetype.")

# ==============================================================================
# MODE 3: ROLE-BASED SQUAD BUILDER
# ==============================================================================
elif app_mode == "Team Composition Analysis":
    st.title("Role-Based Squad Architect")
    st.markdown("Build a custom batting lineup by selecting the number of players for each specific role.")
    
    # --- STEP 1: AUTOMATIC ROLE ASSIGNMENT (RANKING METHOD) ---
    # We analyze the cluster stats to find their specific strengths relative to each other
    cluster_stats = dom_df.groupby('Cluster_ID')[['Ave', 'SR']].mean()
    
    # We rank the clusters from 1 to 5 for both stats (1 = Lowest, 5 = Highest)
    cluster_stats['SR_Rank'] = cluster_stats['SR'].rank()
    cluster_stats['Ave_Rank'] = cluster_stats['Ave'].rank()
    
    role_map = {}
    for c_id, row in cluster_stats.iterrows():
        # Logic: Assign unique roles based on their specific strengths
        
        # 1. The Cluster with the absolute HIGHEST Strike Rate
        if row['SR_Rank'] == 5.0:
            role = "Finishers"
            
        # 2. The Cluster with the absolute HIGHEST Average
        elif row['Ave_Rank'] == 5.0:
            role = "Openers"
            
        # 3. The Cluster with the LOWEST stats (usually bowlers/tail)
        elif row['Ave_Rank'] == 1.0 and row['SR_Rank'] <= 2.0:
            role = "Lower Order"
            
        # 4. High SR but not the highest (Aggressive Middle Order)
        elif row['SR_Rank'] >= 3.0:
            role = "Middle Order"
            
        # 5. Everything else (Balanced)
        else:
            role = "Anchors"
        
        # Add the raw stats to the label so the user sees WHY
        role_map[c_id] = f"Group {c_id}: {role}"

    # --- STEP 2: USER INPUT ---
    st.subheader("Select Your Lineup Composition")
    
    col1, col2 = st.columns(2)
    
    # We create a counter for each cluster
    counts = {}
    unique_clusters = sorted(dom_df['Cluster_ID'].unique())
    
    with col1:
        for c_id in unique_clusters[:3]: # First 3 clusters
            label = role_map.get(c_id, f"Cluster {c_id}")
            counts[c_id] = st.number_input(f"{label}", min_value=0, max_value=5, value=1, key=f"c_{c_id}")
            
    with col2:
        for c_id in unique_clusters[3:]: # Remaining clusters
            label = role_map.get(c_id, f"Cluster {c_id}")
            counts[c_id] = st.number_input(f"{label}", min_value=0, max_value=5, value=0, key=f"c_{c_id}")

    total_players = sum(counts.values())
    
    if st.button("Generate Squad"):
        if total_players == 0:
            st.error("Please select at least 1 player.")
        else:
            st.markdown("---")
            st.subheader(f"Generated Squad ({total_players} Players)")
            
            # --- STEP 3: SQUAD GENERATION LOGIC ---
            squad_list = []
            
            for c_id, count in counts.items():
                if count > 0:
                    # Get top 'n' players from this cluster based on a composite score
                    candidates = dom_df[dom_df['Cluster_ID'] == c_id].copy()
                    # Composite score: 60% Average + 40% Strike Rate (balanced metric)
                    candidates['Score'] = (candidates['Ave'] * 0.6) + (candidates['SR'] * 0.4)
                    
                    best_picks = candidates.sort_values('Score', ascending=False).head(count)
                    squad_list.append(best_picks)
            
            # Combine all
            if squad_list:
                full_squad = pd.concat(squad_list)
                
                # Display Squad Table
                display_cols = ['Player', 'Ave', 'SR', 'Boundary%', 'Hard_Hitting_Index']
                st.dataframe(
                    full_squad[display_cols].style.format("{:.2f}", subset=display_cols[1:]),
                    use_container_width=True,
                    hide_index=True
                )
                
                # --- STEP 4: VISUALIZATION ---
                c_a, c_b = st.columns(2)
                
                with c_a:
                    # Team DNA
                    squad_avg = full_squad[['Ave', 'SR', 'Boundary%']].mean()
                    fig = px.line_polar(
                        r=squad_avg.values, 
                        theta=squad_avg.index, 
                        line_close=True,
                        title="Squad Average Style",
                        range_r=[0, max(squad_avg)*1.2]
                    )
                    fig.update_traces(fill='toself')
                    st.plotly_chart(fig, use_container_width=True)
                    
                with c_b:
                    # Role Distribution
                    # We map the cluster IDs to the Role Names for the pie chart
                    full_squad['Role_Name'] = full_squad['Cluster_ID'].map(lambda x: role_map[x].split(":")[1].strip())
                    role_counts = full_squad['Role_Name'].value_counts()
                    
                    fig2 = px.pie(
                        names=role_counts.index, 
                        values=role_counts.values,
                        title="Squad Role Balance",
                        hole=0.4
                    )
                    st.plotly_chart(fig2, use_container_width=True)
            else:
                st.error("No players found.")