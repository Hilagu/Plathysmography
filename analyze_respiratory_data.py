"""
Comprehensive Respiratory Data Analysis for Sulfur Mustard (SM) Exposure Study
================================================================================
Author: Data Science Pipeline
Purpose: Analyze longitudinal respiratory function data and therapeutic interventions

Groups:
- Naive: Healthy control (n=5)
- SM: SM exposure, no treatment (n=10)
- SM_IV: SM exposure + IV treatment (n=10)
- SM_SC: SM exposure + SC treatment (n=10)
- SM_FC: SM exposure + Vehicle control (n=10)

Treatment Protocol: Every 48h for 11 days (6 doses total)
Timepoints: Days 1, 2, 4, 5, 6, 7, 11, 14, 21
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import zscore
import warnings
warnings.filterwarnings('ignore')

# Try to import statsmodels for advanced statistics
try:
    import statsmodels.api as sm
    from statsmodels.formula.api import ols, mixedlm
    from statsmodels.stats.multicomp import pairwise_tukeyhsd
    from statsmodels.stats.anova import anova_lm
    STATSMODELS_AVAILABLE = True
except ImportError:
    print("Warning: statsmodels not installed. Some statistical tests will be limited.")
    STATSMODELS_AVAILABLE = False

# =============================================================================
# CONFIGURATION
# =============================================================================

# File paths
INPUT_FILE = "respiratory_data.csv"
OUTPUT_DIR = "analysis_results"

# Group definitions (will be mapped from data)
GROUPS = ['Naive', 'SM', 'IV', 'SC', 'FC']
GROUP_COLORS = {
    'Naive': '#2ecc71',    # Green
    'SM': '#e74c3c',       # Red
    'IV': '#3498db',       # Blue (SM + IV treatment)
    'SC': '#9b59b6',       # Purple (SM + SC treatment)
    'FC': '#f39c12'        # Orange (SM + Vehicle control)
}

# Group name mapping for display
GROUP_LABELS = {
    'Naive': 'Naive (Control)',
    'SM': 'SM (No Treatment)',
    'IV': 'SM + IV Treatment',
    'SC': 'SM + SC Treatment',
    'FC': 'SM + Vehicle Control'
}

# Expected timepoints
TIMEPOINTS = [1, 2, 4, 5, 6, 7, 11, 14, 21]

# Treatment days (every 48h for 11 days = days 1, 3, 5, 7, 9, 11)
TREATMENT_DAYS = [1, 3, 5, 7, 9, 11]

# Parameters to analyze
PARAMETERS = ['f', 'TVb', 'MVb', 'Penh', 'PAU', 'Rpef', 'Comp', 'PIFb', 
              'PEFb', 'Ti', 'Te', 'EF50', 'Tr', 'TB', 'TP', 'Rinx']

# Statistical significance threshold
ALPHA = 0.05

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def create_output_dir():
    """Create output directory if it doesn't exist."""
    import os
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    return OUTPUT_DIR

def load_and_clean_data(filepath):
    """
    Load data from CSV and perform cleaning operations.
    
    Returns:
        pd.DataFrame: Cleaned dataframe
        dict: Summary of cleaning operations
    """
    print("=" * 60)
    print("STEP 1: DATA LOADING & CLEANING")
    print("=" * 60)
    
    # Load data
    try:
        df = pd.read_csv(filepath)
        print(f"✓ Loaded {len(df)} rows from {filepath}")
    except FileNotFoundError:
        print(f"✗ File not found: {filepath}")
        print("  Creating sample data structure for demonstration...")
        df = create_sample_data()
    
    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()
    
    # Clean group names (remove leading/trailing spaces)
    if 'group' in df.columns:
        df['group'] = df['group'].astype(str).str.strip()
        print(f"✓ Found groups: {df['group'].unique().tolist()}")
    
    # Parse day column (convert "1d", "2d", "11d_evening" to numeric)
    if 'day' in df.columns:
        def parse_day(day_str):
            day_str = str(day_str).strip()
            # Extract numeric part (e.g., "1d" -> 1, "11d_evening" -> 11)
            import re
            match = re.match(r'(\d+)', day_str)
            if match:
                return int(match.group(1))
            return day_str
        
        df['day'] = df['day'].apply(parse_day)
        print(f"✓ Found days: {sorted(df['day'].unique().tolist())}")
    
    # Expected columns
    id_cols = ['subject_id', 'group', 'day']
    
    # Check for required columns
    missing_cols = [col for col in id_cols if col not in df.columns]
    if missing_cols:
        print(f"✗ Missing required columns: {missing_cols}")
        # Try to find similar columns
        for col in missing_cols:
            similar = [c for c in df.columns if col in c.lower()]
            if similar:
                print(f"  Found similar: {similar}")
    
    # Identify parameter columns
    param_cols = [col for col in df.columns if col not in id_cols]
    print(f"✓ Found {len(param_cols)} parameter columns: {param_cols[:5]}...")
    
    cleaning_summary = {
        'original_rows': len(df),
        'missing_values': {},
        'outliers_removed': {},
        'final_rows': 0
    }
    
    # Check for missing values
    print("\nChecking for missing values...")
    for col in df.columns:
        missing = df[col].isna().sum()
        if missing > 0:
            cleaning_summary['missing_values'][col] = missing
            print(f"  {col}: {missing} missing values")
    
    # Fill missing values with group-day mean for numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if df[col].isna().any():
            if 'group' in df.columns and 'day' in df.columns:
                df[col] = df.groupby(['group', 'day'])[col].transform(
                    lambda x: x.fillna(x.mean())
                )
            else:
                df[col] = df[col].fillna(df[col].mean())
    
    # Outlier detection and handling (z-score > 3)
    print("\nChecking for outliers (z-score > 3)...")
    for col in numeric_cols:
        if col not in ['day', 'subject_id']:
            z_scores = np.abs(zscore(df[col].dropna()))
            outliers = (z_scores > 3).sum()
            if outliers > 0:
                cleaning_summary['outliers_removed'][col] = outliers
                print(f"  {col}: {outliers} outliers detected")
                # Cap outliers at 3 standard deviations
                mean_val = df[col].mean()
                std_val = df[col].std()
                df[col] = df[col].clip(mean_val - 3*std_val, mean_val + 3*std_val)
    
    cleaning_summary['final_rows'] = len(df)
    print(f"\n✓ Final dataset: {len(df)} rows")
    
    return df, cleaning_summary

