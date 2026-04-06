import pandas as pd
import pymysql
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

def get_all_books_with_normalized_titles(connection):
    """获取数据库中所有书籍及其标准化标题"""
    cursor = connection.cursor()
    
    query = """
    SELECT id, title, rating_avg
    FROM books
    ORDER BY title
    """
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        
        # 创建标准化标题到原始标题和ID的映射
        normalized_to_original = {}
        for book_id, title, rating_avg in results:
            norm_title = normalize_title(title)
            if norm_title not in normalized_to_original:
                normalized_to_original[norm_title] = []
            normalized_to_original[norm_title].append((book_id, title, rating_avg))
        
        cursor.close()
        return normalized_to_original
    
    except Exception as e:
        print(f"查询书籍数据时出错: {e}")
        cursor.close()
        return {}

def get_best_matching_books(db_books_normalized, csv_book_names):
    """获取CSV中每个书名在数据库中最匹配的书籍ID"""
    book_name_to_id = {}
    
    for csv_book_name in csv_book_names:
        if pd.isna(csv_book_name):
            continue
            
        # 标准化CSV中的书名
        norm_csv_name = normalize_title(csv_book_name)
        
        # 直接匹配
        if norm_csv_name in db_books_normalized:
            # 获取评分最高的书籍
            best_match = max(db_books_normalized[norm_csv_name], key=lambda x: x[2])
            book_name_to_id[csv_book_name] = best_match[0]  # 返回ID
        else:
            # 尝试模糊匹配（可以扩展此逻辑以支持更复杂的匹配）
            best_match = None
            best_score = 0
            
            for norm_db_name, book_list in db_books_normalized.items():
                # 计算相似度分数（简化版，可以根据需要改进）
                if norm_csv_name in norm_db_name or norm_db_name in norm_csv_name:
                    score = min(len(norm_csv_name), len(norm_db_name))  # 简单的匹配分数
                    if score > best_score:
                        best_match = max(book_list, key=lambda x: x[2])  # 选择评分最高的
                        best_score = score
            
            if best_match:
                book_name_to_id[csv_book_name] = best_match[0]
    
    return book_name_to_id

def replace_book_names_with_ids(input_csv_path, output_csv_path):
    """将CSV文件中的book_name替换为book_id"""
    print(f"开始处理CSV文件: {input_csv_path}")
    
    # 连接数据库
    connection = connect_to_database()
    if not connection:
        print("无法连接到数据库，程序退出")
        return
    
    try:
        # 读取CSV文件
        print("正在读取CSV文件...")
        df = pd.read_csv(input_csv_path)
        
        print(f"CSV文件包含以下列: {list(df.columns)}")
        print(f"CSV文件共有 {len(df)} 行记录")
        
        # 检查必需的列
        if 'book_name' not in df.columns:
            print("❌ CSV文件缺少 'book_name' 列")
            return
        
        # 获取所有唯一的书名
        unique_book_names = df['book_name'].dropna().unique().tolist()
        print(f"CSV文件中包含 {len(unique_book_names)} 个不同的书籍名称")
        
        # 获取数据库中所有书籍的标准化标题
        print("正在从数据库获取所有书籍信息...")
        db_books_normalized = get_all_books_with_normalized_titles(connection)
        print(f"数据库中共有 {len(db_books_normalized)} 个不同的标准化书名")
        
        # 获取最佳匹配
        print("正在匹配CSV中的书名与数据库...")
        book_name_to_id = get_best_matching_books(db_books_normalized, unique_book_names)
        
        print(f"成功建立 {len(book_name_to_id)} 个书籍ID映射")
        
        # 替换book_name列为book_id列
        print("正在替换book_name为book_id...")
        df['book_id'] = df['book_name'].map(book_name_to_id)
        
        # 统计未能找到ID的记录
        missing_id_count = df['book_id'].isna().sum()
        if missing_id_count > 0:
            print(f"⚠️  有 {missing_id_count} 条记录未能找到对应的book_id")
            # 显示未能找到ID的书籍
            missing_records = df[df['book_id'].isna()]
            unique_missing_books = missing_records['book_name'].unique()
            print(f"   未能找到ID的不同书籍: {unique_missing_books[:10].tolist()}")  # 显示前10个
            if len(unique_missing_books) > 10:
                print(f"... 还有 {len(unique_missing_books) - 10} 本不同的书")
        else:
            print("✅ 所有记录都成功匹配到book_id")
        
        # 删除原来的book_name列
        df = df.drop(columns=['book_name'])
        
        # 确保book_id是整型（对于无法匹配的设置为-1或删除）
        df['book_id'] = df['book_id'].fillna(-1).astype(int)
        
        # 可选：删除book_id为-1的记录（即未匹配成功的记录）
        initial_count = len(df)
        df = df[df['book_id'] != -1]
        removed_count = initial_count - len(df)
        if removed_count > 0:
            print(f"已删除 {removed_count} 条未匹配成功的记录")
        
        # 重新排列列的顺序，将book_id放在前面
        cols = df.columns.tolist()
        cols.insert(0, cols.pop(cols.index('book_id')))  # 将book_id移到第一位
        df = df[cols]
        
        # 保存到新CSV文件
        print(f"正在保存处理后的数据到: {output_csv_path}")
        df.to_csv(output_csv_path, index=False, encoding='utf-8')
        
        print(f"\n✅ 处理完成！")
        print(f"输出文件路径: {output_csv_path}")
        print(f"原始记录数: {initial_count}")
        print(f"最终记录数: {len(df)}")
        print(f"删除的未匹配记录数: {removed_count}")
        
        # 显示统计信息
        print(f"\n📊 统计信息:")
        print(f"   最终总记录数: {len(df)}")
        print(f"   涉及不同书籍ID数: {df['book_id'].nunique()}")
        print(f"   涉及不同用户数: {df['user_name'].nunique()}")
        
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        connection.close()
        print("数据库连接已关闭")

if __name__ == "__main__":
    input_csv_path = "filtered_douban_book2.csv"  # 输入的过滤后CSV文件路径
    output_csv_path = "filtered_douban_book2_with_ids.csv"  # 输出的带ID的CSV文件路径
    
    replace_book_names_with_ids(input_csv_path, output_csv_path)