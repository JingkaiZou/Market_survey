import pandas as pd
import numpy as np
import pingouin as pg
from factor_analyzer.factor_analyzer import calculate_kmo, calculate_bartlett_sphericity
from sklearn.preprocessing import LabelEncoder
import os

# Set display options
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 1000)

def preprocess_survey_data(file_path):
    print(f"Loading survey data from {file_path}...")
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Error reading file: {e}")
        return None, None

    # 1. Basic Cleaning
    # Remove metadata columns (usually first few columns in WJX/Tencent Survey data)
    # Keeping '序号' for ID reference if needed
    
    # Filter valid columns (those that are actual questions)
    # Mapping logic:
    # A-Section (Consumers): Columns containing specific keywords or indices
    # B-Section (Non-Consumers): Columns for non-consumers
    
    # Identify the split question
    split_col_name = [col for col in df.columns if '在过去半年内，您是否购买或食用过即食预制菜？' in col][0]
    print(f"Split question found: {split_col_name}")
    
    # Split Data
    df_consumer = df[df[split_col_name].astype(str).str.contains('是')].copy()
    df_non_consumer = df[df[split_col_name].astype(str).str.contains('否')].copy()
    
    print(f"Total Samples: {len(df)}")
    print(f"Consumer Samples (A): {len(df_consumer)}")
    print(f"Non-Consumer Samples (B): {len(df_non_consumer)}")
    
    return df_consumer, df_non_consumer

def encode_likert_scale(df, mapping=None):
    if mapping is None:
        mapping = {
            '非常不同意': 1, '1-非常不同意': 1,
            '比较不同意': 2, '2-比较不同意': 2,
            '一般': 3, '3-一般': 3,
            '比较同意': 4, '4-比较同意': 4,
            '非常同意': 5, '5-非常同意': 5
        }
    
    # Identify Likert scale columns (usually contain '1.' to '6.' or specific question text)
    # Heuristic: Columns that have these values
    likert_cols = []
    for col in df.columns:
        unique_vals = df[col].astype(str).unique()
        # Check if intersection with mapping keys exists
        if any(k in unique_vals for k in mapping.keys()):
            likert_cols.append(col)
            
    print(f"Identified {len(likert_cols)} Likert scale columns.")
    
    # Apply encoding
    for col in likert_cols:
        # Extract numeric part if mixed (e.g., "5-非常同意")
        # For simplicity, using replace with the mapping
        # First, ensure data is string for replacement
        df[col] = df[col].astype(str)
        
        # Direct mapping
        for k, v in mapping.items():
            # precise match or contains
            mask = df[col] == k
            df.loc[mask, col] = v
            
        # Handle cases like "5" (string) -> 5 (int)
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    return df, likert_cols

def analyze_reliability_validity(df, likert_cols, group_name="Group"):
    print(f"\n--- Analyzing Reliability & Validity for {group_name} ---")
    
    # Select only numeric Likert columns for analysis
    data_numeric = df[likert_cols].dropna()
    
    if len(data_numeric) < 10:
        print("Not enough data for analysis.")
        return

    # 1. Cronbach's Alpha (Reliability)
    # Usually we calculate this for dimensions, but here we do it for the whole scale first as a quick check
    try:
        alpha = pg.cronbach_alpha(data_numeric)
        print(f"Overall Cronbach's Alpha: {alpha[0]:.4f} (CI: {alpha[1]})")
    except Exception as e:
        print(f"Alpha calculation error: {e}")

    # 2. KMO & Bartlett (Validity)
    try:
        kmo_all, kmo_model = calculate_kmo(data_numeric)
        print(f"KMO Value: {kmo_model:.4f}")
        
        chi_square_value, p_value = calculate_bartlett_sphericity(data_numeric)
        print(f"Bartlett's Test p-value: {p_value:.4e}")
        
    except Exception as e:
        print(f"Validity test error (Singular Matrix likely): {e}")

    return data_numeric

if __name__ == "__main__":
    file_path = 'scraper/原始问卷数据.xlsx'
    
    # 1. Load & Split
    df_consumer, df_non_consumer = preprocess_survey_data(file_path)
    
    if df_consumer is not None:
        # 2. Process Consumers (A-卷)
        print("\nProcessing Consumer Data (A)...")
        # Identify relevant columns for A (excluding B specific columns if any overlap, usually handled by dropna in analysis)
        # Note: In mixed raw data, non-relevant columns often have '(跳过)' or empty
        
        # Clean: Drop columns that are all empty/skip for this group
        df_consumer = df_consumer.dropna(axis=1, how='all')
        
        # Encode
        df_consumer_encoded, likert_cols_a = encode_likert_scale(df_consumer)
        
        # Analyze
        analyze_reliability_validity(df_consumer_encoded, likert_cols_a, "Consumers")
        
        # Save processed data for next steps
        df_consumer_encoded.to_csv('scraper/processed_consumers.csv', index=False)
        print("Saved processed consumer data to 'scraper/processed_consumers.csv'")

    if df_non_consumer is not None:
        # 3. Process Non-Consumers (B-卷)
        print("\nProcessing Non-Consumer Data (B)...")
        df_non_consumer = df_non_consumer.dropna(axis=1, how='all')
        df_non_consumer_encoded, likert_cols_b = encode_likert_scale(df_non_consumer)
        analyze_reliability_validity(df_non_consumer_encoded, likert_cols_b, "Non-Consumers")
        
        df_non_consumer_encoded.to_csv('scraper/processed_non_consumers.csv', index=False)
        print("Saved processed non-consumer data to 'scraper/processed_non_consumers.csv'")
