"""
Django management command to mark frequently used tags as system tags.
This helps maintain a standardized set of commonly used tags.
"""
from django.core.management.base import BaseCommand
from collections import Counter
from api.models import Tag, BookTag


class Command(BaseCommand):
    help = 'Mark frequently used tags as system tags'

    def add_arguments(self, parser):
        parser.add_argument(
            '--top-n',
            type=int,
            default=100,
            help='Number of top tags to mark as system tags (default: 100)',
        )
        parser.add_argument(
            '--min-usage',
            type=int,
            default=10,
            help='Minimum usage count to consider as system tag (default: 10)',
        )
        parser.add_argument(
            '--custom-tags',
            nargs='+',
            default=[],
            help='Additional custom tags to mark as system tags',
        )

    def handle(self, *args, **options):
        top_n = options['top_n']
        min_usage = options['min_usage']
        custom_tags = options['custom_tags']
        
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('设置系统标签')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        # 获取标签使用频率
        tag_usage = Counter()
        for bt in BookTag.objects.all():
            tag_usage[bt.tag.name] += 1
        
        # 获取使用频率最高的标签
        most_common_tags = tag_usage.most_common()
        
        # 筛选出高频使用的标签
        frequent_tags = []
        for tag_name, usage_count in most_common_tags:
            if usage_count >= min_usage:
                frequent_tags.append((tag_name, usage_count))
        
        # 选择前 N 个高频标签
        selected_tags = frequent_tags[:top_n]
        
        # 添加自定义标签
        for custom_tag in custom_tags:
            if custom_tag not in [tag[0] for tag in selected_tags]:
                # 检查自定义标签是否存在于数据库中
                try:
                    tag_obj = Tag.objects.get(name=custom_tag)
                    selected_tags.append((custom_tag, tag_obj.usage_count))
                    self.stdout.write(f"添加自定义标签: {custom_tag}")
                except Tag.DoesNotExist:
                    self.stdout.write(f"警告: 标签 '{custom_tag}' 不存在")
        
        self.stdout.write(f"总共选择了 {len(selected_tags)} 个标签作为系统标签")
        
        # 显示前20个将被标记为系统标签的标签
        self.stdout.write("\n前20个将被标记为系统标签的标签:")
        self.stdout.write("-" * 40)
        for i, (tag_name, usage_count) in enumerate(selected_tags[:20]):
            self.stdout.write(f"  {i+1:2d}. {tag_name:<20} ({usage_count:>4d} 次)")
        
        if len(selected_tags) > 20:
            self.stdout.write(f"  ... 还有 {len(selected_tags) - 20} 个标签")
        
        # 更新标签为系统标签
        updated_count = 0
        created_count = 0
        
        for tag_name, usage_count in selected_tags:
            tag_obj, created = Tag.objects.get_or_create(
                name=tag_name,
                defaults={
                    'usage_count': usage_count,
                    'is_system': True
                }
            )
            
            if created:
                created_count += 1
            elif not tag_obj.is_system:
                tag_obj.is_system = True
                tag_obj.usage_count = usage_count
                tag_obj.save(update_fields=['is_system', 'usage_count'])
                updated_count += 1
        
        self.stdout.write(f"\n创建了 {created_count} 个新的系统标签")
        self.stdout.write(f"更新了 {updated_count} 个现有标签为系统标签")
        
        # 添加一些常见的分类标签
        category_tags = [
            # 文学类别
            '小说', '散文', '诗歌', '戏剧', '传记', '回忆录', '历史',
            '哲学', '心理学', '社会学', '政治学', '经济学', '法律',
            
            # 科技类别  
            '计算机', '编程', '互联网', '人工智能', '机器学习', '数据科学',
            '数学', '物理', '化学', '生物', '医学',
            
            # 生活类别
            '旅行', '美食', '健康', '育儿', '家居', '时尚', '运动',
            
            # 艺术类别
            '艺术', '绘画', '音乐', '电影', '摄影', '设计', '建筑',
            
            # 教育类别
            '教育', '教材', '考试', '学习方法', '语言学习', '职业技能',
            
            # 地域类别
            '中国文学', '外国文学', '美国文学', '英国文学', '日本文学', 
            '法国文学', '德国文学', '俄国文学', '拉美文学',
            
            # 类型类别
            '科幻小说', '奇幻小说', '推理小说', '悬疑小说', '爱情小说',
            '武侠小说', '历史小说', '军事小说', '职场小说',
            # 通用标签
            '经典', '畅销书', '获奖作品', '入门', '进阶', '专业', '通俗',
            '学术', '科普', '工具书', '参考书', '儿童', '青少年', '成人',
        ]
        
        additional_created = 0
        additional_updated = 0
        
        for tag_name in category_tags:
            if tag_name not in [tag[0] for tag in selected_tags]:
                tag_obj, created = Tag.objects.get_or_create(
                    name=tag_name,
                    defaults={'is_system': True, 'usage_count': 0}
                )
                
                if created:
                    additional_created += 1
                elif not tag_obj.is_system:
                    tag_obj.is_system = True
                    tag_obj.save(update_fields=['is_system'])
                    additional_updated += 1
        
        self.stdout.write(f"额外创建了 {additional_created} 个分类标签")
        self.stdout.write(f"额外更新了 {additional_updated} 个分类标签")
        
        # 最终统计
        total_system_tags = Tag.objects.filter(is_system=True).count()
        total_user_tags = Tag.objects.filter(is_system=False).count()
        
        self.stdout.write(f"\n最终统计:")
        self.stdout.write("-" * 40)
        self.stdout.write(f"系统标签总数: {total_system_tags}")
        self.stdout.write(f"用户标签总数: {total_user_tags}")
        self.stdout.write(f"标签总数: {Tag.objects.count()}")
        
        self.stdout.write(
            self.style.SUCCESS("\n" + "=" * 60)
        )
        self.stdout.write(
            self.style.SUCCESS("系统标签设置完成!")
        )
        self.stdout.write(
            self.style.SUCCESS("=" * 60)
        )


def get_suggested_system_tags():
    """
    返回推荐的系统标签列表
    """
    return [
        # 文学类别
        '小说', '散文', '诗歌', '戏剧', '传记', '回忆录', '历史',
        '哲学', '心理学', '社会学', '政治学', '经济学', '法律',
        
        # 科技类别  
        '计算机', '编程', '互联网', '人工智能', '机器学习', '数据科学',
        '数学', '物理', '化学', '生物', '医学',
        
        # 生活类别
        '旅行', '美食', '健康', '育儿', '家居', '时尚', '运动',
        
        # 艺术类别
        '艺术', '绘画', '音乐', '电影', '摄影', '设计', '建筑',
        
        # 教育类别
        '教育', '教材', '考试', '学习方法', '语言学习', '职业技能',
        
        # 地域类别
        '中国文学', '外国文学', '美国文学', '英国文学', '日本文学', 
        '法国文学', '德国文学', '俄国文学', '拉美文学',
        
        # 类型类别
        '科幻小说', '奇幻小说', '推理小说', '悬疑小说', '爱情小说',
        '武侠小说', '历史小说', '军事小说', '职场小说',
        
        # 通用标签
        '经典', '畅销书', '获奖作品', '入门', '进阶', '专业', '通俗',
        '学术', '科普', '工具书', '参考书', '儿童', '青少年', '成人',
    ]