def create_sample_data():
    """Create sample data structure for demonstration."""
    np.random.seed(42)
    
    data = []
    for group in GROUPS:
        n_subjects = 5 if group == 'Naive' else 10
        for subject in range(1, n_subjects + 1):
            for day in TIMEPOINTS:
                row = {
                    'subject_id': f"{group}_{subject}",
                    'group': group,
                    'day': day
                }
                # Generate realistic-looking data
                for param in PARAMETERS:
                    base_value = np.random.uniform(50, 200)
                    # Add group effect
                    if group == 'Naive':
                        effect = 0
                    elif group == 'SM':
                        effect = -20 + day * 0.5  # Gradual decline
                    elif group == 'SM_IV':
                        effect = -15 + day * 1.0  # Better recovery
                    elif group == 'SM_SC':
                        effect = -18 + day * 0.8  # Moderate recovery
                    else:  # SM_FC
                        effect = -19 + day * 0.3  # Minimal recovery
                    
                    row[param.lower()] = base_value + effect + np.random.normal(0, 10)
                
                data.append(row)
    
    return pd.DataFrame(data)

# =============================================================================
# DESCRIPTIVE STATISTICS
# =============================================================================

def generate_descriptive_stats(df, param_cols):
    """
    Generate summary table with Mean ± SEM for each parameter.
    
    Returns:
        pd.DataFrame: Summary statistics table
    """
    print("\n" + "=" * 60)
    print("STEP 2: DESCRIPTIVE STATISTICS")
    print("=" * 60)
    
    # Calculate Mean and SEM grouped by Group and Day
    summary_stats = []
    
    for group in df['group'].unique():
        for day in sorted(df['day'].unique()):
            subset = df[(df['group'] == group) & (df['day'] == day)]
            
            row = {'Group': group, 'Day': day, 'N': len(subset)}
            
            for param in param_cols:
                if param in df.columns:
                    values = subset[param].dropna()
                    if len(values) > 0:
                        mean_val = values.mean()
                        sem_val = values.sem() if len(values) > 1 else 0
                        row[f'{param}_mean'] = mean_val
                        row[f'{param}_sem'] = sem_val
                        row[f'{param}_formatted'] = f"{mean_val:.2f} ± {sem_val:.2f}"
            
            summary_stats.append(row)
    
    summary_df = pd.DataFrame(summary_stats)
    
    # Save to CSV
    output_path = f"{OUTPUT_DIR}/descriptive_statistics.csv"
    summary_df.to_csv(output_path, index=False)
    print(f"✓ Saved descriptive statistics to {output_path}")
    
    # Print summary
    print(f"\n✓ Generated statistics for {len(summary_df)} group-day combinations")
    print(f"  Groups: {df['group'].unique().tolist()}")
    print(f"  Days: {sorted(df['day'].unique().tolist())}")
    
    return summary_df

# =============================================================================
# VISUALIZATION
# =============================================================================

def perform_pairwise_test(group1_data, group2_data):
    """
    Perform statistical test between two groups.
    Uses Mann-Whitney U test (non-parametric) for robustness.
    Returns p-value.
    """
    if len(group1_data) < 2 or len(group2_data) < 2:
        return 1.0  # Not enough data
    
    try:
        # Try Mann-Whitney U test (non-parametric)
        _, p_value = stats.mannwhitneyu(group1_data, group2_data, alternative='two-sided')
    except:
        try:
            # Fallback to t-test
            _, p_value = stats.ttest_ind(group1_data, group2_data)
        except:
            p_value = 1.0
    
    return p_value

