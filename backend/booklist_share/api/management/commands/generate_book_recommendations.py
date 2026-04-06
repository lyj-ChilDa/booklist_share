from django.core.management.base import BaseCommand
from django.db.models import Count, Q
from django.utils import timezone
import random
from ...models import (
    User, Book, UserBookRelation, BookTag, Tag, 
    Contributor, BookContributor, BookList, BookListItem
)

class Command(BaseCommand):
    help = '检查每位用户的已读书籍信息，如果有超过三种同类型就生成推荐书单'

    def add_arguments(self, parser):
        parser.add_argument(
            '--probability',
            type=float,
            default=0.2,
            help='生成书单的概率 (默认: 0.2)'
        )
        parser.add_argument(
            '--threshold',
            type=int,
            default=3,
            help='触发推荐的最少相似书籍数量 (默认: 3)'
        )
        parser.add_argument(
            '--max-books-per-list',
            type=int,
            default=5,
            help='每本书单的最大书籍数量 (默认: 5)'
        )
        parser.add_argument(
            '--max-lists-per-user',
            type=int,
            default=4,
            help='每个用户的最大书单数量 (默认: 4)'
        )
        parser.add_argument(
            '--preview-only',
            action='store_true',
            help='仅预览结果，不保存到数据库'
        )

    def handle(self, *args, **options):
        probability = options['probability']
        threshold = options['threshold']
        max_books_per_list = options['max_books_per_list']
        max_lists_per_user = options['max_lists_per_user']
        preview_only = options['preview_only']  # 使用下划线而不是连字符
        
        total_created_lists = 0  # 总共创建的书单数量
        users_processed = 0      # 处理的用户数量
        
        users = User.objects.filter(is_active=True)
        
        for user in users:
            self.stdout.write(f"正在分析用户 {user.username} 的阅读数据...")
            
            # 获取用户已读的书籍
            read_books = UserBookRelation.objects.filter(
                user=user,
                status='read'
            ).select_related('book').values_list('book__id', flat=True)
            
            if len(read_books) < threshold:
                continue
                
            book_ids = list(read_books)
            recommendations = self.find_similar_books(user, book_ids, threshold)
            
            # 记录当前用户已创建的书单数量
            created_lists_count = 0
            
            for similarity_type, similar_groups in recommendations.items():
                if created_lists_count >= max_lists_per_user:
                    break
                    
                for group_info in similar_groups:
                    if created_lists_count >= max_lists_per_user:
                        break
                        
                    group_size = group_info['count']
                    
                    # 检查是否达到阈值且不超过最大书籍数量
                    if threshold <= group_size <= max_books_per_list:
                        should_create = random.random() < probability
                        
                        if should_create or preview_only:
                            self.stdout.write(
                                f"  用户 {user.username}: 发现 {group_size} 本 "
                                f"{similarity_type} 相似的书籍"
                            )
                            
                            # 不截取，只有当书籍数量符合条件时才创建书单
                            if not preview_only and should_create:
                                self.create_booklist(
                                    user, 
                                    group_info['books'],  # 不截取，使用全部书籍
                                    similarity_type,
                                    group_info.get('criteria')
                                )
                                created_lists_count += 1
                                total_created_lists += 1
                            elif preview_only:
                                self.stdout.write(
                                    f"    预览 - 聚合原因: {group_info['criteria']}, "
                                    f"书籍数量: {group_size}"
                                )
                    elif group_size > max_books_per_list:
                        # 跳过超过最大书籍数量的组合
                        self.stdout.write(
                            f"  跳过 - 用户 {user.username}: {group_size} 本 "
                            f"{similarity_type} 相似书籍超过最大数量限制({max_books_per_list})"
                        )
            
            users_processed += 1
            if not preview_only:
                self.stdout.write(f"  用户 {user.username} 已创建 {created_lists_count} 个书单")

        # 输出最终统计信息（无论是否预览都会显示）
        self.stdout.write(
            self.style.WARNING(
                f"\n处理完成！\n"
                f"处理用户数: {users_processed}\n"
                f"{'预览' if preview_only else '实际'}创建书单数: {total_created_lists}"
            )
        )

    def find_similar_books(self, user, book_ids, threshold):
        """
        分析用户已读的书籍，找出相似的书籍组合
        """
        recommendations = {
            'same_tags': [],
            'same_authors': [],
            'same_publisher': []
        }
        
        # 获取用户已读的所有书籍详细信息
        user_books = Book.objects.filter(id__in=book_ids).prefetch_related(
            'booktag_set__tag',
            'bookcontributor_set__contributor'
        )
        
        # 按标签分组
        tag_groups = {}
        for book in user_books:
            tags = [bt.tag.name for bt in book.booktag_set.all()]
            for tag in tags:
                if tag not in tag_groups:
                    tag_groups[tag] = {'books': [], 'count': 0, 'criteria': f"标签: {tag}"}
                tag_groups[tag]['books'].append(book)
                tag_groups[tag]['count'] += 1
        
        # 找出标签相同的书籍组合
        for tag, info in tag_groups.items():
            if info['count'] >= threshold:
                recommendations['same_tags'].append({
                    'books': info['books'],
                    'count': info['count'],
                    'criteria': info['criteria']
                })
        
        # 按作者分组
        author_groups = {}
        for book in user_books:
            authors = [
                bc.contributor.name 
                for bc in book.bookcontributor_set.filter(role_type='author')
            ]
            for author in authors:
                if author not in author_groups:
                    author_groups[author] = {'books': [], 'count': 0, 'criteria': f"作者: {author}"}
                author_groups[author]['books'].append(book)
                author_groups[author]['count'] += 1
        
        # 找出相同作者的书籍组合
        for author, info in author_groups.items():
            if info['count'] >= threshold:
                recommendations['same_authors'].append({
                    'books': info['books'],
                    'count': info['count'],
                    'criteria': info['criteria']
                })
        
        # 按出版社分组
        publisher_groups = {}
        for book in user_books:
            if book.publisher:
                if book.publisher not in publisher_groups:
                    publisher_groups[book.publisher] = {'books': [], 'count': 0, 'criteria': f"出版社: {book.publisher}"}
                publisher_groups[book.publisher]['books'].append(book)
                publisher_groups[book.publisher]['count'] += 1
        
        # 找出相同出版社的书籍组合
        for publisher, info in publisher_groups.items():
            if info['count'] >= threshold:
                recommendations['same_publisher'].append({
                    'books': info['books'],
                    'count': info['count'],
                    'criteria': info['criteria']
                })
        
        return recommendations

    def create_booklist(self, user, books, similarity_type, criteria=None):
        """
        创建推荐书单，标题和描述只表示聚合原因
        """
        # 去重：按书籍 ID 去重，防止同一本书被重复添加
        unique_books = {}
        for book in books:
            unique_books[book.id] = book
        books = list(unique_books.values())

        # 简洁的标题和描述，只表示聚合原因
        title = f"推荐: {criteria}" if criteria else f"推荐: {similarity_type.replace('_', ' ')}"
        description = f"基于{criteria}聚合的推荐书单"

        # 创建书单
        booklist = BookList.objects.create(
            user=user,
            title=title,
            description=description,
            is_public=False  # 推荐书单默认为私密
        )

        # 添加书籍到书单
        for i, book in enumerate(books):
            BookListItem.objects.create(
                book_list=booklist,
                book=book,
                position=i
            )

        return booklist