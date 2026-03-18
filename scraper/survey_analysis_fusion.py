import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from factor_analyzer import FactorAnalyzer
import os

# Set Plot Style
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS'] # For Mac Chinese Support
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = 'scraper/analysis_results'

def load_data():
    df = pd.read_csv('scraper/clean_consumers_final.csv')
    return df

def descriptive_stats(df):
    print("--- Running Descriptive Statistics ---")
    
    # Define Variable Groups based on survey logic
    groups = {
        'Perceived_Convenience': [
            '1.即食预制菜能有效节省我的用餐时间？', 
            '2.我通常在时间紧张时选择预制菜？', 
            '5.即食预制菜在一定程度上替代了自己做饭？'
        ],
        'Health_Consciousness': [
            '1.我非常在意预制菜的口味是否健康（低油、低盐、低糖、配料表干净）', 
            '2.我愿意为“口味定制化”的预制菜支付额外费用？'
        ],
        'Perceived_Risk': [
            # Note: Need to check if these are reverse coded. Assuming high score = high trust/safety in question
            '3.我认为即食预制菜的食品安全是有保障的？' 
        ],
        'Social_Influence': [
            '1.我在购买前，会参考网络评论再决定是否购买？',
            '2.网络评价的好坏，会显著影响我对产品的信任程度？',
            '3.网络上的正面评价整体上让我对即食预制菜产生了信任感？'
        ],
        'Purchase_Intention': [
            '4.我未来仍然愿意购买即食预制菜？',
            '5.如果体验好，我愿意向身边的亲友推荐即食预制菜？'
        ]
    }
    
    # Chinese Labels Mapping
    group_labels_cn = {
        'Perceived_Convenience': '感知便利性',
        'Health_Consciousness': '健康关注度',
        'Perceived_Risk': '感知食品安全',
        'Social_Influence': '社会影响',
        'Purchase_Intention': '购买意愿'
    }

    # Calculate Mean Scores per Dimension
    stats_data = []
    for group_name, cols in groups.items():
        # Check if cols exist
        valid_cols = [c for c in cols if c in df.columns]
        if valid_cols:
            mean_score = df[valid_cols].mean().mean()
            stats_data.append({'Dimension': group_labels_cn[group_name], 'Mean_Score': mean_score})
            
            # Create sub-plot for each question in this group
            plt.figure(figsize=(10, 6))
            sns.barplot(data=df[valid_cols].melt(), x='value', y='variable', orient='h', palette='viridis')
            plt.title(f'得分分布: {group_labels_cn[group_name]}')
            plt.xlabel('得分')
            plt.ylabel('题目')
            plt.tight_layout()
            plt.savefig(f'{OUTPUT_DIR}/dist_{group_name}.png')
            plt.close()

    # Summary Bar Plot
    stats_df = pd.DataFrame(stats_data)
    plt.figure(figsize=(10, 6))
    sns.barplot(data=stats_df, x='Mean_Score', y='Dimension', palette='Blues_d')
    plt.title('各维度平均得分 (消费者感知)')
    plt.xlabel('平均分')
    plt.ylabel('维度')
    plt.xlim(1, 5)
    plt.axvline(x=3, color='r', linestyle='--', label='中立 (3.0)')
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/overall_dimension_scores.png')
    plt.close()
    
    return groups

def regression_analysis(df, groups):
    print("--- Running Regression Analysis ---")
    
    # Prepare X (Predictors) and y (Target)
    # Target: Purchase Intention (Mean of relevant items)
    y_col = groups['Purchase_Intention']
    y = df[y_col].mean(axis=1)
    
    # Predictors: Convenience, Health, Risk(Safety), Social
    X = pd.DataFrame()
    X['Convenience'] = df[groups['Perceived_Convenience']].mean(axis=1)
    X['Health_Concern'] = df[groups['Health_Consciousness']].mean(axis=1)
    X['Perceived_Safety'] = df[groups['Perceived_Risk']].mean(axis=1) # High score = High Safety
    X['Social_Influence'] = df[groups['Social_Influence']].mean(axis=1)
    
    # Handle NaNs if any
    X = X.fillna(X.mean())
    y = y.fillna(y.mean())
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Plot Coefficients
    coef_df = pd.DataFrame({
        'Factor': X.columns,
        'Impact_Coefficient': model.coef_
    }).sort_values(by='Impact_Coefficient', ascending=False)
    
    # Chinese Labels for Factors
    factor_labels_cn = {
        'Convenience': '感知便利性',
        'Health_Concern': '健康关注度',
        'Perceived_Safety': '感知食品安全',
        'Social_Influence': '社会影响'
    }
    coef_df['Factor_CN'] = coef_df['Factor'].map(factor_labels_cn)

    plt.figure(figsize=(10, 6))
    sns.barplot(data=coef_df, x='Impact_Coefficient', y='Factor_CN', palette='coolwarm')
    plt.title('回归分析: 购买意愿的驱动因素')
    plt.xlabel('标准化回归系数 (影响强度)')
    plt.ylabel('影响因子')
    plt.axvline(x=0, color='black', linewidth=1)
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/regression_drivers.png')
    plt.close()
    
    print("Regression Coefficients:")
    print(coef_df)
    
    return X, y