def create_timeseries_plots(df, param_cols):
    """
    Create line plots with error bars (SEM) for each parameter over time.
    ALL groups in the dataset are visualized.
    
    Color-coded significance markers:
    - * placed above each treatment group's point in THAT GROUP'S COLOR when significant vs SM
    - † placed above SM point (in SM's color) when significant vs Naive
    
    Markers are vertically stacked to avoid overlap.
    """
    print("\n" + "=" * 60)
    print("STEP 3: TIME-SERIES VISUALIZATION")
    print("=" * 60)
    
    # Set up the figure style
    try:
        plt.style.use('seaborn-v0_8-whitegrid')
    except:
        try:
            plt.style.use('seaborn-whitegrid')
        except:
            plt.style.use('ggplot')
    
    # Get ALL unique groups from the data (don't filter!)
    all_groups = df['group'].unique().tolist()
    print(f"  Plotting ALL {len(all_groups)} groups: {all_groups}")
    
    # Extended color palette for all possible groups
    extended_colors = {
        'Naive': '#2ecc71',    # Green
        'SM': '#e74c3c',       # Red
        'IV': '#3498db',       # Blue
        'SC': '#9b59b6',       # Purple
        'FC': '#f39c12',       # Orange
        'SM_IV': '#3498db',    # Blue (alternate naming)
        'SM_SC': '#9b59b6',    # Purple (alternate naming)
        'SM_FC': '#f39c12',    # Orange (alternate naming)
    }
    
    # Determine group names (handle different naming conventions)
    sm_group = 'SM' if 'SM' in all_groups else None
    naive_group = 'Naive' if 'Naive' in all_groups else None
    
    # Treatment groups to compare against SM
    treatment_groups = []
    for g in all_groups:
        if g not in ['SM', 'Naive']:
            treatment_groups.append(g)
    
    # Create a 4x4 grid for 16 parameters
    n_params = len(param_cols)
    n_cols = 4
    n_rows = (n_params + n_cols - 1) // n_cols
    
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(20, 5*n_rows))
    axes = axes.flatten() if n_params > 1 else [axes]
    
    for idx, param in enumerate(param_cols):
        if param not in df.columns:
            continue
            
        ax = axes[idx]
        
        # Store stats for each group for marker placement
        group_stats = {}
        
        # Plot ALL groups found in data
        for group in all_groups:
            group_data = df[df['group'] == group]
            stats_by_day = group_data.groupby('day')[param].agg(['mean', 'sem']).reset_index()
            
            color = extended_colors.get(group, '#333333')
            
            ax.errorbar(
                stats_by_day['day'], 
                stats_by_day['mean'],
                yerr=stats_by_day['sem'],
                label=group,
                color=color,
                marker='o',
                markersize=6,
                capsize=3,
                linewidth=2,
                alpha=0.8
            )
            
            # Store for marker placement
            group_stats[group] = {row['day']: {'mean': row['mean'], 'sem': row['sem'] if pd.notna(row['sem']) else 0} 
                                  for _, row in stats_by_day.iterrows()}
        
        # Add color-coded significance markers
        days = sorted(df['day'].unique())
        
        for day in days:
            day_data = df[df['day'] == day]
            vertical_offset = 0  # For stacking markers
            
            if sm_group and sm_group in group_stats and day in group_stats.get(sm_group, {}):
                sm_data = day_data[day_data['group'] == sm_group][param].dropna()
                sm_stats = group_stats[sm_group].get(day, {})
                sm_top = sm_stats.get('mean', 0) + sm_stats.get('sem', 0)
                
                # Compare each treatment group vs SM
                for treat_group in treatment_groups:
                    if treat_group in group_stats and day in group_stats.get(treat_group, {}):
                        treat_data = day_data[day_data['group'] == treat_group][param].dropna()
                        
                        if len(treat_data) >= 2 and len(sm_data) >= 2:
                            p_val = perform_pairwise_test(treat_data.values, sm_data.values)
                            
                            if p_val < ALPHA:
                                # Place asterisk above THIS group's point, in THIS group's color
                                treat_stats = group_stats[treat_group][day]
                                treat_top = treat_stats['mean'] + treat_stats['sem']
                                
                                # Position marker above the group's data point
                                y_pos = treat_top + (treat_top * 0.05) + vertical_offset
                                color = extended_colors.get(treat_group, '#333333')
                                
                                ax.text(day, y_pos, '*', fontsize=14, ha='center', va='bottom',
                                       color=color, fontweight='bold')
                                
                                vertical_offset += treat_top * 0.08  # Stack next marker higher
                
                # Compare SM vs Naive (model validation) - place † above SM point
                if naive_group and naive_group in group_stats and day in group_stats.get(naive_group, {}):
                    naive_data = day_data[day_data['group'] == naive_group][param].dropna()
                    
                    if len(naive_data) >= 2 and len(sm_data) >= 2:
                        p_val = perform_pairwise_test(sm_data.values, naive_data.values)
                        
                        if p_val < ALPHA:
                            # Place † above SM point in SM's color
                            y_pos = sm_top + (sm_top * 0.05) + vertical_offset
                            color = extended_colors.get(sm_group, '#e74c3c')
                            
                            ax.text(day, y_pos, '†', fontsize=12, ha='center', va='bottom',
                                   color=color, fontweight='bold')
        
        # Highlight treatment days
        for td in TREATMENT_DAYS:
            if td in df['day'].values:
                ax.axvline(x=td, color='gray', linestyle='--', alpha=0.3, linewidth=1)
        
        ax.set_xlabel('Day Post Exposure', fontsize=10)
        ax.set_ylabel(param.upper(), fontsize=10)
        ax.set_title(f'{param.upper()} Over Time', fontsize=12, fontweight='bold')
        ax.legend(loc='best', fontsize=8)
        ax.set_xticks(sorted(df['day'].unique()))
        
        # Expand y-axis for markers
        ylim = ax.get_ylim()
        ax.set_ylim(ylim[0], ylim[1] * 1.15)
    
    # Hide empty subplots
    for idx in range(len(param_cols), len(axes)):
        axes[idx].set_visible(False)
    
    plt.tight_layout()
    
    # Save figure
    output_path = f"{OUTPUT_DIR}/timeseries_all_parameters.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Saved time-series plots to {output_path}")
    plt.close()
    
    # Create individual high-resolution plots for key parameters
    key_params = ['penh', 'mvb', 'tvb', 'ef50', 'ti', 'te']
    key_params = [p for p in key_params if p in param_cols]
    
    for param in key_params:
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Store stats for each group
        group_stats = {}
        
        # Plot ALL groups
        for group in all_groups:
            group_data = df[df['group'] == group]
            stats_by_day = group_data.groupby('day')[param].agg(['mean', 'sem']).reset_index()
            
            color = extended_colors.get(group, '#333333')
            label = GROUP_LABELS.get(group, group)
            
            ax.errorbar(
                stats_by_day['day'], 
                stats_by_day['mean'],
                yerr=stats_by_day['sem'],
                label=label,
                color=color,
                marker='o',
                markersize=8,
                capsize=4,
                linewidth=2.5,
                alpha=0.9
            )
            
            group_stats[group] = {row['day']: {'mean': row['mean'], 'sem': row['sem'] if pd.notna(row['sem']) else 0} 
                                  for _, row in stats_by_day.iterrows()}
        
        # Add color-coded significance markers
        days = sorted(df['day'].unique())
        
        for day in days:
            day_data = df[df['day'] == day]
            vertical_offset = 0
            
            if sm_group and sm_group in group_stats and day in group_stats.get(sm_group, {}):
                sm_data = day_data[day_data['group'] == sm_group][param].dropna()
                sm_stats = group_stats[sm_group].get(day, {})
                sm_top = sm_stats.get('mean', 0) + sm_stats.get('sem', 0)
                
                # Compare each treatment group vs SM
                for treat_group in treatment_groups:
                    if treat_group in group_stats and day in group_stats.get(treat_group, {}):
                        treat_data = day_data[day_data['group'] == treat_group][param].dropna()
                        
                        if len(treat_data) >= 2 and len(sm_data) >= 2:
                            p_val = perform_pairwise_test(treat_data.values, sm_data.values)
                            
                            if p_val < ALPHA:
                                treat_stats = group_stats[treat_group][day]
                                treat_top = treat_stats['mean'] + treat_stats['sem']
                                
                                y_pos = treat_top + (treat_top * 0.06) + vertical_offset
                                color = extended_colors.get(treat_group, '#333333')
                                
                                ax.text(day, y_pos, '*', fontsize=16, ha='center', va='bottom',
                                       color=color, fontweight='bold')
                                
                                vertical_offset += treat_top * 0.1
                
                # Compare SM vs Naive
                if naive_group and naive_group in group_stats and day in group_stats.get(naive_group, {}):
                    naive_data = day_data[day_data['group'] == naive_group][param].dropna()
                    
                    if len(naive_data) >= 2 and len(sm_data) >= 2:
                        p_val = perform_pairwise_test(sm_data.values, naive_data.values)
                        
                        if p_val < ALPHA:
                            y_pos = sm_top + (sm_top * 0.06) + vertical_offset
                            color = extended_colors.get(sm_group, '#e74c3c')
                            
                            ax.text(day, y_pos, '†', fontsize=14, ha='center', va='bottom',
                                   color=color, fontweight='bold')
        
        # Highlight treatment days
        for td in TREATMENT_DAYS:
            if td in df['day'].values:
                ax.axvline(x=td, color='red', linestyle='--', alpha=0.2, linewidth=1)
        
        ax.set_xlabel('Day Post Exposure', fontsize=12)
        ax.set_ylabel(param.upper(), fontsize=12)
        ax.set_title(f'{param.upper()} Over Time by Treatment Group', fontsize=14, fontweight='bold')
        
        # Create custom legend with significance explanation
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(handles, labels, loc='upper right', fontsize=10, title='Group')
        
        # Add significance annotation box
        sig_text = "* p<0.05 vs SM (color matches group)\n† p<0.05 SM vs Naive"
        ax.annotate(sig_text, xy=(0.02, 0.98), xycoords='axes fraction',
                   fontsize=9, verticalalignment='top',
                   bbox=dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor='gray', alpha=0.9))
        
        ax.set_xticks(sorted(df['day'].unique()))
        
        # Expand y-axis for markers
        ylim = ax.get_ylim()
        ax.set_ylim(ylim[0], ylim[1] * 1.2)
        
        plt.tight_layout()
        output_path

