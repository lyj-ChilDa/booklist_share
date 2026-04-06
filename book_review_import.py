import pandas as pd
import pymysql
import random
import string
from datetime import datetime
import re
from collections import defaultdict

def setup_django():
    """配置Django设置"""
    import os
    import django
    from django.conf import settings
    
    # 设置Django配置
    if not settings.configured:
        settings.configure(
            DEBUG=True,
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.mysql',
                    'NAME': 'book_share',
                    'USER': 'root',
                    'PASSWORD': '20020316',
                    'HOST': 'localhost',
                    'PORT': '3306',
                    'OPTIONS': {
                        'charset': 'utf8mb4',
                    },
                }
            },
            INSTALLED_APPS=[
                'django.contrib.contenttypes',
                'django.contrib.auth',
            ],
            USE_TZ=True,
            SECRET_KEY='your-secret-key-here'
        )
        django.setup()

def generate_random_string(length=10):
    """生成随机字符串"""
    letters = string.ascii_lowercase + string.digits
    return ''.join(random.choice(letters) for i in range(length))

def connect_to_database():
    """连接到MySQL数据库"""
    try:
        connection = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='20020316',
            database='book_share',
            charset='utf8mb4',  # 使用utf8mb4字符集
            init_command="SET NAMES utf8mb4"
        )
        print("成功连接到数据库")
        return connection
    except Exception as e:
        print(f"数据库连接失败: {e}")
        return None

def clean_nickname(nickname):
    """清理昵称，移除或替换特殊字符"""
    if pd.isna(nickname):
        return ""
    
    # 将nickname转换为字符串
    nickname = str(nickname)
    
    # 移除或替换可能导致问题的特殊字符
    # 保留字母、数字、中文字符、基本标点符号
    cleaned = re.sub(r'[^\w\u4e00-\u9fff\s\-_.,!?;:&()#@\'\"]', '_', nickname)
    
    # 限制长度
    if len(cleaned) > 100:  # 符合数据库中nickname字段的最大长度
        cleaned = cleaned[:100]
    
    return cleaned

def save_user_credentials(username, email, password):
    """保存用户凭据到文件"""
    with open('user_credentials.txt', 'a', encoding='utf-8') as f:
        f.write(f"用户名: {username}, 邮箱: {email}, 密码: {password}\n")

def save_user_tag_stats(user_tag_counts):
    """保存用户标签统计数据到文件"""
    with open('user_tag_statistics.txt', 'w', encoding='utf-8') as f:
        f.write("用户标签使用统计:\n")
        f.write("="*50 + "\n")
        for user_name, tag_counts in sorted(user_tag_counts.items()):
            f.write(f"用户: {user_name}\n")
            for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
                f.write(f"  标签 '{tag}': {count} 次\n")
            f.write("-"*30 + "\n")

def load_all_users(connection):
    """一次性从数据库加载所有用户"""
    cursor = connection.cursor()
    
    # 查询所有用户，包括ID和昵称
    query = "SELECT id, nickname FROM users"
    cursor.execute(query)
    results = cursor.fetchall()
    
    # 创建昵称到ID的映射字典
    nickname_to_id = {}
    for user_id, nickname in results:
        cleaned_nickname = clean_nickname(nickname)
        nickname_to_id[cleaned_nickname] = user_id
    
    cursor.close()
    print(f"已加载 {len(nickname_to_id)} 个现有用户")
    return nickname_to_id

def get_or_create_tag(connection, tag_name, existing_tags):
    """获取或创建标签（使用内存中的existing_tags）"""
    # 检查标签是否已存在于内存中
    if tag_name in existing_tags:
        tag_id = existing_tags[tag_name]
        # 更新使用次数，但不立即执行，而是稍后批量更新
        return tag_id
    else:
        # 创建新标签
        cursor = connection.cursor()
        
        insert_query = """
        INSERT INTO tags (name, usage_count, is_system, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s)
        """
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute(insert_query, (tag_name, 1, 0, current_time, current_time))
            connection.commit()
            tag_id = cursor.lastrowid
            print(f"创建新标签: {tag_name}")
            cursor.close()
            # 添加到内存中的existing_tags
            existing_tags[tag_name] = tag_id
            return tag_id
        except Exception as e:
            print(f"创建标签失败: {e}")
            cursor.close()
            return None

