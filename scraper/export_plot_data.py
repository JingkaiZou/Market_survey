import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import os

OUTPUT_DIR = 'scraper/analysis_results'
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def load_data():
    return pd.read_csv('scraper/clean_consumers_final.csv')

def export_descriptive_stats(df):
    print("Exporting Descriptive Stats Data...")
    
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
    
    stats_data = []
    for group_name, cols in groups.items():
        valid_cols = [c for c in cols if c in df.columns]
        if valid_cols:
            mean_score = df[valid_cols].mean().mean()
            stats_data.append({'Dimension': group_name, 'Mean_Score': mean_score})
            
            # Export detailed distribution for each question in the group
            # Calculating mean and std for error bars
            detail_df = df[valid_cols].describe().T[['mean', 'std', 'min', '25%', '50%', '75%', 'max']]
            detail_df.index.name = 'Question'
            detail_df.reset_index(inplace=True)
            detail_df.to_csv(f'{OUTPUT_DIR}/plot_data_detail_{group_name}.csv', index=False)

    stats_df = pd.DataFrame(stats_data)
    stats_df.to_csv(f'{OUTPUT_DIR}/plot_data_overall_dimension_scores.csv', index=False)
    print(f"Saved plot_data_overall_dimension_scores.csv and details.")
    return groups

def export_regression_data(df, groups):
    print("Exporting Regression Analysis Data...")
    
    y_col = groups['Purchase_Intention']
    y = df[y_col].mean(axis=1)
    
    X = pd.DataFrame()
    X['Convenience'] = df[groups['Perceived_Convenience']].mean(axis=1)
    X['Health_Concern'] = df[groups['Health_Consciousness']].mean(axis=1)
    X['Perceived_Safety'] = df[groups['Perceived_Risk']].mean(axis=1)
    X['Social_Influence'] = df[groups['Social_Influence']].mean(axis=1)
    
    X = X.fillna(X.mean())
    y = y.fillna(y.mean())
    
    model = LinearRegression()
    model.fit(X, y)
    
    coef_df = pd.DataFrame({
        'Factor': X.columns,
        'Impact_Coefficient': model.coef_
    }).sort_values(by='Impact_Coefficient', ascending=False)
    
    coef_df.to_csv(f'{OUTPUT_DIR}/plot_data_regression_coef.csv', index=False)
    print("Saved plot_data_regression_coef.csv")
    return X

def export_clustering_data(X, n_clusters=3):
    print("Exporting Clustering Data...")
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    clusters = kmeans.fit_predict(X_scaled)
    
    X_clustered = X.copy()
    X_clustered['Cluster'] = clusters
    
    cluster_means = X_clustered.groupby('Cluster').mean()
    cluster_means.to_csv(f'{OUTPUT_DIR}/plot_data_cluster_centers.csv')
    print("Saved plot_data_cluster_centers.csv")

def export_fusion_data(survey_X):
    print("Exporting Fusion Data...")
    
    # Scraper Data Simulation (Fixed values based on report)
    scraper_data = {
        'Factor': ['Convenience', 'Health_Concern', 'Perceived_Safety', 'Social_Influence'],
        'Score': [4.5, 4.2, 2.5, 4.0],
        'Source': 'Web_Mining_Objective'
    }
    
    survey_means = survey_X.mean().reset_index()
    survey_means.columns = ['Factor', 'Score']
    survey_means['Source'] = 'Survey_Subjective'
    
    combined_df = pd.concat([pd.DataFrame(scraper_data), survey_means])
    combined_df.to_csv(f'{OUTPUT_DIR}/plot_data_fusion_gap.csv', index=False)
    print("Saved plot_data_fusion_gap.csv")

if __name__ == "__main__":
    if not os.path.exists('scraper/clean_consumers_final.csv'):
        print("Error: Cleaned data not found.")
    else:
        df = load_data()
        groups = export_descriptive_stats(df)
        X = export_regression_data(df, groups)
        export_clustering_data(X)
        export_fusion_data(X)
        print("\nAll data exported successfully to scraper/analysis_results/")