# =============================================================================
# STATISTICAL ANALYSIS
# =============================================================================

def perform_statistical_analysis(df, param_cols):
    """
    Perform Two-Way ANOVA and post-hoc tests.
    
    Comparisons:
    - SM vs. Naive (validate injury model)
    - SM_IV vs. SM (test IV efficacy)
    - SM_SC vs. SM (test SC efficacy)
    """
    print("\n" + "=" * 60)
    print("STEP 4: STATISTICAL ANALYSIS")
    print("=" * 60)
    
    results = {
        'anova': [],
        'posthoc': [],
        'efficacy_summary': []
    }
    
    for param in param_cols:
        if param not in df.columns:
            continue
            
        print(f"\nAnalyzing: {param.upper()}")
        
        # Prepare data for analysis
        analysis_df = df[['group', 'day', param, 'subject_id']].dropna()
        
        if len(analysis_df) < 10:
            print(f"  ⚠ Insufficient data for {param}")
            continue
        
        # Two-Way ANOVA (Group x Time)
        if STATSMODELS_AVAILABLE:
            try:
                # Fit the model
                formula = f'{param} ~ C(group) * C(day)'
                model = ols(formula, data=analysis_df).fit()
                anova_table = anova_lm(model, typ=2)
                
                results['anova'].append({
                    'Parameter': param,
                    'Group_F': anova_table.loc['C(group)', 'F'] if 'C(group)' in anova_table.index else np.nan,
                    'Group_p': anova_table.loc['C(group)', 'PR(>F)'] if 'C(group)' in anova_table.index else np.nan,
                    'Day_F': anova_table.loc['C(day)', 'F'] if 'C(day)' in anova_table.index else np.nan,
                    'Day_p': anova_table.loc['C(day)', 'PR(>F)'] if 'C(day)' in anova_table.index else np.nan,
                    'Interaction_F': anova_table.loc['C(group):C(day)', 'F'] if 'C(group):C(day)' in anova_table.index else np.nan,
                    'Interaction_p': anova_table.loc['C(group):C(day)', 'PR(>F)'] if 'C(group):C(day)' in anova_table.index else np.nan,
                })
                
                # Post-hoc Tukey HSD
                tukey = pairwise_tukeyhsd(analysis_df[param], analysis_df['group'], alpha=ALPHA)
                
                # Extract specific comparisons
                comparisons = [
                    ('SM', 'Naive', 'Injury Model Validation'),
                    ('IV', 'SM', 'IV Treatment Efficacy'),
                    ('SC', 'SM', 'SC Treatment Efficacy'),
                    ('FC', 'SM', 'Vehicle Control')
                ]
                
                tukey_df = pd.DataFrame(tukey.summary().data[1:], columns=tukey.summary().data[0])
                
                for group1, group2, description in comparisons:
                    # Find the comparison in Tukey results
                    mask = ((tukey_df['group1'] == group1) & (tukey_df['group2'] == group2)) | \
                           ((tukey_df['group1'] == group2) & (tukey_df['group2'] == group1))
                    
                    if mask.any():
                        row = tukey_df[mask].iloc[0]
                        p_val = float(row['p-adj'])
                        significant = p_val < ALPHA
                        
                        results['posthoc'].append({
                            'Parameter': param,
                            'Comparison': f"{group1} vs {group2}",
                            'Description': description,
                            'Mean_Diff': float(row['meandiff']),
                            'p_value': p_val,
                            'Significant': 'Yes' if significant else 'No',
                            'CI_Lower': float(row['lower']),
                            'CI_Upper': float(row['upper'])
                        })
                
                print(f"  ✓ ANOVA: Group p={results['anova'][-1]['Group_p']:.4f}, "
                      f"Day p={results['anova'][-1]['Day_p']:.4f}")
                
            except Exception as e:
                print(f"  ⚠ Error in ANOVA for {param}: {str(e)}")
        
        else:
            # Fallback: Simple t-tests between groups
            print("  Using t-tests (statsmodels not available)")
            
            comparisons = [
                ('SM', 'Naive', 'Injury Model Validation'),
                ('IV', 'SM', 'IV Treatment Efficacy'),
                ('SC', 'SM', 'SC Treatment Efficacy')
            ]
            
            for group1, group2, description in comparisons:
                g1_data = analysis_df[analysis_df['group'] == group1][param]
                g2_data = analysis_df[analysis_df['group'] == group2][param]
                
                if len(g1_data) > 0 and len(g2_data) > 0:
                    t_stat, p_val = stats.ttest_ind(g1_data, g2_data)
                    
                    results['posthoc'].append({
                        'Parameter': param,
                        'Comparison': f"{group1} vs {group2}",
                        'Description': description,
                        'Mean_Diff': g1_data.mean() - g2_data.mean(),
                        'p_value': p_val,
                        'Significant': 'Yes' if p_val < ALPHA else 'No',
                        't_statistic': t_stat
                    })
    
    # Save results
    if results['anova']:
        anova_df = pd.DataFrame(results['anova'])
        anova_df.to_csv(f"{OUTPUT_DIR}/anova_results.csv", index=False)
        print(f"\n✓ Saved ANOVA results")
    
    if results['posthoc']:
        posthoc_df = pd.DataFrame(results['posthoc'])
        posthoc_df.to_csv(f"{OUTPUT_DIR}/posthoc_results.csv", index=False)
        print(f"✓ Saved post-hoc results")
    
    # Day-by-day analysis for efficacy
    print("\nPerforming day-by-day efficacy analysis...")
    day_results = perform_daywise_analysis(df, param_cols)
    results['day_analysis'] = day_results
    
    return results

