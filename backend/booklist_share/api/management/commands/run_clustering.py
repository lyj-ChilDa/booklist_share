from django.core.management.base import BaseCommand
from api.views.recommend_views import perform_clustering, update_all_user_vectors
from api.models import User


class Command(BaseCommand):
    help = '手动执行用户聚类'

    def add_arguments(self, parser):
        parser.add_argument(
            '--update-vectors',
            action='store_true',
            help='在聚类前先更新所有用户的兴趣向量',
        )

    def handle(self, *args, **options):
        if options['update_vectors']:
            self.stdout.write('开始更新用户兴趣向量...')
            update_all_user_vectors()
            self.stdout.write(self.style.SUCCESS('用户兴趣向量更新完成'))
        else:
            # 检查是否有用户兴趣向量
            from api.models import UserInterestVector
            vector_count = UserInterestVector.objects.count()
            if vector_count == 0:
                self.stdout.write(
                    self.style.WARNING('警告：未检测到用户兴趣向量，建议先使用 --update-vectors 参数更新向量')
                )
                confirm = input('是否继续执行聚类？(y/N): ')
                if confirm.lower() != 'y':
                    self.stdout.write('已取消聚类任务')
                    return

        self.stdout.write('开始执行用户聚类...')
        perform_clustering()
        self.stdout.write(self.style.SUCCESS('用户聚类完成'))

        # 输出一些统计信息
        from api.models import UserCluster
        cluster_count = UserCluster.objects.values('cluster_id').distinct().count()
        user_count = UserCluster.objects.count()
        
        self.stdout.write(f'聚类结果统计:')
        self.stdout.write(f'- 共形成 {cluster_count} 个聚类')
        self.stdout.write(f'- 包含 {user_count} 个用户')
        
        # 显示每个聚类的用户数量
        for cluster_id in range(cluster_count):
            users_in_cluster = UserCluster.objects.filter(cluster_id=cluster_id).count()
            self.stdout.write(f'  - 聚类 {cluster_id}: {users_in_cluster} 个用户')

        self.stdout.write(
            self.style.SUCCESS('聚类任务完成')
        )