def load_existing_user_book_relations_keys_only(connection):
    """从数据库加载现有的用户-书籍关系键值到内存（仅键值）"""
    cursor = connection.cursor()
    # 只查询关键字段以减少内存占用
    query = "SELECT user_id, book_id FROM user_book_relations"
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    # 创建一个集合存储已存在的关系键值
    existing_relations = {(user_id, book_id) for user_id, book_id in results}
    print(f"已从数据库加载 {len(existing_relations)} 个用户-书籍关系键值到内存")
    return existing_relations

def load_existing_comments_keys_only(connection):
    """从数据库加载现有的评论键值到内存（仅键值）"""
    cursor = connection.cursor()
    # 只查询关键字段以减少内存占用
    query = "SELECT user_id, book_id, LEFT(content, 50) as content_preview FROM comments WHERE is_deleted = 0"
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    # 创建一个集合存储已存在的评论键值
    existing_comments = {(user_id, book_id, content_preview) for user_id, book_id, content_preview in results}
    print(f"已从数据库加载 {len(existing_comments)} 个评论键值到内存")
    return existing_comments

def load_existing_user_book_tags_keys_only(connection):
    """从数据库加载现有的用户-书籍-标签关系键值到内存（仅键值）"""
    cursor = connection.cursor()
    # 只查询关键字段以减少内存占用
    query = "SELECT user_id, book_id, tag_id FROM user_book_tags"
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    # 创建一个集合存储已存在的用户-书籍-标签关系键值
    existing_user_book_tags = {(user_id, book_id, tag_id) for user_id, book_id, tag_id in results}
    print(f"已从数据库加载 {len(existing_user_book_tags)} 个用户-书籍-标签关系键值到内存")
    return existing_user_book_tags

def load_existing_book_tags_keys_only(connection):
    """从数据库加载现有的书籍-标签关系键值到内存（仅键值）"""
    cursor = connection.cursor()
    # 只查询关键字段以减少内存占用
    query = "SELECT book_id, tag_id FROM book_tags"
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    # 创建一个集合存储已存在的书籍-标签关系键值
    existing_book_tags = {(book_id, tag_id) for book_id, tag_id in results}
    print(f"已从数据库加载 {len(existing_book_tags)} 个书籍-标签关系键值到内存")
    return existing_book_tags

def load_existing_tags(connection):
    """从数据库加载现有的标签到内存"""
    cursor = connection.cursor()
    query = "SELECT id, name FROM tags"
    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()
    
    # 创建一个字典存储标签名到ID的映射
    existing_tags = {name: tag_id for tag_id, name in results}
    print(f"已从数据库加载 {len(existing_tags)} 个标签到内存")
    return existing_tags

