import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import os

# Set Plot Style
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS'] # For Mac Chinese Support
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = 'scraper/analysis_results/comparison_analysis'

def load_data():
    df_cons = pd.read_csv('scraper/clean_consumers_final.csv')
    df_non = pd.read_csv('scraper/clean_non_consumers_final.csv')
    return df_cons, df_non

def compare_perception(df_cons, df_non):
    print("--- Comparing Perceptions (Consumers vs Non-Consumers) ---")
    
    # 1. Map Variables to Standard Dimensions
    # A (Consumer)
    # Convenience: High = High Conv
    # Safety: High = Safe
    # Intention: High = High Intention
    
    # B (Non-Consumer)
    # Convenience: High = High Conv
    # Safety: '3.我对即食预制菜的食品安全存在一定的担忧？' -> High = Unsafe -> Need Reverse
    # Intention: '2.我对尝试即食预制菜持开放态度？' -> High = Open/Willing
    
    data = []
    
    # --- Consumers ---
    cons_conv = df_cons['1.即食预制菜能有效节省我的用餐时间？']
    cons_safe = df_cons['3.我认为即食预制菜的食品安全是有保障的？']
    cons_int = df_cons['4.我未来仍然愿意购买即食预制菜？']
    
    for val in cons_conv:
        data.append({'Group': '消费者', 'Dimension': '感知便利性', 'Score': val})
    for val in cons_safe:
        data.append({'Group': '消费者', 'Dimension': '感知食品安全', 'Score': val})
    for val in cons_int:
        data.append({'Group': '消费者', 'Dimension': '未来购买意愿', 'Score': val})
        
    # --- Non-Consumers ---
    # Check column names (might have .1 suffix or whitespace)
    # Heuristic: find column containing keyword
    def find_col(df, keyword):
        return [c for c in df.columns if keyword in c][0]
        
    non_conv_col = find_col(df_non, '便利性')
    non_safe_col = find_col(df_non, '安全存在一定的担忧')
    non_int_col = find_col(df_non, '开放态度')
    
    non_conv = df_non[non_conv_col]
    # Reverse score for safety concern (1-5 scale: 1=Low Concern(Safe), 5=High Concern(Unsafe))
    # Wait, if question is "I have concerns", 5 means Very Agree (High Concern, Low Safety).
    # So Safety Score = 6 - Concern Score.
    non_safe = 6 - df_non[non_safe_col]
    non_int = df_non[non_int_col]
    
    for val in non_conv:
        data.append({'Group': '非消费者', 'Dimension': '感知便利性', 'Score': val})
    for val in non_safe:
        data.append({'Group': '非消费者', 'Dimension': '感知食品安全', 'Score': val})
    for val in non_int:
        data.append({'Group': '非消费者', 'Dimension': '未来购买意愿', 'Score': val})
        
    df_compare = pd.DataFrame(data)
    
    # Plot
    plt.figure(figsize=(10, 6))
    sns.barplot(data=df_compare, x='Dimension', y='Score', hue='Group', palette='Set2', errorbar='sd')
    plt.title('认知鸿沟分析: 消费者 vs 非消费者')
    plt.ylim(1, 5.5)
    plt.ylabel('得分 (1-5分)')
    plt.xlabel('感知维度')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/perception_gap_analysis.png')
    plt.close()
    
    # Statistical Test (T-test)
    dims = ['感知便利性', '感知食品安全', '未来购买意愿']
    print("T-Test Results:")
    stats_results = []
    for dim in dims:
        a = df_compare[(df_compare['Group']=='消费者') & (df_compare['Dimension']==dim)]['Score']
        b = df_compare[(df_compare['Group']=='非消费者') & (df_compare['Dimension']==dim)]['Score']
        t_stat, p_val = stats.ttest_ind(a.dropna(), b.dropna(), equal_var=False)
        res = {'Dimension': dim, 'T-Statistic': t_stat, 'P-Value': p_val, 'Significance': '***' if p_val < 0.001 else '**' if p_val < 0.01 else '*' if p_val < 0.05 else 'ns'}
        stats_results.append(res)
        print(res)
        
    pd.DataFrame(stats_results).to_csv(f'{OUTPUT_DIR}/ttest_results.csv', index=False)

def compare_demographics(df_cons, df_non):
    print("--- Comparing Demographics ---")
    
    # Gender
    # Find gender col
    g_col_a = [c for c in df_cons.columns if '性别' in c][0]
    g_col_b = [c for c in df_non.columns if '性别' in c][0]
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Gender Distribution
    g_a = df_cons[g_col_a].value_counts(normalize=True).rename('消费者')
    g_b = df_non[g_col_b].value_counts(normalize=True).rename('非消费者')
    g_df = pd.concat([g_a, g_b], axis=1).fillna(0)
    
    g_df.plot(kind='bar', ax=axes[0], color=['#66c2a5', '#fc8d62'])
    axes[0].set_title('性别分布')
    axes[0].set_ylabel('比例')
    axes[0].tick_params(axis='x', rotation=0)
    
    # Income Distribution
    i_col_a = [c for c in df_cons.columns if '收入' in c][0]
    i_col_b = [c for c in df_non.columns if '收入' in c][0]
    
    i_a = df_cons[i_col_a].value_counts(normalize=True).rename('消费者')
    i_b = df_non[i_col_b].value_counts(normalize=True).rename('非消费者')
    # Sort index if possible (A, B, C, D)
    i_df = pd.concat([i_a, i_b], axis=1).sort_index().fillna(0)
    
    i_df.plot(kind='bar', ax=axes[1], color=['#66c2a5', '#fc8d62'])
    axes[1].set_title('收入分布')
    axes[1].tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/demographic_comparison.png')
    plt.close()

def analyze_barriers(df_non):
    print("--- Analyzing Barriers (Non-Consumers) ---")
    
    col_name = [c for c in df_non.columns if '至今未购买' in c][0]
    
    all_reasons = []
    for val in df_non[col_name].dropna():
        if isinstance(val, str):
            val = val.replace('(跳过)', '')
            items = val.split('|') # Common separator
            # Remove "A." "B." etc. for cleaner plot if needed, but let's keep for now or clean simple
            # items_clean = [item.split('.', 1)[1] if '.' in item else item for item in items]
            all_reasons.extend(items)
            
    if not all_reasons:
        all_reasons = df_non[col_name].dropna().tolist()
        
    counts = pd.Series(all_reasons).value_counts()
    
    # Plot Pareto
    plt.figure(figsize=(10, 6))
    sns.barplot(x=counts.values, y=counts.index, palette='Reds_r')
    plt.title('非消费者主要购买阻碍因素')
    plt.xlabel('频数')
    plt.ylabel('阻碍因素')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/barrier_analysis.png')
    plt.close()
    
    counts.to_csv(f'{OUTPUT_DIR}/barrier_counts.csv')

if __name__ == "__main__":
    df_cons, df_non = load_data()
    compare_perception(df_cons, df_non)
    compare_demographics(df_cons, df_non)
    analyze_barriers(df_non)
    print(f"Comparison analysis complete. Check '{OUTPUT_DIR}'")

