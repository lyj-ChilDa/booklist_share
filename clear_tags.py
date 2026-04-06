import pymysql
import random
from collections import defaultdict

def connect_to_database():
    """连接到MySQL数据库"""
    try:
        connection = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='20020316',
            database='book_share',
            charset='utf8mb4',
            init_command="SET NAMES utf8mb4"
        )
        print("成功连接到数据库")
        return connection
    except Exception as e:
        print(f"数据库连接失败: {e}")
        return None

def get_excess_relations(connection):
    """
    获取需要删除的多余标签关系ID
    """
    cursor = connection.cursor()
    
    try:
        # 获取所有用户-书籍的标签关系，并按用户ID和书籍ID分组
        query = """
        SELECT id, user_id, book_id 
        FROM user_book_tags 
        ORDER BY user_id, book_id
        """
        cursor.execute(query)
        results = cursor.fetchall()
        
        # 按照用户ID和书籍ID分组存储关系ID
        user_book_groups = defaultdict(list)
        for relation_id, user_id, book_id in results:
            user_book_groups[(user_id, book_id)].append(relation_id)
        
        print(f"总共找到 {len(results)} 条用户书籍标签关系")
        print(f"共涉及 {len(user_book_groups)} 个用户-书籍组合")
        
        # 记录需要删除的关系ID
        relations_to_delete = []
        
        # 检查每个用户-书籍组合的标签数量
        for (user_id, book_id), relation_ids in user_book_groups.items():
            if len(relation_ids) > 5:
                print(f"用户 {user_id} 对书籍 {book_id} 有 {len(relation_ids)} 个标签，需要清理")
                
                # 随机选择5个要保留的关系ID
                kept_relations = random.sample(relation_ids, 5)
                
                # 其余的标记为删除
                for relation_id in relation_ids:
                    if relation_id not in kept_relations:
                        relations_to_delete.append(relation_id)
        
        print(f"总共需要删除 {len(relations_to_delete)} 条多余的关系")
        
        return relations_to_delete
        
    except Exception as e:
        print(f"获取多余标签关系时出现错误: {e}")
        return []
    finally:
        cursor.close()

def batch_delete_relations(connection, relations_to_delete, batch_size=10000):
    """
    分批删除关系，避免单次删除过多数据
    """
    cursor = connection.cursor()
    total_deleted = 0
    
    try:
        # 分批删除
        for i in range(0, len(relations_to_delete), batch_size):
            batch = relations_to_delete[i:i + batch_size]
            delete_query = "DELETE FROM user_book_tags WHERE id IN ({})".format(
                ','.join(['%s'] * len(batch))
            )
            
            cursor.execute(delete_query, batch)
            connection.commit()
            
            batch_deleted = cursor.rowcount
            total_deleted += batch_deleted
            
            print(f"已处理批次 {i//batch_size + 1}，本次删除 {batch_deleted} 条，累计删除 {total_deleted} 条")
        
        print(f"分批删除完成，总共删除了 {total_deleted} 条关系")
        
    except Exception as e:
        print(f"分批删除时出现错误: {e}")
        connection.rollback()
        raise
    finally:
        cursor.close()
    
    return total_deleted

def clean_excess_tags(connection):
    """
    检查user_book_tags表，如果某用户对某本书的标签数超过5个，
    则随机保留5个，删除多余的标签（优化版本，支持分批删除）
    """
    try:
        # 获取需要删除的关系ID
        relations_to_delete = get_excess_relations(connection)
        
        if not relations_to_delete:
            print("没有发现超过5个标签的用户-书籍组合，无需清理")
            return 0
        
        print(f"开始分批删除 {len(relations_to_delete)} 条多余的关系...")
        
        # 分批删除
        deleted_count = batch_delete_relations(connection, relations_to_delete)
        
        # 统计清理后的结果
        cursor = connection.cursor()
        try:
            cursor.execute("""
            SELECT MAX(cnt) as max_tags_per_user_book 
            FROM (
                SELECT user_id, book_id, COUNT(*) as cnt 
                FROM user_book_tags 
                GROUP BY user_id, book_id
            ) as counts
            """)
            max_count_result = cursor.fetchone()
            max_count = max_count_result[0] if max_count_result[0] else 0
            
            print(f"清理完成后，单个用户对单本书籍的最大标签数为: {max_count}")
            
            # 检查是否还有超过5个标签的组合
            cursor.execute("""
            SELECT COUNT(*) as excess_count
            FROM (
                SELECT user_id, book_id, COUNT(*) as tag_count 
                FROM user_book_tags 
                GROUP BY user_id, book_id 
                HAVING tag_count > 5
            ) as excess
            """)
            remaining_excess = cursor.fetchone()[0]
            
            if remaining_excess > 0:
                print(f"警告：仍有 {remaining_excess} 个用户-书籍组合标签数超过5个")
            else:
                print("所有用户-书籍组合的标签数均已不超过5个")
                
        finally:
            cursor.close()
        
        return deleted_count
        
    except Exception as e:
        print(f"清理标签时出现错误: {e}")
        return 0

def main():
    """主函数"""
    print("开始检查并清理user_book_tags表中的多余标签...")
    print("注意：由于数据量较大，将采用分批删除方式以避免卡顿")
    
    # 连接数据库
    connection = connect_to_database()
    if not connection:
        print("无法连接到数据库，程序退出")
        return
    
    try:
        # 执行清理操作
        deleted_count = clean_excess_tags(connection)
        
        print(f"\n清理完成! 总共删除了 {deleted_count} 条多余的标签关系")
        
        # 提供清理后的统计信息
        cursor = connection.cursor()
        
        try:
            # 统计当前标签分布
            cursor.execute("""
            SELECT COUNT(*) as total_relations 
            FROM user_book_tags
            """)
            total_relations = cursor.fetchone()[0]
            
            cursor.execute("""
            SELECT user_id, book_id, COUNT(*) as tag_count 
            FROM user_book_tags 
            GROUP BY user_id, book_id 
            ORDER BY tag_count DESC 
            LIMIT 5
            """)
            top_combinations = cursor.fetchall()
            
            print(f"\n当前总标签关系数: {total_relations}")
            print(f"标签数最多的前5个用户-书籍组合:")
            for user_id, book_id, count in top_combinations:
                print(f"  用户 {user_id}, 书籍 {book_id}: {count} 个标签")
                
        finally:
            cursor.close()
        
    except Exception as e:
        print(f"执行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        connection.close()
        print("数据库连接已关闭")

if __name__ == "__main__":
    # 设置随机种子以确保结果可重现（可选）
    # random.seed(42)
    
    main()