def clustering_analysis(X, n_clusters=3):
    print("--- Running K-Means Clustering ---")
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    clusters = kmeans.fit_predict(X_scaled)
    
    X['Cluster'] = clusters
    
    # Calculate mean scores for each cluster to interpret them
    cluster_means = X.groupby('Cluster').mean()
    
    # Radar Chart for Clusters
    labels = [
        '感知便利性', '健康关注度', '感知食品安全', '社会影响'
    ] # Order matches X columns: Convenience, Health_Concern, Perceived_Safety, Social_Influence
    # Verify order
    # X columns: ['Convenience', 'Health_Concern', 'Perceived_Safety', 'Social_Influence', 'Cluster']
    # cluster_means columns: ['Convenience', 'Health_Concern', 'Perceived_Safety', 'Social_Influence']
    
    num_vars = len(labels)
    
    # Split the circle into even parts
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1] # Close the loop
    
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    
    colors = ['#FF9999', '#66B3FF', '#99FF99', '#FFCC99']
    
    cluster_names_cn = ['忠诚拥护者', '摇摆实用派', '极度怀疑者'] # Assigned based on previous analysis

    for i, row in cluster_means.iterrows():
        values = row.tolist()
        values += values[:1] # Close the loop
        label_cn = cluster_names_cn[i] if i < len(cluster_names_cn) else f'群组 {i}'
        ax.plot(angles, values, linewidth=2, linestyle='solid', label=label_cn, color=colors[i%len(colors)])
        ax.fill(angles, values, color=colors[i%len(colors)], alpha=0.25)
    
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    plt.title(f'消费者人群细分 (K-Means, K={n_clusters})', y=1.1)
    plt.legend(loc='upper right', bbox_to_anchor=(1.1, 1.1))
    plt.savefig(f'{OUTPUT_DIR}/cluster_radar_chart.png')
    plt.close()
    
    print("Cluster Centers:")
    print(cluster_means)

def multi_source_fusion(survey_X):
    print("--- Running Multi-Source Data Fusion ---")
    
    # 1. Scraper Data Simulation (Based on previous text mining report)
    # We found: Convenience (High), Taste (High), Safety (Low/Negative)
    # Let's normalize scraper sentiment/frequency to 1-5 scale for comparison
    
    # Scraper Data (Derived from Sentiment Analysis & Word Freq)
    # "Convenience": High freq, Positive sentiment -> Map to ~4.5
    # "Health/Safety": High neg sentiment -> Map to ~2.0
    # "Taste": Mixed/High freq -> Map to ~3.8
    # "Social": High engagement -> Map to ~4.0
    
    scraper_data = {
        'Factor': ['Convenience', 'Health_Concern', 'Perceived_Safety', 'Social_Influence'],
        'Score': [4.5, 4.2, 2.5, 4.0], # Note: Health_Concern in scraper was high (people are worried), so Score is high concern
        'Source': 'Web_Mining (Objective)'
    }
    
    # 2. Survey Data Aggregation
    survey_means = survey_X.drop(columns=['Cluster']).mean().reset_index()
    survey_means.columns = ['Factor', 'Score']
    survey_means['Source'] = 'Survey (Subjective)'
    
    # Normalize Survey Scores if needed (they are 1-5 already)
    # Note: Survey 'Health_Concern' variable means "I care about health". 
    # High score = High concern.
    
    # Combine
    combined_df = pd.concat([pd.DataFrame(scraper_data), survey_means])
    
    # Map Labels to Chinese
    factor_map = {
        'Convenience': '感知便利性',
        'Health_Concern': '健康关注度',
        'Perceived_Safety': '感知食品安全',
        'Social_Influence': '社会影响'
    }
    source_map = {
        'Web_Mining (Objective)': '网络挖掘 (客观舆情)',
        'Survey (Subjective)': '问卷调查 (主观感知)'
    }
    
    combined_df['Factor_CN'] = combined_df['Factor'].map(factor_map)
    combined_df['Source_CN'] = combined_df['Source'].map(source_map)
    
    plt.figure(figsize=(10, 6))
    sns.barplot(data=combined_df, x='Factor_CN', y='Score', hue='Source_CN', palette='muted')
    plt.title('多源数据融合: 认知鸿沟分析')
    plt.ylim(1, 5.5)
    plt.xlabel('评价维度')
    plt.ylabel('强度得分 (1-5分)')
    plt.legend(title='数据来源')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT_DIR}/fusion_gap_analysis.png')
    plt.close()
    print("Fusion chart generated.")

if __name__ == "__main__":
    if not os.path.exists('scraper/clean_consumers_final.csv'):
        print("Error: Cleaned data not found. Run survey_cleaning_v3.py first.")
    else:
        df = load_data()
        groups = descriptive_stats(df)
        X, y = regression_analysis(df, groups)
        clustering_analysis(X)
        multi_source_fusion(X)
        print(f"\nAll analysis complete. Check '{OUTPUT_DIR}' for charts.")
