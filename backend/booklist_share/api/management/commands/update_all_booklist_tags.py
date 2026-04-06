# api/management/commands/update_all_booklist_tags.py
from django.core.management.base import BaseCommand
from django.db.models import Count
from collections import Counter
from api.models import BookList, BookListItem, BookTag, Tag, BookListTag


class Command(BaseCommand):
    help = '更新所有书单的标签，基于书单中书籍的系统标签，只保留数量最少的两个'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='每次处理的书单数量，默认为100'
        )
        parser.add_argument(
            '--threshold',
            type=int,
            default=3,
            help='标签成为候选标签所需的最小书籍数量，默认为3'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='仅显示将要执行的操作，不实际修改数据'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        threshold = options['threshold']
        dry_run = options['dry_run']

        self.stdout.write(
            self.style.WARNING(
                f'开始更新所有书单的标签 (批量大小: {batch_size}, 阈值: {threshold}, 预演模式: {dry_run})'
            )
        )

        # 获取所有书单总数
        total_book_lists = BookList.objects.count()
        self.stdout.write(f'总共找到 {total_book_lists} 个书单')

        processed_count = 0
        updated_count = 0
        
        # 分批处理书单
        for offset in range(0, total_book_lists, batch_size):
            book_lists_batch = BookList.objects.all()[offset:offset + batch_size]
            
            for book_list in book_lists_batch:
                result = self.update_single_booklist_tags(book_list, threshold, dry_run)
                
                if result:
                    updated_count += 1
                
                processed_count += 1
            
            self.stdout.write(
                f'已处理 {processed_count}/{total_book_lists} 个书单...'
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'完成！共处理 {processed_count} 个书单，更新了 {updated_count} 个书单的标签'
            )
        )

    def update_single_booklist_tags(self, book_list, threshold, dry_run=False):
        """
        为单个书单更新标签
        :param book_list: 书单对象
        :param threshold: 标签成为候选标签所需的最小书籍数量
        :param dry_run: 是否为预演模式
        :return: 如果更新了标签则返回True，否则返回False
        """
        # 获取书单中所有书籍的ID
        book_ids = BookListItem.objects.filter(
            book_list=book_list
        ).values_list('book_id', flat=True)

        if not book_ids:
            # 书单中没有书籍，不需要更新标签
            return False

        # 获取这些书籍的所有系统标签
        system_tags = BookTag.objects.filter(
            book_id__in=book_ids,
            tag__is_system=True  # 只考虑系统标签
        ).select_related('tag')

        # 统计每个系统标签出现的次数
        tag_counter = Counter()
        for book_tag in system_tags:
            tag_counter[book_tag.tag.id] = tag_counter.get(book_tag.tag.id, 0) + 1

        # 找出出现超过阈值次数的标签，并按出现次数升序排序
        common_system_tags_with_counts = [
            (tag_id, count) for tag_id, count in tag_counter.items() 
            if count > threshold
        ]
        
        # 按出现次数升序排序
        common_system_tags_with_counts.sort(key=lambda x: x[1])
        
        # 取数量最少的两个标签
        selected_tag_ids = [tag_id for tag_id, count in common_system_tags_with_counts[:2]]

        # 获取当前书单已有标签
        current_book_list_tags = set(
            BookListTag.objects.filter(book_list=book_list).values_list('tag_id', flat=True)
        )

        # 需要添加的新标签
        tags_to_add = set(selected_tag_ids) - current_book_list_tags

        # 需要移除的标签（当前存在但不在新选中的标签中）
        tags_to_remove = current_book_list_tags - set(selected_tag_ids)

        has_changes = bool(tags_to_add or tags_to_remove)

        if dry_run:
            # 预演模式：只显示将要执行的操作
            if tags_to_add:
                added_tags = Tag.objects.filter(id__in=list(tags_to_add)).order_by('name')
                self.stdout.write(
                    f'[DRY RUN] 书单 "{book_list.title}" (ID: {book_list.id}) 将添加标签: '
                    f'{", ".join([tag.name for tag in added_tags])}'
                )
            
            if tags_to_remove:
                removed_tags = Tag.objects.filter(id__in=list(tags_to_remove)).order_by('name')
                self.stdout.write(
                    f'[DRY RUN] 书单 "{book_list.title}" (ID: {book_list.id}) 将移除标签: '
                    f'{", ".join([tag.name for tag in removed_tags])}'
                )
            
            if selected_tag_ids:
                selected_tags = Tag.objects.filter(id__in=selected_tag_ids).order_by('name')
                self.stdout.write(
                    f'[DRY RUN] 书单 "{book_list.title}" (ID: {book_list.id}) 选定标签: '
                    f'{", ".join([tag.name for tag in selected_tags])}'
                )
            else:
                self.stdout.write(
                    f'[DRY RUN] 书单 "{book_list.title}" (ID: {book_list.id}) 没有满足条件的标签'
                )
                
            if not has_changes:
                self.stdout.write(
                    f'[DRY RUN] 书单 "{book_list.title}" (ID: {book_list.id}) 标签无需更新'
                )
        else:
            # 实际执行更新操作
            if tags_to_add:
                for tag_id in tags_to_add:
                    tag = Tag.objects.get(id=tag_id)
                    BookListTag.objects.get_or_create(book_list=book_list, tag=tag)
                added_tags = Tag.objects.filter(id__in=list(tags_to_add)).order_by('name')
                self.stdout.write(
                    self.style.NOTICE(
                        f'书单 "{book_list.title}" (ID: {book_list.id}) 已添加标签: '
                        f'{", ".join([tag.name for tag in added_tags])}'
                    )
                )

            if tags_to_remove:
                BookListTag.objects.filter(
                    book_list=book_list,
                    tag_id__in=tags_to_remove
                ).delete()
                removed_tags = Tag.objects.filter(id__in=list(tags_to_remove)).order_by('name')
                self.stdout.write(
                    self.style.WARNING(
                        f'书单 "{book_list.title}" (ID: {book_list.id}) 已移除标签: '
                        f'{", ".join([tag.name for tag in removed_tags])}'
                    )
                )

            if selected_tag_ids:
                selected_tags = Tag.objects.filter(id__in=selected_tag_ids).order_by('name')
                self.stdout.write(
                    f'书单 "{book_list.title}" (ID: {book_list.id}) 选定标签: '
                    f'{", ".join([tag.name for tag in selected_tags])}'
                )
            else:
                self.stdout.write(
                    f'书单 "{book_list.title}" (ID: {book_list.id}) 没有满足条件的标签'
                )

            if not has_changes:
                self.stdout.write(
                    f'书单 "{book_list.title}" (ID: {book_list.id}) 标签无需更新'
                )

        return has_changes