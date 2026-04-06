import pandas as pd

def analyze_duplicate_nicknames(csv_file_path):
    """分析CSV文件中重复的昵称"""
    print(f"正在分析CSV文件: {csv_file_path}")
    
    # 读取CSV文件
    df = pd.read_csv(csv_file_path)
    
    # 检查是否存在user_name列
    if 'user_name' not in df.columns:
        print("❌ CSV文件中没有找到'user_name'列")
        print(f"CSV文件包含以下列: {list(df.columns)}")
        return
    
    print(f"CSV文件包含 {len(df)} 行数据")
    
    # 统计昵称出现次数
    nickname_counts = df['user_name'].value_counts()
    
    # 找出重复的昵称（出现次数大于1的）
    duplicate_nicknames = nickname_counts[nickname_counts > 1]
    
    print(f"\n📊 总体统计:")
    print(f"   不同昵称总数: {len(nickname_counts)}")
    print(f"   重复昵称数量: {len(duplicate_nicknames)}")
    print(f"   总记录数: {len(df)}")
    
    if len(duplicate_nicknames) > 0:
        print(f"\n🔍 重复昵称详情:")
        print(f"   {'昵称':<30} {'出现次数':<10}")
        print("-" * 40)
        
        # 显示重复次数最多的前20个昵称
        top_duplicates = duplicate_nicknames.head(20)
        for nickname, count in top_duplicates.items():
            print(f"   {str(nickname):<30} {count:<10}")
        
        if len(duplicate_nicknames) > 20:
            print(f"   ... 还有 {len(duplicate_nicknames) - 20} 个重复昵称")
        
        print(f"\n📈 重复昵称分布:")
        counts_summary = duplicate_nicknames.value_counts().sort_index(ascending=False)
        for count, num_users in counts_summary.items():
            print(f"   出现{count}次的昵称有 {num_users} 个")
        
        # 统计总的重复记录数量
        total_duplicate_records = duplicate_nicknames.sum() - len(duplicate_nicknames)
        print(f"\n📈 重复记录统计:")
        print(f"   总共 {total_duplicate_records} 条记录涉及重复昵称")
        
    else:
        print(f"\n✅ 没有发现重复的昵称!")
    
    # 显示一些统计信息
    print(f"\n📈 昵称出现次数分布:")
    count_distribution = nickname_counts.value_counts().head(10)
    for count, freq in count_distribution.items():
        print(f"   出现{count}次的昵称数量: {freq}")

def analyze_duplicate_entries(csv_file_path):
    """分析CSV文件中的完全重复记录"""
    print(f"\n🔍 分析完全重复的记录...")
    
    # 读取CSV文件
    df = pd.read_csv(csv_file_path)
    
    # 检查完全重复的行
    duplicated_rows = df.duplicated()
    total_duplicated = duplicated_rows.sum()
    
    print(f"   完全重复的记录数: {total_duplicated}")
    
    if total_duplicated > 0:
        # 找出重复的行
        duplicate_entries = df[df.duplicated(keep=False)].sort_values(by=list(df.columns))
        print(f"   重复记录预览:")
        print(duplicate_entries.head(10))
    
    return total_duplicated

def show_top_nicknames(csv_file_path, top_n=10):
    """显示出现次数最多的前N个昵称"""
    print(f"\n🏆 出现次数最多的前{top_n}个昵称:")
    
    # 读取CSV文件
    df = pd.read_csv(csv_file_path)
    
    # 统计昵称出现次数并排序
    nickname_counts = df['user_name'].value_counts()
    
    # 显示前N个出现次数最多的昵称
    top_nicknames = nickname_counts.head(top_n)
    
    print(f"   {'排名':<4} {'昵称':<30} {'出现次数':<10}")
    print("-" * 46)
    
    for rank, (nickname, count) in enumerate(top_nicknames.items(), 1):
        print(f"   {rank:<4} {str(nickname):<30} {count:<10}")

if __name__ == "__main__":
    csv_file_path = "filtered_douban_book2_with_ids.csv"  # 您的CSV文件路径
    
    # 分析重复昵称
    analyze_duplicate_nicknames(csv_file_path)
    
    # 分析完全重复记录
    analyze_duplicate_entries(csv_file_path)
    
    # 显示出现次数最多的昵称
    show_top_nicknames(csv_file_path, top_n=20)