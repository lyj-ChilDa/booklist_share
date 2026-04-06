"""
Django management command to clean up tags in the system.
Based on the analysis results, this script will:
1. Merge similar tags
2. Remove invalid tags
3. Standardize tag names
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from collections import defaultdict
import re
from difflib import SequenceMatcher
from api.models import Tag, BookTag, UserBookTag


class Command(BaseCommand):
    help = 'Clean up tags in the system based on analysis results'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be cleaned without making changes',
        )
        parser.add_argument(
            '--min-frequency',
            type=int,
            default=3,
            help='Minimum frequency for tags to keep (default: 3)',
        )
        parser.add_argument(
            '--similarity-threshold',
            type=float,
            default=0.8,
            help='Similarity threshold for merging tags (default: 0.8)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        min_frequency = options['min_frequency']
        similarity_threshold = options['similarity_threshold']
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING("DRY RUN MODE - No changes will be made")
            )
        
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('标签清理报告')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        # 获取所有标签数据
        all_tags = Tag.objects.all()
        book_tags = BookTag.objects.select_related('tag', 'book').all()
        user_book_tags = UserBookTag.objects.select_related('tag', 'book', 'user').all()
        
        self.stdout.write(f"总标签数量: {all_tags.count()}")
        self.stdout.write(f"书籍-标签关联数量: {book_tags.count()}")
        self.stdout.write(f"用户-书籍-标签关联数量: {user_book_tags.count()}")
        
        # 统计标签使用频率
        tag_usage = defaultdict(int)
        for bt in book_tags:
            tag_usage[bt.tag.name] += 1
        
        # 1. 清理低频标签
        self.stdout.write(f"\n1. 清理低频标签 (使用次数 < {min_frequency}):")
        self.stdout.write("-" * 40)
        
        low_freq_tags = [name for name, count in tag_usage.items() if count < min_frequency]
        self.stdout.write(f"低频标签数量: {len(low_freq_tags)}")
        
        if not dry_run and low_freq_tags:
            # 删除低频标签
            deleted_count = 0
            for tag_name in low_freq_tags:
                try:
                    tag = Tag.objects.get(name=tag_name)
                    
                    # 删除相关的BookTag和UserBookTag记录
                    BookTag.objects.filter(tag=tag).delete()
                    UserBookTag.objects.filter(tag=tag).delete()
                    
                    # 删除标签本身
                    tag.delete()
                    deleted_count += 1
                except Tag.DoesNotExist:
                    continue
            
            self.stdout.write(f"已删除 {deleted_count} 个低频标签")
        
        # 2. 清理格式不规范的标签
        self.stdout.write("\n2. 清理格式不规范的标签:")
        self.stdout.write("-" * 40)
        
        invalid_tags = []
        for tag in all_tags:
            issues = []
            
            # 长度检查
            if len(tag.name) < 2 or len(tag.name) > 20:
                issues.append(f"长度不符合规范({len(tag.name)}字符)")
            
            # 特殊字符检查
            if re.search(r'[<>{}[\]\/\\|;:"\',.?`~!@#$%^&*+=]', tag.name):
                issues.append("包含非法字符")
            
            # 空白字符检查
            if tag.name != tag.name.strip():
                issues.append("首尾包含空白字符")
            
            if issues:
                invalid_tags.append((tag.name, issues))
        
        self.stdout.write(f"格式不规范的标签数量: {len(invalid_tags)}")
        
        if not dry_run and invalid_tags:
            cleaned_count = 0
            for tag_name, issues in invalid_tags:
                try:
                    tag = Tag.objects.get(name=tag_name)
                    
                    # 尝试清理标签名称
                    cleaned_name = self.clean_tag_name(tag_name)
                    
                    if cleaned_name != tag_name:
                        # 如果清理后的名称存在，将关联移动到现有标签
                        try:
                            existing_tag = Tag.objects.get(name=cleaned_name)
                            
                            # 移动所有关联
                            BookTag.objects.filter(tag=tag).update(tag=existing_tag)
                            UserBookTag.objects.filter(tag=tag).update(tag=existing_tag)
                            
                            # 更新使用计数
                            existing_tag.usage_count += tag.usage_count
                            existing_tag.save(update_fields=['usage_count'])
                            
                            # 删除原标签
                            tag.delete()
                        except Tag.DoesNotExist:
                            # 如果清理后的名称不存在，更新标签名称
                            tag.name = cleaned_name
                            tag.save(update_fields=['name'])
                        
                        cleaned_count += 1
                    else:
                        # 如果无法清理，直接删除
                        BookTag.objects.filter(tag=tag).delete()
                        UserBookTag.objects.filter(tag=tag).delete()
                        tag.delete()
                        cleaned_count += 1
                        
                except Tag.DoesNotExist:
                    continue
            
            self.stdout.write(f"已处理 {cleaned_count} 个格式不规范的标签")
        
        # 3. 合并相似标签
        self.stdout.write(f"\n3. 合并相似标签 (相似度 > {similarity_threshold}):")
        self.stdout.write("-" * 40)
        
        tag_names = [tag.name for tag in Tag.objects.all()]
        similar_groups = self.find_similar_tags_optimized(tag_names, similarity_threshold)
        
        self.stdout.write(f"发现相似标签组数量: {len(similar_groups)}")
        
        if not dry_run and similar_groups:
            merged_count = 0
            for main_tag_name, similar_list in similar_groups:
                try:
                    main_tag = Tag.objects.get(name=main_tag_name)
                    
                    for similar_tag_name, similarity in similar_list:
                        try:
                            similar_tag = Tag.objects.get(name=similar_tag_name)
                            
                            # 将所有关联移动到主标签
                            BookTag.objects.filter(tag=similar_tag).update(tag=main_tag)
                            UserBookTag.objects.filter(tag=similar_tag).update(tag=main_tag)
                            
                            # 更新主标签使用计数
                            main_tag.usage_count += similar_tag.usage_count
                            main_tag.save(update_fields=['usage_count'])
                            
                            # 删除相似标签
                            similar_tag.delete()
                            merged_count += 1
                            
                        except Tag.DoesNotExist:
                            continue
                            
                except Tag.DoesNotExist:
                    continue
            
            self.stdout.write(f"已合并 {merged_count} 个相似标签")
        
        # 4. 创建标准化标签
        self.stdout.write("\n4. 创建标准化标签:")
        self.stdout.write("-" * 40)
        
        # 创建一些常用的系统标签
        common_tags = [
            '小说', '文学', '外国文学', '中国文学', '推理', '悬疑', '爱情',
            '历史', '日本文学', '美国文学', '英国文学', '经典', '当代文学',
            '科幻小说', '奇幻小说', '哲学', '心理学', '经济学', '计算机',
            '编程', '互联网', '人工智能', '旅行', '生活', '教育'
        ]
        
        created_count = 0
        if not dry_run:
            for tag_name in common_tags:
                _, created = Tag.objects.get_or_create(
                    name=tag_name,
                    defaults={'is_system': True}
                )
                if created:
                    created_count += 1
        
        self.stdout.write(f"已创建 {created_count} 个系统标签")
        
        # 5. 更新标签使用计数
        self.stdout.write("\n5. 更新标签使用计数:")
        self.stdout.write("-" * 40)
        
        if not dry_run:
            updated_count = 0
            all_current_tags = Tag.objects.all()
            
            for tag in all_current_tags:
                actual_count = BookTag.objects.filter(tag=tag).count()
                if actual_count != tag.usage_count:
                    tag.usage_count = actual_count
                    tag.save(update_fields=['usage_count'])
                    updated_count += 1
            
            self.stdout.write(f"已更新 {updated_count} 个标签的使用计数")
        
        # 6. 最终统计
        final_tag_count = Tag.objects.count()
        final_book_tag_count = BookTag.objects.count()
        final_user_book_tag_count = UserBookTag.objects.count()
        
        self.stdout.write(f"\n6. 最终统计:")
        self.stdout.write("-" * 40)
        self.stdout.write(f"最终标签数量: {final_tag_count}")
        self.stdout.write(f"最终书籍-标签关联数量: {final_book_tag_count}")
        self.stdout.write(f"最终用户-书籍-标签关联数量: {final_user_book_tag_count}")
        
        self.stdout.write(
            self.style.SUCCESS("\n" + "=" * 60)
        )
        self.stdout.write(
            self.style.SUCCESS("清理完成!")
        )
        self.stdout.write(
            self.style.SUCCESS("=" * 60)
        )

    def clean_tag_name(self, tag_name):
        """
        清理标签名称，移除非法字符等
        """
        # 移除非法字符
        cleaned = re.sub(r'[<>{}[\]\/\\|;:"\',.?`~!@#$%^&*+=]', '', tag_name)
        
        # 移除首尾空白
        cleaned = cleaned.strip()
        
        # 替换下划线为点号（对于人名等特殊情况）
        if '.' in tag_name and '_' in cleaned:
            cleaned = cleaned.replace('_', '.')
        
        return cleaned if cleaned else tag_name  # 如果清理后为空，返回原名

    def find_similar_tags_optimized(self, tag_names, threshold=0.8):
        """
        优化的相似标签查找算法
        使用分桶策略减少比较次数
        """
        # 按首字母分桶
        buckets = defaultdict(list)
        for tag in tag_names:
            if tag:  # 确保标签不为空
                first_char = tag[0].lower()
                buckets[first_char].append(tag)
        
        similar_groups = []
        processed_tags = set()
        
        # 对每个桶内的标签进行相似度比较
        for bucket in buckets.values():
            if len(bucket) < 2:
                continue  # 如果桶内只有一个标签，跳过
                
            for i, tag1 in enumerate(bucket):
                if tag1 in processed_tags:
                    continue
                
                similar_group = []
                for j, tag2 in enumerate(bucket[i+1:], i+1):
                    if tag2 in processed_tags:
                        continue
                    
                    # 快速预筛选：长度差异太大则跳过
                    if abs(len(tag1) - len(tag2)) > max(len(tag1), len(tag2)) * 0.5:
                        continue
                    
                    # 计算字符串相似度
                    similarity = SequenceMatcher(None, tag1.lower(), tag2.lower()).ratio()
                    if similarity > threshold:  # 相似度阈值
                        similar_group.append((tag2, similarity))
                        processed_tags.add(tag2)
                
                if similar_group:
                    similar_group.sort(key=lambda x: x[1], reverse=True)
                    processed_tags.add(tag1)
                    similar_groups.append((tag1, similar_group))
        
        return similar_groups