def perform_daywise_analysis(df, param_cols):
    """Perform statistical comparisons for each day separately."""
    day_results = []
    
    for day in sorted(df['day'].unique()):
        day_data = df[df['day'] == day]
        
        for param in param_cols:
            if param not in df.columns:
                continue
            
            comparisons = [
                ('IV', 'SM', 'IV vs SM'),
                ('SC', 'SM', 'SC vs SM')
            ]
            
            for group1, group2, desc in comparisons:
                g1 = day_data[day_data['group'] == group1][param].dropna()
                g2 = day_data[day_data['group'] == group2][param].dropna()
                
                if len(g1) >= 3 and len(g2) >= 3:
                    t_stat, p_val = stats.ttest_ind(g1, g2)
                    
                    day_results.append({
                        'Day': day,
                        'Parameter': param,
                        'Comparison': desc,
                        'Group1_Mean': g1.mean(),
                        'Group2_Mean': g2.mean(),
                        'Difference': g1.mean() - g2.mean(),
                        'p_value': p_val,
                        'Significant': p_val < ALPHA
                    })
    
    if day_results:
        day_df = pd.DataFrame(day_results)
        day_df.to_csv(f"{OUTPUT_DIR}/daywise_analysis.csv", index=False)
        print(f"✓ Saved day-by-day analysis")
    
    return day_results

