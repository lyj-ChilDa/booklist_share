# management/commands/update_recommendation_system.py
"""
Django管理命令：更新推荐系统
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from api.services.recommendation_service import InterestGraphBuilder
from api.services.similarity_service import SimilarityCalculator
from api.services.recommendation_cache import RecommendationCache
from api.models import User
import sys
import time

class Command(BaseCommand):
    help = '更新推荐系统（兴趣图谱、用户相似度、缓存）'

    def add_arguments(self, parser):
        parser.add_argument(
            '--full-update',
            action='store_true',
            help='完整更新（兴趣图谱 + 相似度 + 清除缓存）',
        )
        parser.add_argument(
            '--graph-only',
            action='store_true',
            help='仅更新兴趣图谱',
        )
        parser.add_argument(
            '--similarity-only',
            action='store_true',
            help='仅更新用户相似度',
        )
        parser.add_argument(
            '--cache-only',
            action='store_true',
            help='仅清除缓存',
        )
        parser.add_argument(
            '--user-id',
            type=int,
            help='更新特定用户的推荐数据',
        )
        parser.add_argument(
            '--all-users',
            action='store_true',
            help='更新所有用户的推荐数据',
        )

    def handle(self, *args, **options):
        if options['full_update']:
            self.stdout.write('执行完整更新...')
            self._full_update()
        elif options['graph_only']:
            self.stdout.write('执行兴趣图谱更新...')
            self._update_interest_graph()
        elif options['similarity_only']:
            self.stdout.write('执行用户相似度更新...')
            self._update_user_similarities()
        elif options['cache_only']:
            self.stdout.write('执行缓存清除...')
            self._clear_recommendation_cache()
        elif options['user_id']:
            user_id = options['user_id']
            self.stdout.write(f'执行用户 {user_id} 数据更新...')
            self._update_specific_user(user_id)
        elif options['all_users']:
            self.stdout.write('执行所有用户数据更新...')
            self._update_all_users()
        else:
            self.stdout.write(
                self.style.ERROR(
                    '请指定更新选项:\n'
                    '  --full-update    : 完整更新\n'
                    '  --graph-only     : 仅更新兴趣图谱\n'
                    '  --similarity-only: 仅更新用户相似度\n'
                    '  --cache-only     : 仅清除缓存\n'
                    '  --user-id ID     : 更新特定用户\n'
                    '  --all-users      : 更新所有用户'
                )
            )

    def _print_status(self, message):
        """打印状态信息"""
        self.stdout.write(message)

    def _update_interest_graph(self):
        """更新用户兴趣图谱"""
        try:
            start_time = time.time()
            self.stdout.write('开始更新用户兴趣图谱...')
            
            builder = InterestGraphBuilder()
            builder.build_user_interest_graph()
            
            end_time = time.time()
            duration = end_time - start_time
            self._print_status(f'✓ 用户兴趣图谱更新完成 (耗时: {duration:.2f}秒)')
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ 更新用户兴趣图谱失败: {str(e)}')
            )
            return False

    def _update_user_similarities(self):
        """更新用户相似度"""
        try:
            start_time = time.time()
            self.stdout.write('开始更新用户相似度...')
            
            calculator = SimilarityCalculator()
            calculator.calculate_all_user_similarities()
            
            end_time = time.time()
            duration = end_time - start_time
            self._print_status(f'✓ 用户相似度更新完成 (耗时: {duration:.2f}秒)')
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ 更新用户相似度失败: {str(e)}')
            )
            return False

    def _clear_recommendation_cache(self):
        """清除推荐缓存"""
        try:
            start_time = time.time()
            self.stdout.write('开始清除推荐缓存...')
            
            cache = RecommendationCache()
            cache.invalidate_all_recommendations()
            
            end_time = time.time()
            duration = end_time - start_time
            self._print_status(f'✓ 推荐缓存清除完成 (耗时: {duration:.2f}秒)')
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ 清除推荐缓存失败: {str(e)}')
            )
            return False

    def _update_specific_user(self, user_id):
        """更新特定用户的推荐数据"""
        try:
            start_time = time.time()
            
            # 验证用户是否存在
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'✗ 用户 {user_id} 不存在')
                )
                return False

            self.stdout.write(f'开始更新用户 {user_id} 的推荐数据...')
            
            cache = RecommendationCache()
            
            # 清除特定用户的缓存
            cache.invalidate_user_recommendations(user_id)
            cache.invalidate_user_similarity(user_id)
            
            # 重建兴趣图谱
            builder = InterestGraphBuilder()
            builder.build_user_interest_graph()
            
            # 重新计算相似度
            calculator = SimilarityCalculator()
            calculator.calculate_all_user_similarities()
            
            end_time = time.time()
            duration = end_time - start_time
            self._print_status(f'✓ 用户 {user_id} 的推荐数据更新完成 (耗时: {duration:.2f}秒)')
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ 更新用户 {user_id} 的推荐数据失败: {str(e)}')
            )
            return False

    def _update_all_users(self):
        """更新所有用户的推荐数据"""
        try:
            user_ids = User.objects.values_list('id', flat=True)
            total_users = len(user_ids)
            self._print_status(f'开始更新 {total_users} 个用户的推荐数据...')
            
            success_count = 0
            start_time = time.time()
            
            for i, user_id in enumerate(user_ids, 1):
                if self._update_specific_user(user_id):
                    success_count += 1
                self.stdout.write(f'\r进度: {i}/{total_users}', ending='')
                sys.stdout.flush()
            
            self.stdout.write('')
            end_time = time.time()
            duration = end_time - start_time
            self._print_status(f'完成更新 {success_count}/{total_users} 个用户的数据 (总耗时: {duration:.2f}秒)')
            return True
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ 更新所有用户数据失败: {str(e)}')
            )
            return False

    def _full_update(self):
        """完整更新"""
        success_count = 0
        total_steps = 3
        
        if self._update_interest_graph():
            success_count += 1
        
        if self._update_user_similarities():
            success_count += 1
            
        if self._clear_recommendation_cache():
            success_count += 1
        
        if success_count == total_steps:
            self._print_status('✓ 完整更新成功完成!')
        else:
            self.stdout.write(
                self.style.WARNING(f'⚠ 完整更新部分成功 ({success_count}/{total_steps})')
            )