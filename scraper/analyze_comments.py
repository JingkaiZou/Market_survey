import pandas as pd
import jieba
from snownlp import SnowNLP
from collections import Counter
import re
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os

# 适配macOS环境下的中文字体
# 设置全局字体为自带的中文字体：通常 'Arial Unicode MS' 或 'PingFang SC' 最为妥当
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang HK', 'Heiti TC', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False # 解决可能会出现的坐标轴负号显示不正常的问题

# Set display options
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 1000)

def analyze_comments(file_path):
    print(f"Loading data from {file_path}...")
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    print(f"Original record count: {len(df)}")

    # 1. Data Cleaning
    # Remove duplicates
    df.drop_duplicates(subset=['content'], inplace=True)
    # Remove empty content
    df.dropna(subset=['content'], inplace=True)
    # Remove short comments (length < 5)
    df = df[df['content'].apply(lambda x: len(str(x)) > 5)]
    # Remove default/system comments (heuristic)
    invalid_patterns = ['默认好评', '系统默认', '此用户没有填写评价']
    for pattern in invalid_patterns:
        df = df[~df['content'].str.contains(pattern, na=False)]

    print(f"Record count after cleaning: {len(df)}")

    # 2. Sentiment Analysis
    print("Performing sentiment analysis...")
    def get_sentiment(text):
        try:
            s = SnowNLP(text)
            return s.sentiments
        except:
            return 0.5

    df['sentiment_score'] = df['content'].apply(get_sentiment)

    # Classify sentiment
    def classify_sentiment(score):
        if score >= 0.6:
            return '正面情绪'
        elif score <= 0.4:
            return '负面情绪'
        else:
            return '中性情绪'

    df['sentiment_label'] = df['sentiment_score'].apply(classify_sentiment)

    # Sentiment statistics
    sentiment_counts = df['sentiment_label'].value_counts()
    print("\n--- Sentiment Distribution ---")
    print(sentiment_counts)
    print("\nSentiment Percentage:")
    print(sentiment_counts / len(df) * 100)
    
    # Save sentiment pie chart
    plt.figure(figsize=(6, 6),dpi=600)
    plt.pie(sentiment_counts, labels=sentiment_counts.index, autopct='%1.1f%%', colors=['#66b3ff','#ff9999','#99ff99'])
    plt.title('评论情感分布')
    plt.savefig('scraper/sentiment_distribution.png')
    print("Saved sentiment distribution plot to scraper/sentiment_distribution.png")
    plt.close()


    # 3. Word Frequency Analysis (Jieba)
    print("\nPerforming word frequency analysis...")
    
    # Basic stopwords list
    stopwords = set([
        '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', 
        '会', '着', '没有', '看', '好', '自己', '这', '那', '有', '因为', '这个', '那个', '觉得', '就是', '但是', '还是', '只有', '虽然',
        '买', '吃', '味道', '口感', '感觉', '预制', '菜', '真的', '非常', '比较', '不过', '还是', '有点', '一点', '什么', '可以', '不错',
        '东西', '收到', '包装', '物流', '快递', '商家', '客服', '购买', '一次', '已经', '为了', '如果', '而且', '所以', '以及', '即使', '或者'
    ])

    all_words = []
    positive_words = []
    negative_words = []

    for index, row in df.iterrows():
        content = str(row['content'])
        # Remove non-chinese characters for better word cloud quality (optional)
        content = re.sub(r'[^\u4e00-\u9fa5]', '', content)
        
        words = jieba.cut(content)
        cleaned_words = [word for word in words if len(word) > 1 and word not in stopwords]
        
        all_words.extend(cleaned_words)
        if row['sentiment_label'] == 'Positive':
            positive_words.extend(cleaned_words)
        elif row['sentiment_label'] == 'Negative':
            negative_words.extend(cleaned_words)

    # Top 20 Keywords Overall
    print("\n--- Top 20 Keywords (Overall) ---")
    print(Counter(all_words).most_common(20))

    # Top 20 Positive Keywords
    print("\n--- Top 20 Positive Keywords ---")
    print(Counter(positive_words).most_common(20))

    # Top 20 Negative Keywords
    print("\n--- Top 20 Negative Keywords ---")
    print(Counter(negative_words).most_common(20))
    
    # Generate WordCloud
    print("\nGenerating WordCloud...")
    font_path = '/System/Library/Fonts/STHeiti Medium.ttc'  # macOS standard font
    if not os.path.exists(font_path):
        # Fallback to another common font if STHeiti is missing
        font_path = '/System/Library/Fonts/PingFang.ttc'
    
    try:
        wc = WordCloud(
            font_path=font_path,
            width=800,
            height=600,
            background_color='white',
            max_words=100,
            stopwords=stopwords
        ).generate(' '.join(all_words))
        
        wc.to_file('scraper/wordcloud.png')
        print("Saved wordcloud to scraper/wordcloud.png")
    except Exception as e:
        print(f"Could not generate wordcloud: {e}")

    
    # Sample Negative Comments for Qualitative Analysis
    print("\n--- Sample Negative Comments (Lowest Sentiment Scores) ---")
    negative_samples = df.sort_values(by='sentiment_score').head(5)
    for i, row in negative_samples.iterrows():
        print(f"[{row['sentiment_score']:.4f}] {row['content']}")

if __name__ == "__main__":
    file_path = 'scraper/batch_comments_data_v2.csv'
    analyze_comments(file_path)