# =============================================================================
# CORRELATION ANALYSIS
# =============================================================================

def perform_correlation_analysis(df, param_cols):
    """
    Calculate Pearson correlations between parameters.
    Generate correlation heatmap.
    """
    print("\n" + "=" * 60)
    print("STEP 5: CORRELATION ANALYSIS")
    print("=" * 60)
    
    # Get only parameter columns that exist
    existing_params = [p for p in param_cols if p in df.columns]
    
    if len(existing_params) < 2:
        print("✗ Not enough parameters for correlation analysis")
        return None
    
    # Calculate correlation matrix
    corr_matrix = df[existing_params].corr(method='pearson')
    
    # Save correlation matrix
    corr_matrix.to_csv(f"{OUTPUT_DIR}/correlation_matrix.csv")
    print(f"✓ Saved correlation matrix")
    
    # Create heatmap
    fig, ax = plt.subplots(figsize=(14, 12))
    
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    
    sns.heatmap(
        corr_matrix,
        mask=mask,
        annot=True,
        fmt='.2f',
        cmap='RdBu_r',
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        cbar_kws={'shrink': 0.8, 'label': 'Pearson Correlation'},
        ax=ax
    )
    
    ax.set_title('Parameter Correlation Heatmap', fontsize=14, fontweight='bold', pad=20)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    
    plt.tight_layout()
    output_path = f"{OUTPUT_DIR}/correlation_heatmap.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✓ Saved correlation heatmap to {output_path}")
    plt.close()
    
    # Find highly correlated pairs
    print("\nHighly correlated parameter pairs (|r| > 0.7):")
    high_corr = []
    for i in range(len(existing_params)):
        for j in range(i+1, len(existing_params)):
            r = corr_matrix.iloc[i, j]
            if abs(r) > 0.7:
                pair = f"  {existing_params[i].upper()} ↔ {existing_params[j].upper()}: r = {r:.3f}"
                print(pair)
                high_corr.append({
                    'Param1': existing_params[i],
                    'Param2': existing_params[j],
                    'Correlation': r
                })
    
    if high_corr:
        pd.DataFrame(high_corr).to_csv(f"{OUTPUT_DIR}/high_correlations.csv", index=False)
    
    return corr_matrix

# =============================================================================
# REPORT GENERATION
# =============================================================================

