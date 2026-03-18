import pandas as pd
import numpy as np
import pingouin as pg
from factor_analyzer.factor_analyzer import calculate_kmo, calculate_bartlett_sphericity
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")

pd.set_option('display.max_columns', None)

def final_cleaning_analysis(file_path):
    print(f"Loading data from {file_path}...")
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Error reading: {e}")
        return

    # 1. Clean Column Names
    df.columns = [col.strip() for col in df.columns]

    # 2. Split Consumers / Non-Consumers
    split_col = [c for c in df.columns if '在过去半年内' in c][0]
    df_cons = df[df[split_col].astype(str).str.contains('是')].copy()
    df_non = df[df[split_col].astype(str).str.contains('否')].copy()
    
    print(f"Consumers: {len(df_cons)} | Non-Consumers: {len(df_non)}")

    # 3. Correct Likert Scale Mapping based on actual data
    # Actual values found: ['一般' '很同意' '同意' '(跳过)' '很不同意' '不同意']
    mapping = {
        '很不同意': 1, 
        '不同意': 2, 
        '一般': 3, 
        '同意': 4, 
        '很同意': 5,
        '(跳过)': np.nan,
        '(空)': np.nan
    }

    # 4. Process Consumer Data (A-卷)
    print("\n--- Processing Consumer Data (A) ---")
    
    likert_cols_a = []
    for col in df_cons.columns:
        unique_vals = df_cons[col].astype(str).unique()
        # Check if values match our mapping keys
        if any(k in unique_vals for k in mapping.keys()) and df_cons[col].nunique() > 1:
            # Apply mapping
            df_cons[col] = df_cons[col].map(mapping)
            # Ensure it's numeric
            df_cons[col] = pd.to_numeric(df_cons[col], errors='coerce')
            
            # Check validity again after mapping
            if df_cons[col].notna().sum() > 30: # At least 30 valid responses
                likert_cols_a.append(col)

    print(f"Identified {len(likert_cols_a)} Likert Scale Variables for Consumers.")
    
    if len(likert_cols_a) > 2:
        df_a_numeric = df_cons[likert_cols_a].dropna()
        print(f"Valid Samples for Reliability Analysis: {len(df_a_numeric)}")
        
        # Reliability (Cronbach's Alpha)
        try:
            alpha = pg.cronbach_alpha(data=df_a_numeric)
            print(f"Overall Cronbach's Alpha: {alpha[0]:.4f} (CI: {alpha[1]})")
        except:
            print("Alpha calc failed.")

        # Validity (KMO & Bartlett)
        try:
            kmo_all, kmo_model = calculate_kmo(df_a_numeric)
            print(f"KMO Value: {kmo_model:.4f}")
            
            chi, p = calculate_bartlett_sphericity(df_a_numeric)
            print(f"Bartlett's Test p-value: {p:.4e}")
        except:
             print("KMO/Bartlett calc failed.")

        # Save Cleaned Data
        df_cons_clean = df_cons.dropna(subset=likert_cols_a)
        df_cons_clean.to_csv('scraper/clean_consumers_final.csv', index=False)
        print("Saved 'scraper/clean_consumers_final.csv'")

    # 5. Process Non-Consumer Data (B-卷)
    print("\n--- Processing Non-Consumer Data (B) ---")
    likert_cols_b = []
    for col in df_non.columns:
        unique_vals = df_non[col].astype(str).unique()
        if any(k in unique_vals for k in mapping.keys()) and df_non[col].nunique() > 1:
            df_non[col] = df_non[col].map(mapping)
            df_non[col] = pd.to_numeric(df_non[col], errors='coerce')
            if df_non[col].notna().sum() > 30:
                likert_cols_b.append(col)
                
    print(f"Identified {len(likert_cols_b)} Likert Scale Variables for Non-Consumers.")
    
    if len(likert_cols_b) > 2:
        df_b_numeric = df_non[likert_cols_b].dropna()
        print(f"Valid Samples for Reliability Analysis: {len(df_b_numeric)}")
        try:
            alpha_b = pg.cronbach_alpha(data=df_b_numeric)
            print(f"Overall Cronbach's Alpha: {alpha_b[0]:.4f}")
        except:
             print("Alpha B calc failed.")
             
        df_non_clean = df_non.dropna(subset=likert_cols_b)
        df_non_clean.to_csv('scraper/clean_non_consumers_final.csv', index=False)
        print("Saved 'scraper/clean_non_consumers_final.csv'")

if __name__ == "__main__":
    final_cleaning_analysis('scraper/原始问卷数据.xlsx')
