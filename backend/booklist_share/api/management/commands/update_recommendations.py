from django.core.management.base import BaseCommand
from api.views.recommend_views import update_all_user_vectors, run_clustering_task


class Command(BaseCommand):
    help = '更新用户兴趣向量并执行聚类'

    def handle(self, *args, **options):
        self.stdout.write('开始更新用户兴趣向量...')
        update_all_user_vectors()
        self.stdout.write(self.style.SUCCESS('用户兴趣向量更新完成'))

        self.stdout.write('开始执行用户聚类...')
        run_clustering_task()
        self.stdout.write(self.style.SUCCESS('用户聚类完成'))

        self.stdout.write(
            self.style.SUCCESS('推荐系统更新任务完成')
        )