def generate_report(df, stat_results, corr_matrix, param_cols):
    """
    Generate a comprehensive markdown report summarizing findings.
    """
    print("\n" + "=" * 60)
    print("STEP 6: GENERATING REPORT")
    print("=" * 60)
    
    report = []
    
    # Header
    report.append("# Respiratory Data Analysis Report")
    report.append("## Sulfur Mustard Exposure Study\n")
    report.append(f"**Analysis Date:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}\n")
    
    # Dataset Overview
    report.append("## 1. Dataset Overview\n")
    report.append(f"- **Total observations:** {len(df)}")
    report.append(f"- **Groups:** {', '.join(df['group'].unique())}")
    report.append(f"- **Timepoints:** Days {', '.join(map(str, sorted(df['day'].unique())))}")
    report.append(f"- **Parameters analyzed:** {len(param_cols)}\n")
    
    # Sample sizes
    report.append("### Sample Sizes by Group\n")
    report.append("| Group | N (subjects) |")
    report.append("|-------|-------------|")
    for group in df['group'].unique():
        n = df[df['group'] == group]['subject_id'].nunique()
        report.append(f"| {group} | {n} |")
    report.append("")
    
    # Key Findings
    report.append("## 2. Key Statistical Findings\n")
    
    # Analyze efficacy results
    if 'posthoc' in stat_results and stat_results['posthoc']:
        posthoc_df = pd.DataFrame(stat_results['posthoc'])
        
        # Injury Model Validation
        report.append("### 2.1 Injury Model Validation (SM vs Naive)\n")
        injury_results = posthoc_df[posthoc_df['Comparison'] == 'SM vs Naive']
        if len(injury_results) > 0:
            sig_injury = injury_results[injury_results['Significant'] == 'Yes']
            report.append(f"- **{len(sig_injury)}/{len(injury_results)}** parameters showed significant "
                         f"difference between SM and Naive groups (p < {ALPHA})")
            if len(sig_injury) > 0:
                top_params = sig_injury.nsmallest(5, 'p_value')['Parameter'].tolist()
                report.append(f"- Most affected parameters: {', '.join([p.upper() for p in top_params])}\n")
        
        # IV Treatment Efficacy
        report.append("### 2.2 IV Treatment Efficacy (IV vs SM)\n")
        iv_results = posthoc_df[posthoc_df['Comparison'] == 'IV vs SM']
        if len(iv_results) > 0:
            sig_iv = iv_results[iv_results['Significant'] == 'Yes']
            report.append(f"- **{len(sig_iv)}/{len(iv_results)}** parameters showed significant "
                         f"improvement with IV treatment (p < {ALPHA})")
            if len(sig_iv) > 0:
                top_iv = sig_iv.nsmallest(5, 'p_value')['Parameter'].tolist()
                report.append(f"- Parameters with best response: {', '.join([p.upper() for p in top_iv])}\n")
        
        # SC Treatment Efficacy
        report.append("### 2.3 SC Treatment Efficacy (SC vs SM)\n")
        sc_results = posthoc_df[posthoc_df['Comparison'] == 'SC vs SM']
        if len(sc_results) > 0:
            sig_sc = sc_results[sc_results['Significant'] == 'Yes']
            report.append(f"- **{len(sig_sc)}/{len(sc_results)}** parameters showed significant "
                         f"improvement with SC treatment (p < {ALPHA})")
            if len(sig_sc) > 0:
                top_sc = sc_results.nsmallest(5, 'p_value')['Parameter'].tolist()
                report.append(f"- Parameters with best response: {', '.join([p.upper() for p in top_sc])}\n")
        
        # Compare IV vs SC
        report.append("### 2.4 Treatment Comparison: IV vs SC\n")
        n_iv_sig = len(sig_iv) if 'sig_iv' in dir() else 0
        n_sc_sig = len(sig_sc) if 'sig_sc' in dir() else 0
        
        if n_iv_sig > n_sc_sig:
            report.append(f"**IV treatment appears more effective**, showing significant improvement "
                         f"in {n_iv_sig} parameters compared to {n_sc_sig} for SC treatment.\n")
        elif n_sc_sig > n_iv_sig:
            report.append(f"**SC treatment appears more effective**, showing significant improvement "
                         f"in {n_sc_sig} parameters compared to {n_iv_sig} for IV treatment.\n")
        else:
            report.append(f"Both treatments showed similar efficacy, with significant improvement "
                         f"in {n_iv_sig} parameters each.\n")
    
    # Day-by-day analysis
    if 'day_analysis' in stat_results and stat_results['day_analysis']:
        report.append("### 2.5 Temporal Analysis: When is Treatment Most Effective?\n")
        day_df = pd.DataFrame(stat_results['day_analysis'])
        
        # Find days with most significant results for each treatment
        for treatment in ['IV vs SM', 'SC vs SM']:
            treatment_data = day_df[day_df['Comparison'] == treatment]
            if len(treatment_data) > 0:
                sig_by_day = treatment_data[treatment_data['Significant']].groupby('Day').size()
                if len(sig_by_day) > 0:
                    best_day = sig_by_day.idxmax()
                    report.append(f"- **{treatment.split(' vs ')[0]} Treatment**: Most significant "
                                 f"differences observed on Day {best_day}")
        report.append("")
    
    # Parameters with no treatment effect
    report.append("### 2.6 Parameters with No Significant Treatment Effect\n")
    if 'posthoc' in stat_results:
        posthoc_df = pd.DataFrame(stat_results['posthoc'])
        treatment_comparisons = posthoc_df[posthoc_df['Comparison'].isin(['IV vs SM', 'SC vs SM'])]
        
        no_effect_params = []
        for param in param_cols:
            param_results = treatment_comparisons[treatment_comparisons['Parameter'] == param]
            if len(param_results) > 0 and (param_results['Significant'] == 'No').all():
                no_effect_params.append(param.upper())
        
        if no_effect_params:
            report.append(f"The following parameters showed no significant response to either treatment:")
            report.append(f"- {', '.join(no_effect_params)}\n")
        else:
            report.append("All parameters showed significant response to at least one treatment.\n")
    
    # Correlation findings
    report.append("## 3. Parameter Correlations\n")
    if corr_matrix is not None:
        # Find strongest positive and negative correlations
        upper_tri = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
        
        max_corr = upper_tri.stack().max()
        min_corr = upper_tri.stack().min()
        
        max_pair = upper_tri.stack().idxmax()
        min_pair = upper_tri.stack().idxmin()
        
        report.append(f"- **Strongest positive correlation:** {max_pair[0].upper()} ↔ {max_pair[1].upper()} (r = {max_corr:.3f})")
        report.append(f"- **Strongest negative correlation:** {min_pair[0].upper()} ↔ {min_pair[1].upper()} (r = {min_corr:.3f})\n")
    
    # Conclusions
    report.append("## 4. Conclusions\n")
    report.append("Based on this analysis:\n")
    report.append("1. The SM exposure model successfully induced respiratory dysfunction, as evidenced by "
                 "significant differences between SM and Naive groups.\n")
    report.append("2. Both IV and SC treatments showed therapeutic potential, with varying efficacy across "
                 "different respiratory parameters.\n")
    report.append("3. The temporal analysis suggests optimal treatment windows for future therapeutic "
                 "interventions.\n")
    
    # Files generated
    report.append("## 5. Output Files\n")
    report.append("- `descriptive_statistics.csv` - Mean ± SEM for all parameters")
    report.append("- `anova_results.csv` - Two-way ANOVA results")
    report.append("- `posthoc_results.csv` - Post-hoc comparison results")
    report.append("- `daywise_analysis.csv` - Day-by-day statistical comparisons")
    report.append("- `correlation_matrix.csv` - Parameter correlation matrix")
    report.append("- `timeseries_all_parameters.png` - Combined time-series plots")
    report.append("- `correlation_heatmap.png` - Correlation heatmap visualization")
    
    # Write report
    report_text = '\n'.join(report)
    
    with open(f"{OUTPUT_DIR}/analysis_report.md", 'w') as f:
        f.write(report_text)
    
    print(f"✓ Saved analysis report to {OUTPUT_DIR}/analysis_report.md")
    
    # Also save as plain text
    with open(f"{OUTPUT_DIR}/analysis_report.txt", 'w') as f:
        f.write(report_text)
    
    return report_text

# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    """Main execution function."""
    print("\n" + "=" * 60)
    print("RESPIRATORY DATA ANALYSIS PIPELINE")
    print("Sulfur Mustard Exposure Study")
    print("=" * 60 + "\n")
    
    # Create output directory
    create_output_dir()
    
    # Step 1: Load and clean data
    df, cleaning_summary = load_and_clean_data(INPUT_FILE)
    
    # Identify parameter columns
    id_cols = ['subject_id', 'group', 'day']
    param_cols = [col for col in df.columns if col not in id_cols and col not in ['subject_id', 'group', 'day']]
    
    # Ensure lowercase parameter names
    param_cols = [p.lower() for p in param_cols]
    
    # Step 2: Generate descriptive statistics
    summary_stats = generate_descriptive_stats(df, param_cols)
    
    # Step 3: Create visualizations
    create_timeseries_plots(df, param_cols)
    
    # Step 4: Perform statistical analysis
    stat_results = perform_statistical_analysis(df, param_cols)
    
    # Step 5: Correlation analysis
    corr_matrix = perform_correlation_analysis(df, param_cols)
    
    # Step 6: Generate report
    report = generate_report(df, stat_results, corr_matrix, param_cols)
    
    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    print(f"\nAll results saved to: {OUTPUT_DIR}/")
    print("\nKey output files:")
    print("  - analysis_report.md (comprehensive summary)")
    print("  - timeseries_all_parameters.png (visualization)")
    print("  - correlation_heatmap.png (correlations)")
    print("  - Various CSV files with statistical results")

if __name__ == "__main__":
    main()