def process_batch_optimized(connection, batch_df, nickname_to_id, user_tag_counts, 
                          existing_relations, existing_comments, existing_user_book_tags, 
                          existing_book_tags, existing_tags):
    """处理一批数据（优化版：使用预先加载的用户映射和内存中的唯一性检查）"""
    records_processed = 0  # 记录实际处理的数据量
    records_skipped = 0    # 记录跳过的数据量
    skipped_users = set()  # 记录因用户不存在而跳过的用户
    
    # 收集批量插入的数据
    new_relations = []
    update_relations = []
    new_comments = []
    update_comments = []
    new_user_book_tags = []
    new_book_tags = []
    
    for index, row in batch_df.iterrows():
        try:
            # 获取用户名称
            user_name = str(row['user_name'])
            
            # 检查是否为[已注销]用户，如果是则跳过
            if user_name == '[已注销]' or user_name == '[已注销]':
                records_skipped += 1
                continue
            
            # 从预加载的映射中查找用户ID
            cleaned_user_name = clean_nickname(user_name)
            user_id = nickname_to_id.get(cleaned_user_name)
            
            if not user_id:
                # 记录未找到的用户，但不打印每条记录的信息
                skipped_users.add(cleaned_user_name)
                records_skipped += 1
                continue
            
            # 获取书籍ID
            book_id = int(row['book_id'])
            
            # 获取评论内容
            comment_content = str(row['comment']) if pd.notna(row['comment']) else ""
            
            # 获取评分（转换为十星制）
            star_rating = row['star']
            if pd.notna(star_rating) and star_rating != 'none':
                try:
                    rating = float(star_rating)
                except ValueError:
                    rating = None
            else:
                rating = None
            
            # 获取日期
            date_str = row['date']
            try:
                if pd.notna(date_str) and date_str != '':
                    # 尝试多种日期格式
                    for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%Y-%m-%d %H:%M:%S'):
                        try:
                            parsed_date = datetime.strptime(str(date_str), fmt).strftime('%Y-%m-%d')
                            break
                        except ValueError:
                            continue
                else:
                    parsed_date = datetime.now().strftime('%Y-%m-%d')
            except ValueError:
                parsed_date = datetime.now().strftime('%Y-%m-%d')
            
            # 获取点赞数
            like_count = int(row['vote_count']) if pd.notna(row['vote_count']) and str(row['vote_count']).isdigit() else 0
            
            # 获取标签
            tag_name = str(row['tag']) if pd.notna(row['tag']) else None
            
            # 统计用户标签使用情况
            if tag_name and pd.notna(tag_name):
                user_tag_counts[user_name][tag_name] += 1
            
            # 处理用户-书籍关系（阅读状态和评分）
            if rating or parsed_date:
                status = 'read'  # 默认状态为已读
                
                # 将评分转换为数据库中的格式（乘以2变成10分制）
                db_rating = rating * 2 if rating else None
                
                # 检查是否已存在关系（在内存中检查）
                relation_key = (user_id, book_id)
                
                if relation_key not in existing_relations:
                    # 收集新关系数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    new_relations.append((
                        user_id, book_id, status, db_rating, parsed_date, 
                        current_datetime, current_datetime
                    ))
                    # 添加到内存集合
                    existing_relations.add(relation_key)
                else:
                    # 收集更新关系数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    update_relations.append((db_rating, status, parsed_date, current_datetime, user_id, book_id))
            
            # 处理评论/书评（如果有评论内容）
            if comment_content and len(comment_content) > 0:
                # 检查是否已经存在相同的评论（在内存中检查）
                comment_key = (user_id, book_id, comment_content[:50])  # 减少内存占用
                
                if comment_key not in existing_comments:
                    # 收集新评论数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    new_comments.append((
                        user_id, book_id, comment_content, like_count, 
                        0, parsed_date, current_datetime  # is_deleted设为0（未删除）
                    ))
                    # 添加到内存集合
                    existing_comments.add(comment_key)
                else:
                    # 收集更新评论数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    update_comments.append((like_count, current_datetime, user_id, book_id, comment_content[:50]))
            
            # 处理标签（如果存在标签）
            if tag_name:
                # 获取或创建标签
                tag_id = get_or_create_tag(connection, tag_name, existing_tags)
                if not tag_id:
                    # 如果创建失败，则跳过标签处理
                    continue
                
                # 检查用户书籍标签关系是否已存在（在内存中检查）
                user_book_tag_key = (user_id, book_id, tag_id)
                
                if user_book_tag_key not in existing_user_book_tags:
                    # 收集新用户书籍标签关系数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    new_user_book_tags.append((user_id, book_id, tag_id, current_datetime))
                    # 添加到内存集合
                    existing_user_book_tags.add(user_book_tag_key)
                
                # 检查书籍标签关系是否已存在（在内存中检查）
                book_tag_key = (book_id, tag_id)
                
                if book_tag_key not in existing_book_tags:
                    # 收集新书籍标签关系数据
                    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    new_book_tags.append((book_id, tag_id, 'user_generated', current_datetime))
                    # 添加到内存集合
                    existing_book_tags.add(book_tag_key)
            
            records_processed += 1
            
        except Exception as e:
            print(f"处理第 {index} 行数据时出错: {str(e)}")
            records_skipped += 1
            continue
    
    # 执行批量插入和更新操作
    cursor = connection.cursor()
    
    try:
        # 批量插入用户-书籍关系
        if new_relations:
            insert_relation_query = """
            INSERT INTO user_book_relations 
            (user_id, book_id, status, rating, finish_date, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.executemany(insert_relation_query, new_relations)
        
        # 批量更新用户-书籍关系
        if update_relations:
            update_relation_query = """
            UPDATE user_book_relations 
            SET rating = %s, status = %s, finish_date = %s, updated_at = %s
            WHERE user_id = %s AND book_id = %s
            """
            cursor.executemany(update_relation_query, update_relations)
        
        # 批量插入评论
        if new_comments:
            insert_comment_query = """
            INSERT INTO comments 
            (user_id, book_id, content, like_count, is_deleted, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.executemany(insert_comment_query, new_comments)
        
        # 批量更新评论
        if update_comments:
            update_comment_query = """
            UPDATE comments 
            SET like_count = %s, updated_at = %s
            WHERE user_id = %s AND book_id = %s AND LEFT(content, 50) = %s
            """
            cursor.executemany(update_comment_query, update_comments)
        
        # 批量插入用户书籍标签关系
        if new_user_book_tags:
            insert_user_book_tag_query = """
            INSERT INTO user_book_tags (user_id, book_id, tag_id, created_at)
            VALUES (%s, %s, %s, %s)
            """
            cursor.executemany(insert_user_book_tag_query, new_user_book_tags)
        
        # 批量插入书籍标签关系
        if new_book_tags:
            insert_book_tag_query = """
            INSERT INTO book_tags (book_id, tag_id, source, created_at)
            VALUES (%s, %s, %s, %s)
            """
            cursor.executemany(insert_book_tag_query, new_book_tags)
        
        connection.commit()
        cursor.close()
        
    except Exception as e:
        print(f"批量操作出错: {e}")
        cursor.close()
        connection.rollback()
    
    return records_processed, records_skipped, skipped_users

def validate_data_import(connection):
    """验证数据导入是否成功"""
    cursor = connection.cursor()
    
    try:
        # 检查用户-书籍关系
        relation_query = "SELECT COUNT(*) FROM user_book_relations"
        cursor.execute(relation_query)
        relation_count = cursor.fetchone()[0]
        
        # 检查评论
        comment_query = "SELECT COUNT(*) FROM comments"
        cursor.execute(comment_query)
        comment_count = cursor.fetchone()[0]
        
        # 检查标签
        tag_query = "SELECT COUNT(*) FROM tags"
        cursor.execute(tag_query)
        tag_count = cursor.fetchone()[0]
        
        # 检查用户书籍标签关系
        user_book_tag_query = "SELECT COUNT(*) FROM user_book_tags"
        cursor.execute(user_book_tag_query)
        user_book_tag_count = cursor.fetchone()[0]
        
        # 检查书籍标签关系
        book_tag_query = "SELECT COUNT(*) FROM book_tags"
        cursor.execute(book_tag_query)
        book_tag_count = cursor.fetchone()[0]
        
        cursor.close()
        
        return {
            'relations_created': relation_count,
            'comments_created': comment_count,
            'tags_created': tag_count,
            'user_book_tags_created': user_book_tag_count,
            'book_tags_created': book_tag_count
        }
    except Exception as e:
        print(f"验证数据时出错: {e}")
        cursor.close()
        return None

def preview_comments(df, search_term, context_lines=5):
    """预览找到的评论内容及其上下文"""
    print(f"\n🔍 查找包含 '{search_term}' 的评论...")
    
    # 找到包含搜索词的所有索引
    matching_indices = df[df['comment'].str.contains(search_term, na=False)].index
    
    if len(matching_indices) == 0:
        print(f"❌ 未找到包含 '{search_term}' 的评论")
        return None
    
    print(f"找到 {len(matching_indices)} 个匹配的评论")
    
    # 显示第一个匹配项的上下文
    first_match_index = matching_indices[0]
    start_idx = max(0, first_match_index - context_lines)
    end_idx = min(len(df), first_match_index + context_lines + 1)
    
    print(f"\n📋 评论预览（索引 {start_idx} 到 {end_idx-1}）:")
    print("="*80)
    print(f"{'索引':<6} {'用户':<20} {'评论内容预览':<50}")
    print("-"*80)
    
    for idx in range(start_idx, end_idx):
        if idx < len(df):
            user_name = str(df.iloc[idx]['user_name'])[:18]  # 限制长度
            comment_preview = str(df.iloc[idx]['comment'])[:48]  # 限制长度
            marker = " >>> " if idx == first_match_index else "     "
            print(f"{marker}{idx:<3} {user_name:<20} {comment_preview:<50}")
    
    print("-"*80)
    print(f"↑ 箭头指向第一个匹配项（索引 {first_match_index}）")
    
    # 询问用户是否从这里开始导入
    confirm = input(f"\n是否从索引 {first_match_index} 开始导入？(y/N): ")
    if confirm.lower() == 'y':
        return first_match_index
    else:
        print("用户取消了从指定评论开始导入的操作")
        return None

def import_csv_data_new_format(csv_file_path, test_mode=True, start_from_comment=None):
    """导入新格式的数据到数据库（使用现有用户）"""
    print(f"开始{'测试' if test_mode else '正式'}导入新格式数据: {csv_file_path}")
    
    # 清空用户凭据文件（如果是首次运行）
    if test_mode or input("是否清空之前的用户凭据文件？(y/N): ").lower() == 'y':
        open('user_credentials.txt', 'w').close()
        open('user_tag_statistics.txt', 'w').close()
        print("已清空用户凭据文件和标签统计文件")
    
    # 连接数据库
    connection = connect_to_database()
    if not connection:
        print("无法连接到数据库，程序退出")
        return
    
    # 初始化用户标签计数器
    user_tag_counts = defaultdict(lambda: defaultdict(int))
    
    try:
        # 读取CSV文件 - 新格式（已包含book_id）
        print("正在读取CSV文件...")
        df = pd.read_csv(csv_file_path)
        
        # 显示数据结构
        print(f"数据文件包含以下列: {list(df.columns)}")
        print(f"数据文件共有 {len(df)} 行记录")
        
        # 检查必需的列
        required_columns = ['book_id', 'user_name', 'comment', 'star', 'date', 'vote_count', 'tag']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            print(f"❌ 缺少必需的列: {missing_columns}")
            return
        
        # 一次性加载数据库中的所有用户
        print("正在加载数据库中的所有用户...")
        nickname_to_id = load_all_users(connection)
        
        # 在内存中维护已存在的关系和评论键值（只保存必要部分）
        print("正在加载现有数据键值到内存...")
        existing_relations = load_existing_user_book_relations_keys_only(connection)
        existing_comments = load_existing_comments_keys_only(connection)
        existing_user_book_tags = load_existing_user_book_tags_keys_only(connection)
        existing_book_tags = load_existing_book_tags_keys_only(connection)
        existing_tags = load_existing_tags(connection)
        
        # 显示CSV中的用户与数据库中用户的匹配情况
        unique_users_in_csv = set(df['user_name'].dropna())
        matched_users = set()
        unmatched_users = set()
        
        for user_name in unique_users_in_csv:
            cleaned_user_name = clean_nickname(user_name)
            if cleaned_user_name in nickname_to_id:
                matched_users.add(user_name)
            else:
                unmatched_users.add(user_name)
        
        print(f"CSV中包含 {len(unique_users_in_csv)} 个不同的用户")
        print(f"其中 {len(matched_users)} 个用户已在数据库中存在")
        if unmatched_users:
            print(f"有 {len(unmatched_users)} 个用户不在数据库中")
            # 只显示前10个未匹配的用户
            if len(unmatched_users) <= 10:
                print(f"未匹配的用户: {list(unmatched_users)}")
            else:
                print(f"未匹配的用户示例: {list(unmatched_users)[:10]}...")
        
        # 如果指定了从特定评论内容开始
        if start_from_comment:
            start_index = preview_comments(df, start_from_comment)
            if start_index is not None:
                # 修改：从指定评论的下一个开始
                next_index = start_index + 1
                df = df.iloc[next_index:].reset_index(drop=True)
                print(f"✓ 已从索引 {next_index}（即匹配评论的下一条）开始截取数据，剩余 {len(df)} 条记录")
            else:
                print("❌ 未从指定评论开始导入，将从头开始处理")
        
        # 清理数据 - 只保留book_id和用户名称都不为空的行
        df = df.dropna(subset=['book_id', 'user_name'])
        
        print(f"数据文件中包含 {len(df)} 条记录")
        
        if test_mode:
            print(f"测试模式：处理前10条记录")
            df = df.head(10)
        
        # 分批处理
        batch_size = 5000  # 增大批处理大小以提高效率
        total_rows = len(df)
        
        total_processed = 0
        total_skipped = 0
        all_skipped_users = set()  # 记录所有跳过的用户
        
        for start_idx in range(0, len(df), batch_size):
            end_idx = min(start_idx + batch_size, len(df))
            batch_df = df.iloc[start_idx:end_idx]
            
            print(f"正在处理批次 {start_idx//batch_size + 1}: {start_idx+1}-{end_idx}/{total_rows}")
            
            processed, skipped, skipped_users_batch = process_batch_optimized(
                connection, 
                batch_df, 
                nickname_to_id, 
                user_tag_counts,
                existing_relations,
                existing_comments,
                existing_user_book_tags,
                existing_book_tags,
                existing_tags
            )
            total_processed += processed
            total_skipped += skipped
            all_skipped_users.update(skipped_users_batch)
            
            print(f"批次 {start_idx//batch_size + 1} 处理完成: 成功处理 {processed} 条，跳过 {skipped} 条")
            
            if test_mode:
                break  # 测试模式下只处理第一批
        
        # 保存用户标签统计
        save_user_tag_stats(user_tag_counts)
        
        print(f"\n📊 数据导入统计信息:")
        print(f"总计处理: {total_processed} 条记录")
        print(f"跳过记录: {total_skipped} 条")
        print(f"跳过用户数: {len(all_skipped_users)} 个")
        print(f"实际影响用户数: {len(set([user for user, _ in user_tag_counts.keys()]))} 个")
        
        # 验证数据导入
        print("\n=== 数据导入验证 ===")
        validation_results = validate_data_import(connection)
        if validation_results:
            print(f"用户-书籍关系数量: {validation_results['relations_created']}")
            print(f"评论数量: {validation_results['comments_created']}")
            print(f"标签数量: {validation_results['tags_created']}")
            print(f"用户书籍标签关系数量: {validation_results['user_book_tags_created']}")
            print(f"书籍标签关系数量: {validation_results['book_tags_created']}")
            
            # 判断测试是否成功
            if total_processed > 0:
                print("✅ 数据导入成功！")
                print(f"用户标签统计已保存到 user_tag_statistics.txt 文件中")
            else:
                print("❌ 数据导入失败！没有成功处理任何数据。")
        else:
            print("❌ 数据验证失败！")
        
    except Exception as e:
        print(f"导入过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        connection.close()
        print("数据库连接已关闭")


if __name__ == "__main__":
    csv_file_path = "filtered_douban_book2_with_ids.csv"  # 使用已转换ID的CSV文件路径
    
    # 询问用户是否进行测试模式
    response = input(f"是否先进行测试模式（处理前10条记录）？(y/N): ")
    test_mode = response.lower() == 'y'
    
    # 询问是否从特定评论内容开始
    start_comment = input("请输入要从哪个评论内容开始（直接回车表示从头开始）: ").strip()
    start_comment = start_comment if start_comment else None
    
    import_csv_data_new_format(csv_file_path, test_mode=test_mode, start_from_comment=start_comment)