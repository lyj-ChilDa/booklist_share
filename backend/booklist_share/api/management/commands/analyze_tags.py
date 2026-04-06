"""
Django management command to analyze tags in the system.
Used to identify problematic tags and generate cleanup suggestions.
Optimized version with faster similarity detection.
"""
from django.core.management.base import BaseCommand
from collections import defaultdict
import re
from difflib import SequenceMatcher
import time
from api.models import Tag, BookTag, UserBookTag


class Command(BaseCommand):
    help = 'Analyze tags in the system and generate cleanup suggestions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--export',
            action='store_true',
            help='Export analysis results to a file',
        )
        parser.add_argument(
            '--output-file',
            type=str,
            default='tag_analysis_report.txt',
            help='Output file name for analysis results',
        )

    def handle(self, *args, **options):
        start_time = time.time()
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('标签分析报告')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        # 1. 获取所有标签数据
        all_tags = Tag.objects.all()
        book_tags = BookTag.objects.select_related('tag', 'book').all()
        user_book_tags = UserBookTag.objects.select_related('tag', 'book', 'user').all()
        
        self.stdout.write(f"总标签数量: {all_tags.count()}")
        self.stdout.write(f"书籍-标签关联数量: {book_tags.count()}")
        self.stdout.write(f"用户-书籍-标签关联数量: {user_book_tags.count()}")
        
        # 2. 分析标签使用频率
        self.stdout.write("\n1. 标签使用频率分析:")
        self.stdout.write("-" * 40)
        
        tag_usage = defaultdict(int)
        for bt in book_tags:
            tag_usage[bt.tag.name] += 1
        
        # 按使用频率排序
        sorted_tags = sorted(tag_usage.items(), key=lambda x: x[1], reverse=True)
        
        self.stdout.write("使用频率最高的标签 (Top 20):")
        for i, (tag_name, count) in enumerate(sorted_tags[:20]):
            self.stdout.write(f"  {i+1:2d}. {tag_name:<20} ({count:>4d} 次)")
        
        # 低频标签
        low_freq_tags = [(name, count) for name, count in sorted_tags if count < 3]
        self.stdout.write(f"\n使用频率低于3次的标签数量: {len(low_freq_tags)}")
        
        if low_freq_tags:
            self.stdout.write("低频标签示例 (Top 10):")
            for tag_name, count in low_freq_tags[:10]:
                self.stdout.write(f"  - {tag_name:<20} ({count} 次)")
        
        # 3. 分析标签命名规范
        self.stdout.write("\n2. 标签命名规范分析:")
        self.stdout.write("-" * 40)
        
        invalid_tags = []
        
        # 检查标签名称规范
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
        if invalid_tags:
            self.stdout.write("格式不规范的标签示例:")
            for tag_name, issues in invalid_tags[:10]:
                self.stdout.write(f"  - '{tag_name}': {', '.join(issues)}")
        
        # 4. 查找相似标签 - 优化算法
        self.stdout.write("\n3. 相似标签分析:")
        self.stdout.write("-" * 40)
        
        start_similarity_time = time.time()
        similar_tags = self.find_similar_tags_optimized([tag.name for tag in all_tags])
        similarity_time = time.time() - start_similarity_time
        
        self.stdout.write(f"发现相似标签组数量: {len(similar_tags)}")
        self.stdout.write(f"相似度检测耗时: {similarity_time:.2f}秒")
        
        if similar_tags:
            self.stdout.write("相似标签组示例:")
            for main_tag, similar_list in similar_tags[:10]:
                self.stdout.write(f"  主标签: '{main_tag}'")
                for similar_tag, sim_ratio in similar_list:
                    self.stdout.write(f"    - '{similar_tag}' (相似度: {sim_ratio:.2f})")
        
        # 5. 系统标签vs用户标签分析
        self.stdout.write("\n4. 标签类型分析:")
        self.stdout.write("-" * 40)
        
        system_tags = Tag.objects.filter(is_system=True)
        user_generated_tags = Tag.objects.filter(is_system=False)
        
        self.stdout.write(f"系统标签数量: {system_tags.count()}")
        self.stdout.write(f"用户生成标签数量: {user_generated_tags.count()}")
        
        # 6. 生成清理建议
        self.stdout.write("\n5. 清理建议:")
        self.stdout.write("-" * 40)
        
        suggestions = []
        
        # 低频标签清理建议
        if low_freq_tags:
            suggestions.append(f"- 清理使用频率低于3次的标签 ({len(low_freq_tags)} 个)")
        
        # 格式不规范标签清理建议
        if invalid_tags:
            suggestions.append(f"- 修正格式不规范的标签 ({len(invalid_tags)} 个)")
        
        # 相似标签合并建议
        if similar_tags:
            suggestions.append(f"- 合并相似度高的标签 ({len(similar_tags)} 组)")
        
        # 用户标签规范化建议
        suggestions.append("- 建立标签标准化机制")
        suggestions.append("- 实现标签自动推荐功能")
        
        for suggestion in suggestions:
            self.stdout.write(f"  • {suggestion}")
        
        # 7. 统计摘要
        self.stdout.write("\n6. 统计摘要:")
        self.stdout.write("-" * 40)
        self.stdout.write(f"标签总数: {all_tags.count()}")
        self.stdout.write(f"唯一标签名数量: {len(set(tag.name for tag in all_tags))}")
        self.stdout.write(f"平均每个标签使用次数: {sum(tag_usage.values()) / len(tag_usage) if tag_usage else 0:.2f}")
        
        # 标签分布情况
        self.stdout.write("\n7. 标签分布情况:")
        self.stdout.write("-" * 40)
        
        # 每本书平均标签数
        book_tag_counts = defaultdict(int)
        for bt in book_tags:
            book_tag_counts[bt.book.id] += 1
        
        avg_tags_per_book = sum(book_tag_counts.values()) / len(book_tag_counts) if book_tag_counts else 0
        self.stdout.write(f"平均每本书标签数量: {avg_tags_per_book:.2f}")
        
        # 标签分布统计
        usage_counts = list(tag_usage.values())
        if usage_counts:
            self.stdout.write(f"标签使用次数统计:")
            self.stdout.write(f"  - 平均使用次数: {sum(usage_counts) / len(usage_counts):.2f}")
            self.stdout.write(f"  - 最大使用次数: {max(usage_counts)}")
            self.stdout.write(f"  - 最小使用次数: {min(usage_counts)}")
            self.stdout.write(f"  - 中位数使用次数: {sorted(usage_counts)[len(usage_counts)//2]}")
        
        total_time = time.time() - start_time
        self.stdout.write(f"\n总耗时: {total_time:.2f}秒")
        
        self.stdout.write(
            self.style.SUCCESS("\n" + "=" * 60)
        )
        self.stdout.write(
            self.style.SUCCESS("分析完成!")
        )
        self.stdout.write(
            self.style.SUCCESS("=" * 60)
        )
        
        # 如果需要导出结果
        if options['export']:
            self.export_analysis_results({
                'total_tags': all_tags.count(),
                'tag_usage': dict(tag_usage),
                'low_freq_tags': low_freq_tags,
                'invalid_tags': invalid_tags,
                'similar_tags': similar_tags,
                'system_vs_user': {
                    'system_count': system_tags.count(),
                    'user_count': user_generated_tags.count()
                }
            }, options['output_file'])
            
            self.stdout.write(
                self.style.SUCCESS(f"分析结果已导出到 {options['output_file']}")
            )

    def find_similar_tags_optimized(self, tag_names):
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
                    if similarity > 0.8:  # 相似度阈值
                        similar_group.append((tag2, similarity))
                        processed_tags.add(tag2)
                
                if similar_group:
                    similar_group.sort(key=lambda x: x[1], reverse=True)
                    processed_tags.add(tag1)
                    similar_groups.append((tag1, similar_group))
        
        return similar_groups

    def export_analysis_results(self, analysis_result, filename):
        """
        导出分析结果到文件
        """
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("标签分析报告\n")
            f.write("=" * 60 + "\n")
            f.write(f"总标签数量: {analysis_result['total_tags']}\n")
            f.write(f"系统标签数量: {analysis_result['system_vs_user']['system_count']}\n")
            f.write(f"用户标签数量: {analysis_result['system_vs_user']['user_count']}\n")
            
            f.write("\n低频标签 (使用次数 < 3):\n")
            for tag_name, count in analysis_result['low_freq_tags'][:50]:  # 只写前50个
                f.write(f"  {tag_name}: {count}\n")
            
            f.write("\n格式不规范的标签:\n")
            for tag_name, issues in analysis_result['invalid_tags'][:50]:
                f.write(f"  {tag_name}: {', '.join(issues)}\n")
            
            f.write("\n相似标签组:\n")
            for main_tag, similar_list in analysis_result['similar_tags'][:20]:
                f.write(f"  主标签: {main_tag}\n")
                for similar_tag, sim_ratio in similar_list:
                    f.write(f"    - {similar_tag} (相似度: {sim_ratio:.2f})\n")

    def generate_standardization_mapping(self):
        """
        生成标签标准化映射表
        """
        self.stdout.write("\n生成标签标准化映射表...")
        
        # 常见的标签变体映射
        mapping = {
            # 科幻类
            '科幻': '科幻小说',
            '科幻小说': '科幻小说',
            '科学幻想': '科幻小说',
            '科幻文学': '科幻小说',
            '科学幻想小说': '科幻小说',
            
            # 奇幻类
            '奇幻': '奇幻小说',
            '魔幻': '奇幻小说',
            '奇幻文学': '奇幻小说',
            '魔法': '奇幻小说',
            
            # 文学类
            '文学': '文学',
            '文学作品': '文学',
            '现代文学': '现代文学',
            '当代文学': '当代文学',
            
            # 历史类
            '历史': '历史',
            '历史小说': '历史小说',
            '中国历史': '中国历史',
            '世界历史': '世界历史',
            
            # 哲学类
            '哲学': '哲学',
            '哲学思想': '哲学',
            '西方哲学': '西方哲学',
            '中国哲学': '中国哲学',
            
            # 经济类
            '经济': '经济学',
            '经济学': '经济学',
            '经济管理': '经济管理',
            '商业': '商业',
            
            # 技术类
            '计算机': '计算机',
            '编程': '编程',
            '软件开发': '编程',
            '互联网': '互联网',
            '人工智能': '人工智能',
            '机器学习': '机器学习',
            
            # 心理类
            '心理学': '心理学',
            '心理': '心理学',
            '心理健康': '心理学',
            
            # 生活类
            '生活': '生活',
            '生活方式': '生活',
            '旅行': '旅行',
            '旅游': '旅行',
            
            # 教育类
            '教育': '教育',
            '教学': '教育',
            '学习': '教育',
            
            # 其他通用词
            '经典': '经典著作',
            '畅销': '畅销书',
            '获奖': '获奖作品',
        }
        
        self.stdout.write(f"生成的标准化映射条目数: {len(mapping)}")
        return mapping