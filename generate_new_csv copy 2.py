import pandas as pd
import pymysql
import os
from datetime import datetime
import re

def connect_to_database():
    """连接到MySQL数据库"""
    try:
        connection = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='20020316',
            database='book_share',
            charset='utf8mb4'  # 使用utf8mb4字符集
        )
        print("成功连接到数据库")
        return connection
    except Exception as e:
        print(f"数据库连接失败: {e}")
        return None

def normalize_title(title):
    """标准化书名以便比较"""
    if pd.isna(title):
        return ""
    # 转换为小写
    title = str(title).lower()
    # 移除多余空格
    title = ' '.join(title.split())
    # 移除常见的标点符号差异
    title = re.sub(r'[^\w\s]', '', title)
    return title

def get_existing_books(connection, book_names):
    """批量获取已存在的书籍（使用标准化标题匹配）"""
    if not book_names:
        return set()
    
    cursor = connection.cursor()
    
    # 获取数据库中的所有书籍标题
    query = "SELECT DISTINCT title FROM books"
    cursor.execute(query)
    db_titles = [row[0] for row in cursor.fetchall()]
    
    # 标准化数据库中的标题
    normalized_db_titles = {normalize_title(title): title for title in db_titles}
    
    # 标准化输入的书名并进行匹配
    normalized_input_titles = {normalize_title(name): name for name in book_names}
    
    # 找到匹配的书名
    matched_books = set()
    for norm_input_title, original_input_title in normalized_input_titles.items():
        if norm_input_title in normalized_db_titles:
            matched_books.add(original_input_title)  # 添加原始标题
    
    cursor.close()
    return matched_books

def find_intersection_and_save(input_csv_path, output_csv_path):
    """找出交集并保存到新CSV文件"""
    print(f"开始处理大CSV文件: {input_csv_path}")
    
    # 连接数据库
    connection = connect_to_database()
    if not connection:
        print("无法连接到数据库，程序退出")
        return
    
    try:
        # 先读取CSV文件的头部，获取列名
        print("正在读取CSV文件头部...")
        df_header = pd.read_csv(input_csv_path, nrows=0)  # 只读取头部
        print(f"CSV文件包含以下列: {list(df_header.columns)}")
        
        # 检查必需的列
        required_columns = ['book_name', 'user_name', 'comment', 'star', 'date', 'vote_count']
        missing_columns = [col for col in required_columns if col not in df_header.columns]
        if missing_columns:
            print(f"❌ 缺少必需的列: {missing_columns}")
            return
        
        # 获取数据文件中所有的唯一书名（使用chunk处理大文件）
        print("正在扫描CSV文件以获取所有唯一书名...")
        unique_book_names = set()
        
        chunk_size = 10000  # 每次处理10000行
        for chunk in pd.read_csv(input_csv_path, chunksize=chunk_size):
            chunk_books = chunk['book_name'].dropna().unique()
            unique_book_names.update(chunk_books)
        
        print(f"数据文件中共发现 {len(unique_book_names)} 个不同的书籍名称")
        
        # 查询数据库中已存在的书籍
        print("正在查询数据库中已存在的书籍...")
        existing_books_set = get_existing_books(connection, list(unique_book_names))
        print(f"数据库中已存在 {len(existing_books_set)} 本书籍")
        
        # 计算交集
        intersection_books = unique_book_names.intersection(existing_books_set)
        print(f"交集书籍数量: {len(intersection_books)}")
        
        if len(intersection_books) == 0:
            print("❌ 数据文件中没有任何存在于数据库的书籍")
            print("💡 建议先向数据库中添加一些书籍数据，或使用其他数据文件进行处理")
            return
        
        # 显示交集书籍
        print(f"\n=== 交集书籍列表 ({len(intersection_books)} 本) ===")
        for i, book in enumerate(list(intersection_books)[:20], 1):  # 只显示前20本
            print(f"{i}. {book}")
        if len(intersection_books) > 20:
            print(f"... 还有 {len(intersection_books) - 20} 本书")
        
        # 询问用户是否继续
        print(f"\n即将从大文件中提取 {len(intersection_books)} 本书的相关数据...")
        response = input("是否继续执行？(y/N): ")
        if response.lower() != 'y':
            print("用户取消了操作")
            return
        
        # 从原始CSV中提取包含交集书籍的行
        print("正在提取交集书籍的数据...")
        extracted_rows = []
        
        # 使用chunk处理大文件
        for chunk in pd.read_csv(input_csv_path, chunksize=chunk_size):
            # 筛选出book_name在交集中的行
            filtered_chunk = chunk[chunk['book_name'].isin(intersection_books)]
            if not filtered_chunk.empty:
                extracted_rows.append(filtered_chunk)
        
        if not extracted_rows:
            print("❌ 没有找到符合条件的行")
            return
        
        # 合并所有提取的行
        final_df = pd.concat(extracted_rows, ignore_index=True)
        
        # 保存到新CSV文件
        final_df.to_csv(output_csv_path, index=False, encoding='utf-8')
        
        print(f"\n✅ 提取完成！")
        print(f"原始文件行数: {sum(1 for _ in open(input_csv_path)) - 1}")  # 减去标题行
        print(f"提取后文件行数: {len(final_df)}")
        print(f"输出文件路径: {output_csv_path}")
        
        # 显示统计信息
        print(f"\n📊 统计信息:")
        print(f"   总记录数: {len(final_df)}")
        print(f"   涉及不同书籍数: {final_df['book_name'].nunique()}")
        print(f"   涉及不同用户数: {final_df['user_name'].nunique()}")
        
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        connection.close()
        print("数据库连接已关闭")

if __name__ == "__main__":
    input_csv_path = "douban_book2.csv"  # 输入的大CSV文件路径
    output_csv_path = "filtered_douban_book2.csv"  # 输出的小CSV文件路径
    
    find_intersection_and_save(input_csv_path, output_csv_path)