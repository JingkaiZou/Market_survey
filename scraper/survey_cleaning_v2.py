import pandas as pd
import numpy as np
import pingouin as pg
from factor_analyzer.factor_analyzer import calculate_kmo, calculate_bartlett_sphericity
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")

pd.set_option('display.max_columns', None)

def improved_cleaning(file_path):
    print(f"Loading data from {file_path}...")
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Error reading: {e}")
        return

    # 1. Clean Column Names: Remove leading numbers like "1.", "2."
    df.columns = [col.strip() for col in df.columns]

    # 2. Split Consumers / Non-Consumers
    split_col = [c for c in df.columns if '在过去半年内' in c][0]
    df_cons = df[df[split_col].astype(str).str.contains('是')].copy()
    df_non = df[df[split_col].astype(str).str.contains('否')].copy()
    
    print(f"Consumers: {len(df_cons)} | Non-Consumers: {len(df_non)}")

    # 3. Define Likert Scale Mapping
    mapping = {
        '非常不同意': 1, '比较不同意': 2, '一般': 3, '比较同意': 4, '非常同意': 5,
        '1-非常不同意': 1, '2-比较不同意': 2, '3-一般': 3, '4-比较同意': 4, '5-非常同意': 5,
        '(跳过)': np.nan, '(空)': np.nan
    }

    # 4. Process Consumer Data (A-卷)
    print("\n--- Processing Consumer Data ---")
    # Filter columns relevant to A-卷 (remove those that are all NaN for consumers)
    # Heuristic: Columns with variance > 0
    
    # Encode all potential Likert columns
    likert_cols_a = []
    for col in df_cons.columns:
        # Check if column values match mapping keys
        unique_vals = df_cons[col].astype(str).unique()
        if any(k in unique_vals for k in mapping.keys()):
            # Apply mapping
            df_cons[col] = df_cons[col].astype(str).map(mapping)
            # Check if it is now numeric and has enough data
            if df_cons[col].notna().sum() > 10 and df_cons[col].nunique() > 1:
                 likert_cols_a.append(col)
    
    print(f"Valid Likert Columns for Consumers: {len(likert_cols_a)}")
    print(likert_cols_a)

    if len(likert_cols_a) > 2:
        df_a_numeric = df_cons[likert_cols_a].dropna()
        print(f"Samples used for Reliability Analysis: {len(df_a_numeric)}")
        
        # Cronbach's Alpha
        try:
            alpha = pg.cronbach_alpha(data=df_a_numeric)
            print(f"Cronbach's Alpha: {alpha[0]:.4f}")
        except:
            print("Alpha calc failed.")

        # KMO
        try:
            kmo_all, kmo_model = calculate_kmo(df_a_numeric)
            print(f"KMO Value: {kmo_model:.4f}")
        except:
             print("KMO calc failed.")
             
        # Save cleaned data
        df_cons_clean = df_cons.dropna(subset=likert_cols_a) # Keep rows with full answers
        df_cons_clean.to_csv('scraper/clean_consumers.csv', index=False)
        print("Saved clean consumer data.")

    # 5. Process Non-Consumer Data (B-卷)
    print("\n--- Processing Non-Consumer Data ---")
    likert_cols_b = []
    for col in df_non.columns:
         unique_vals = df_non[col].astype(str).unique()
         if any(k in unique_vals for k in mapping.keys()):
            df_non[col] = df_non[col].astype(str).map(mapping)
            if df_non[col].notna().sum() > 10 and df_non[col].nunique() > 1:
                 likert_cols_b.append(col)
    
    print(f"Valid Likert Columns for Non-Consumers: {len(likert_cols_b)}")
    
    if len(likert_cols_b) > 2:
        df_b_numeric = df_non[likert_cols_b].dropna()
        # Cronbach's Alpha
        try:
            alpha_b = pg.cronbach_alpha(data=df_b_numeric)
            print(f"Cronbach's Alpha (B): {alpha_b[0]:.4f}")
        except:
            print("Alpha B calc failed.")
            
        df_non.to_csv('scraper/clean_non_consumers.csv', index=False)


if __name__ == "__main__":
    improved_cleaning('scraper/原始问卷数据.xlsx')
