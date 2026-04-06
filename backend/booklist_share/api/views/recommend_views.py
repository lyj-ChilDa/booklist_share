"""
推荐系统视图模块
包含用户兴趣向量计算、相似用户推荐、书籍推荐等功能
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.core.cache import cache
from django.db.models import Q, F, Count, Avg
from django.utils import timezone
from django.conf import settings
from django.db import transaction
import json
import redis
import numpy as np
import scipy.sparse as sp
from scipy.spatial.distance import cosine
from sklearn.cluster import MiniBatchKMeans  # 使用MiniBatchKMeans替代KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from collections import defaultdict
import logging
from ..models import (
    ClusterCenter, User, Book, Review, Tag, BookTag, UserBookRelation, 
    UserBookTag, UserFollow, UserInterestVector, UserCluster, BookContributor, Comment,
)
from .common import authenticate_user


logger = logging.getLogger(__name__)


def get_user_interest_vector(user_id):
    """
    根据用户行为计算兴趣向量 - 只考虑系统标签
    包括：评分、书评、标签使用等
    """
    # 获取所有系统标签
    system_tag_names = set(Tag.objects.filter(is_system=True).values_list('name', flat=True))
    
    # 如果没有系统标签，返回空向量
    if not system_tag_names:
        return {}

    # 获取用户评分的书籍
    rated_books = UserBookRelation.objects.filter(
        user_id=user_id,
        rating__isnull=False
    ).select_related('book')

    # 获取用户发布的书评
    user_reviews = Review.objects.filter(user_id=user_id).select_related('book')

    # 获取用户发布的短评
    user_short_reviews = Comment.objects.filter(user_id=user_id).select_related('book')

    # 获取用户给书籍打的标签
    user_book_tags = UserBookTag.objects.filter(
        user_id=user_id,
        tag__name__in=system_tag_names  # 只考虑系统标签
    ).select_related('tag')

    # 获取用户阅读的书籍（非评分的）
    read_books = UserBookRelation.objects.filter(
        user_id=user_id,
        status='read'
    ).exclude(
        book_id__in=rated_books.values_list('book_id', flat=True)
    ).select_related('book')

    # 统计各类行为的标签权重 - 只考虑系统标签
    tag_weights = defaultdict(float)

    # 评分权重 (权重系数 1.0)
    for relation in rated_books:
        if relation.rating < 0:
            continue  # 跳过未评分的书籍
        # 只考虑系统标签
        book_tags = BookTag.objects.filter(
            book=relation.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            # 评分权重 = 评分 * 0.5 (标准化到0-5)
            normalized_rating = float(relation.rating) / 2.0 if relation.rating else 0.0
            # 确保权重非负
            tag_weights[book_tag.tag.name] += max(0.0, normalized_rating * 1.0)

    # 书评权重 (权重系数 0.8)
    for review in user_reviews:
        # 只考虑系统标签
        book_tags = BookTag.objects.filter(
            book=review.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            # 确保权重非负
            tag_weights[book_tag.tag.name] += max(0.0, 0.8)

    # 短评权重 (权重系数 0.5)
    for comment in user_short_reviews:
        # 只考虑系统标签
        book_tags = BookTag.objects.filter(
            book=comment.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            # 确保权重非负
            tag_weights[book_tag.tag.name] += max(0.0, 0.5)

    # 用户标签权重 (权重系数 0.6) - 只考虑用户标记的系统标签
    for user_tag in user_book_tags:
        # 确保权重非负
        tag_weights[user_tag.tag.name] += max(0.0, 0.6)

    # 阅读权重 (权重系数 0.1)
    for relation in read_books:
        # 只考虑系统标签
        book_tags = BookTag.objects.filter(
            book=relation.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            # 确保权重非负
            tag_weights[book_tag.tag.name] += max(0.0, 0.1)

    # 确保所有权重都是非负的
    for tag_name, weight in tag_weights.items():
        tag_weights[tag_name] = max(0.0, weight)

    # 过滤掉权重非常小的标签，避免噪音
    filtered_weights = {k: v for k, v in tag_weights.items() if v > 0.01}
    
    return dict(filtered_weights)


def get_user_interest_vector_batch(user_ids):
    """
    批量获取多个用户的兴趣向量 - 减少数据库查询次数
    """
    from django.db.models import Case, When, Value, FloatField
    
    # 预先获取所有系统标签
    system_tag_names = set(Tag.objects.filter(is_system=True).values_list('name', flat=True))
    if not system_tag_names:
        return {user_id: {} for user_id in user_ids}

    # 批量获取用户相关数据
    user_relations = UserBookRelation.objects.filter(
        user_id__in=user_ids,
        rating__isnull=False
    ).select_related('book').prefetch_related(
        'book__booktag_set__tag'
    )

    user_reviews = Review.objects.filter(user_id__in=user_ids)\
        .select_related('book').prefetch_related('book__booktag_set__tag')

    user_comments = Comment.objects.filter(user_id__in=user_ids)\
        .select_related('book').prefetch_related('book__booktag_set__tag')

    user_book_tags = UserBookTag.objects.filter(
        user_id__in=user_ids,
        tag__name__in=system_tag_names
    ).select_related('tag')

    # 构建批量处理结果
    results = {user_id: defaultdict(float) for user_id in user_ids}

    # 批量处理评分数据
    for relation in user_relations:
        if relation.rating < 0:
            continue
        book_tags = BookTag.objects.filter(
            book=relation.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        
        for book_tag in book_tags:
            normalized_rating = float(relation.rating) / 2.0
            results[relation.user_id][book_tag.tag.name] += max(0.0, normalized_rating * 1.0)

    # 批量处理书评数据
    for review in user_reviews:
        book_tags = BookTag.objects.filter(
            book=review.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            results[review.user_id][book_tag.tag.name] += max(0.0, 0.8)

    # 批量处理短评数据
    for comment in user_comments:
        book_tags = BookTag.objects.filter(
            book=comment.book,
            tag__name__in=system_tag_names
        ).select_related('tag')
        for book_tag in book_tags:
            results[comment.user_id][book_tag.tag.name] += max(0.0, 0.5)

    # 批量处理用户标签数据
    for user_tag in user_book_tags:
        results[user_tag.user_id][user_tag.tag.name] += max(0.0, 0.6)

    # 过滤权重
    for user_id in user_ids:
        results[user_id] = {k: v for k, v in results[user_id].items() if v > 0.01}

    return results


def update_user_interest_vector(user_id):
    """
    更新用户的兴趣向量到数据库 - 只使用系统标签
    """
    interest_vector = get_user_interest_vector(user_id)
    
    # 使用事务确保数据一致性
    with transaction.atomic():
        # 批量删除旧的兴趣向量
        UserInterestVector.objects.filter(user_id=user_id).delete()
        
        if not interest_vector:
            # 如果没有计算出兴趣向量，则无需创建
            return
        
        # 批量获取所有涉及的系统标签，避免重复查询
        tag_names = list(interest_vector.keys())
        existing_tags = {tag.name: tag for tag in Tag.objects.filter(
            name__in=tag_names,
            is_system=True  # 只考虑系统标签
        )}
        
        # 创建不存在的系统标签（如果需要）
        missing_tag_names = set(tag_names) - set(existing_tags.keys())
        if missing_tag_names:
            # 创建缺失的系统标签
            new_tags = [Tag(name=name, is_system=True) for name in missing_tag_names]
            Tag.objects.bulk_create(new_tags, ignore_conflicts=True)
            # 重新获取所有标签
            all_tags = {tag.name: tag for tag in Tag.objects.filter(
                name__in=tag_names,
                is_system=True
            )}
        else: 
            all_tags = existing_tags
        
        # 准备要创建的对象列表
        vectors_to_create = []
        for tag_name, weight in interest_vector.items():
            # 过滤掉权重为0或很小的标签，避免不必要的存储
            if weight > 0.01:  # 只保留权重大于0.01的标签
                tag = all_tags[tag_name]
                vector = UserInterestVector(
                    user_id=user_id,
                    tag=tag,
                    weight=weight,
                    source_type='computed'
                )
                vectors_to_create.append(vector)
        
        # 批量创建兴趣向量
        if vectors_to_create:
            UserInterestVector.objects.bulk_create(vectors_to_create, batch_size=1000)


def calculate_similarity(user_vector1, user_vector2):
    """
    优化的相似度计算函数，减少重复操作
    """
    # 获取所有标签名称的并集
    all_tags = set(user_vector1.keys()).union(set(user_vector2.keys()))
    
    if not all_tags:
        return 0.0
    
    # 直接构建向量数组
    vec1 = np.fromiter((max(0.0, user_vector1.get(tag, 0)) for tag in all_tags), dtype=float)
    vec2 = np.fromiter((max(0.0, user_vector2.get(tag, 0)) for tag in all_tags), dtype=float)
    
    # 计算L2范数
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    # 计算余弦相似度
    dot_product = np.dot(vec1, vec2)
    similarity = dot_product / (norm1 * norm2)
    
    # 确保相似度在合理范围内 [0, 1]
    similarity = max(0.0, min(1.0, similarity))
    
    return similarity


def get_user_vector_dict(user_id):
    """
    获取用户的兴趣向量字典 - 优化查询
    """
    vectors = UserInterestVector.objects.filter(user_id=user_id)
    # 确保所有权重都是非负的
    return {vector.tag.name: max(0.0, vector.weight) for vector in vectors}


def normalize_user_vector(user_vector):
    """
    归一化用户向量，使其L2范数为1 - 只针对系统标签向量
    """
    if not user_vector:
        return user_vector
    
    # 提取权重值
    weights = list(user_vector.values())
    if not weights:
        return user_vector
    
    # 计算L2范数
    norm = np.linalg.norm(weights)
    
    if norm == 0:
        return user_vector
    
    # 归一化
    normalized_vector = {}
    for tag, weight in user_vector.items():
        normalized_weight = max(0.0, weight / norm)  # 确保归一化后的权重也是非负的
        normalized_vector[tag] = normalized_weight
    
    return normalized_vector

@require_http_methods(["GET"])
def check_user_interest_vector(request):
    """
    检查用户是否存在兴趣向量
    """
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    # 检查用户是否存在兴趣向量
    has_interest_vector = UserInterestVector.objects.filter(user_id=user.id).exists()
    
    # 获取用户兴趣向量的数量（可选信息）
    vector_count = UserInterestVector.objects.filter(user_id=user.id).count()
    
    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': {
            'has_interest_vector': has_interest_vector,
            'vector_count': vector_count,
            'user_id': user.id
        }
    })

@csrf_exempt
@require_http_methods(["POST"])
def cold_start_user(request):
    """
    用户冷启动接口 - 根据前端传递的标签为新用户初始化兴趣向量和聚类
    """
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        data = json.loads(request.body)
        selected_tags = data.get('tags', [])  # 前端传递的标签列表
        
        if not isinstance(selected_tags, list) or len(selected_tags) == 0:
            return JsonResponse({
                'code': 400,
                'message': '请提供至少一个标签',
                'data': {}
            }, status=400)
        
        # 验证标签是否存在于系统中（只接受系统标签）
        system_tags = Tag.objects.filter(name__in=selected_tags, is_system=True)
        valid_tag_names = set(system_tags.values_list('name', flat=True))
        invalid_tags = [tag for tag in selected_tags if tag not in valid_tag_names]
        
        if invalid_tags:
            return JsonResponse({
                'code': 400,
                'message': f'以下标签不存在或不是系统标签: {invalid_tags}',
                'data': {}
            }, status=400)
        
        # 为用户创建初始兴趣向量
        create_initial_interest_vector(user.id, selected_tags)
        
        # 为用户分配初始聚类
        cluster_id = assign_new_user_to_cluster(user.id)
        
        # 返回成功响应
        return JsonResponse({
            'code': 200,
            'message': '用户冷启动成功',
            'data': {
                'cluster_id': cluster_id,
                'selected_tags': selected_tags,
                'user_id': user.id
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON数据',
            'data': {}
        }, status=400)
    except Exception as e:
        logger.error(f"用户冷启动失败: {str(e)}")
        return JsonResponse({
            'code': 500,
            'message': '服务器内部错误',
            'data': {}
        }, status=500)


def create_initial_interest_vector(user_id, selected_tags):
    """
    根据用户选择的标签创建初始兴趣向量
    """
    with transaction.atomic():
        # 删除旧的兴趣向量
        UserInterestVector.objects.filter(user_id=user_id).delete()
        
        # 获取有效的系统标签
        system_tags = Tag.objects.filter(name__in=selected_tags, is_system=True)
        
        # 创建初始兴趣向量，给每个标签相同的权重
        vectors_to_create = []
        base_weight = 1.0  # 初始权重
        for tag in system_tags:
            vector = UserInterestVector(
                user_id=user_id,
                tag=tag,
                weight=base_weight,
                source_type='manual_selection'  # 标记为手动选择
            )
            vectors_to_create.append(vector)
        
        # 批量创建兴趣向量
        if vectors_to_create:
            UserInterestVector.objects.bulk_create(vectors_to_create, batch_size=1000)
        
        logger.info(f"为用户 {user_id} 创建了 {len(vectors_to_create)} 个初始兴趣向量")


def perform_clustering():
    """
    执行用户聚类 - 使用稀疏矩阵优化内存，并记录聚类中心
    """
    # 获取所有有向量的用户
    user_ids = UserInterestVector.objects.values_list('user_id', flat=True).distinct()
    user_count = len(user_ids)
    
    if user_count < 2:
        logger.info("用户数量不足，无法进行聚类")
        return
    
    logger.info(f"开始对 {user_count} 个用户进行聚类...")
    print(f"开始对 {user_count} 个用户进行聚类...")

    # 根据总用户数计算合适的聚类数量
    max_users_per_cluster = 6000
    n_clusters = max(10, min(user_count // max_users_per_cluster, 50)+1)
    
    logger.info(f"计划使用 {n_clusters} 个聚类，预计每个聚类 {user_count // n_clusters} 个用户")
    print(f"计划使用 {n_clusters} 个聚类，预计每个聚类 {user_count // n_clusters} 个用户")

    # 获取所有系统标签并建立映射
    system_tag_names = list(Tag.objects.filter(is_system=True).values_list('name', flat=True))
    tag_to_idx = {tag: idx for idx, tag in enumerate(system_tag_names)}
    
    logger.info(f"总共发现 {len(system_tag_names)} 个系统标签")
    print(f"总共发现 {len(system_tag_names)} 个系统标签")

    # 分批处理用户向量以节省内存
    batch_size = 5000
    all_user_ids = list(user_ids)
    
    # 构建稀疏矩阵
    rows, cols, data = [], [], []
    
    for batch_start in range(0, len(all_user_ids), batch_size):
        batch_end = min(batch_start + batch_size, len(all_user_ids))
        batch_user_ids = all_user_ids[batch_start:batch_end]
        
        batch_vectors = UserInterestVector.objects.filter(
            user_id__in=batch_user_ids
        ).select_related('tag')
        
        for vector in batch_vectors:
            if vector.tag.name in tag_to_idx:  # 只考虑系统标签
                user_idx = all_user_ids.index(vector.user_id)
                tag_idx = tag_to_idx[vector.tag.name]
                weight = max(0.0, vector.weight)
                
                if weight > 0:  # 只添加非零权重
                    rows.append(user_idx)
                    cols.append(tag_idx)
                    data.append(weight)
    
    # 创建稀疏矩阵
    feature_matrix = sp.csr_matrix(
        (data, (rows, cols)), 
        shape=(len(all_user_ids), len(system_tag_names)),
        dtype=np.float64
    )
    
    logger.info(f"稀疏矩阵密度: {feature_matrix.nnz / (feature_matrix.shape[0] * feature_matrix.shape[1]):.4f}")
    print(f"稀疏矩阵密度: {feature_matrix.nnz / (feature_matrix.shape[0] * feature_matrix.shape[1]):.4f}")

    # 使用MiniBatchKMeans进行聚类
    kmeans = MiniBatchKMeans(
        n_clusters=n_clusters, 
        random_state=42,
        batch_size=min(1000, max(len(all_user_ids)//4, 100)),  
        max_iter=100
    )
    
    logger.info(f"开始执行聚类算法，用户数: {feature_matrix.shape[0]}, 特征数: {feature_matrix.shape[1]}, 聚类数: {n_clusters}")
    print(f"开始执行聚类算法，用户数: {feature_matrix.shape[0]}, 特征数: {feature_matrix.shape[1]}, 聚类数: {n_clusters}")
    
    cluster_labels = kmeans.fit_predict(feature_matrix)
    
    # 保存聚类中心信息
    save_cluster_centers(kmeans.cluster_centers_, tag_to_idx)
    
    # 更新用户聚类信息，而不是删除重建
    update_user_cluster_info(all_user_ids, cluster_labels, timezone.now())
    
    logger.info(f"完成用户聚类，共{n_clusters}个聚类，处理了{len(all_user_ids)}个用户")
    print(f"完成用户聚类，共{n_clusters}个聚类，处理了{len(all_user_ids)}个用户")


def update_user_cluster_info(all_user_ids, cluster_labels, update_time):
    """
    更新用户聚类信息
    """
    # 准备批量更新的数据
    clusters_to_update = []
    for i, user_id in enumerate(all_user_ids):
        cluster = UserCluster(
            user_id=user_id,  # 直接使用user_id避免额外查询
            cluster_id=int(cluster_labels[i]),
            updated_at=update_time
        )
        clusters_to_update.append(cluster)
    
    # 使用bulk_create配合update_conflicts参数来实现upsert操作
    # 由于Django版本兼容性，我们使用更通用的方法
    batch_size = 1000
    for i in range(0, len(clusters_to_update), batch_size):
        batch = clusters_to_update[i:i+batch_size]
        # 批量更新或创建用户聚类信息
        for cluster_info in batch:
            UserCluster.objects.update_or_create(
                user_id=cluster_info.user_id,
                defaults={
                    'cluster_id': cluster_info.cluster_id,
                    'updated_at': cluster_info.updated_at
                }
            )


def save_cluster_centers(cluster_centers, tag_to_idx):
    """
    保存聚类中心信息到数据库
    """
    # 清除旧的聚类中心信息
    ClusterCenter.objects.all().delete()
    
    # 创建新的聚类中心信息
    centers_to_create = []
    idx_to_tag = {v: k for k, v in tag_to_idx.items()}  # 反向映射
    
    for cluster_id, center in enumerate(cluster_centers):
        # 将向量转换为字符串格式存储
        center_vector_str = ','.join([str(val) for val in center])
        tag_names_str = ','.join(list(idx_to_tag.values()))  # 存储所有标签名称
        
        center_record = ClusterCenter(
            cluster_id=cluster_id,
            center_vector=center_vector_str,  # 存储为字符串
            tag_names=tag_names_str,  # 存储为字符串
            updated_at=timezone.now()
        )
        centers_to_create.append(center_record)
    
    # 批量创建聚类中心记录
    if centers_to_create:
        ClusterCenter.objects.bulk_create(centers_to_create, batch_size=1000)
    
    logger.info(f"已保存 {len(cluster_centers)} 个聚类中心")


def assign_new_user_to_cluster(user_id):
    """
    为新用户分配聚类，用于冷启动快速归类
    """
    # 获取用户兴趣向量
    user_vector = get_user_vector_dict(user_id)
    
    if not user_vector:
        # 如果用户没有兴趣向量，分配到默认聚类或随机聚类
        default_cluster_id = 0
        UserCluster.objects.update_or_create(
            user_id=user_id,
            defaults={
                'cluster_id': default_cluster_id,
                'updated_at': timezone.now()
            }
        )
        return default_cluster_id
    
    # 获取所有聚类中心
    cluster_centers = ClusterCenter.objects.all()
    
    if not cluster_centers.exists():
        # 如果没有聚类中心，运行聚类算法
        perform_clustering()
        cluster_centers = ClusterCenter.objects.all()
    
    best_cluster_id = None
    best_similarity = -1
    
    # 计算用户向量与各聚类中心的相似度
    for center in cluster_centers:
        center_vector = parse_cluster_center_vector(center.center_vector)
        center_tag_names = center.tag_names.split(',')
        
        # 构建中心向量字典
        center_vector_dict = dict(zip(center_tag_names, center_vector))
        
        # 计算相似度
        similarity = calculate_similarity(user_vector, center_vector_dict)
        
        if similarity > best_similarity:
            best_similarity = similarity
            best_cluster_id = center.cluster_id
    
    # 将用户分配到最相似的聚类
    if best_cluster_id is not None:
        UserCluster.objects.update_or_create(
            user_id=user_id,
            defaults={
                'cluster_id': best_cluster_id,
                'updated_at': timezone.now()
            }
        )
    
    return best_cluster_id


def parse_cluster_center_vector(center_vector_str):
    """
    解析聚类中心向量字符串为浮点数列表
    """
    if not center_vector_str:
        return []
    try:
        return [float(x) for x in center_vector_str.split(',')]
    except Exception as e:
        logger.error(f"解析聚类中心向量时出错: {e}")
        return []


def parse_cluster_center_tags(tag_names_str):
    """
    解析聚类中心标签名称字符串为标签列表
    """
    if not tag_names_str:
        return []
    try:
        return tag_names_str.split(',')
    except Exception as e:
        logger.error(f"解析聚类中心标签时出错: {e}")
        return []

def get_similar_users(request):
    """
    获取同频书友推荐 - 优化版本，限制相似度计算数量，排除已关注的用户
    """
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    limit = min(int(request.GET.get('limit', 10)), 20)
    print(f"获取同频书友推荐: user_id={user.id}, limit={limit}")
    
    # 尝试从Redis获取缓存的推荐结果
    cache_key = f"recommendations:similar_users:{user.id}"
    cached_result = cache.get(cache_key)
    if cached_result:
        cached_result = json.loads(cached_result)

    if cached_result:
        return JsonResponse({
            'code': 200,
            'message': 'success',
            'data': cached_result['data'],
            'updated_at': cached_result['updated_at']
        })

    # 计算当前用户的兴趣向量
    current_user_vector = get_user_vector_dict(user.id)
    if not current_user_vector:
        # 如果当前用户没有兴趣向量，返回空结果
        empty_result = {
            'code': 200,
            'message': 'success',
            'data': [],
            'updated_at': timezone.now().isoformat()
        }
        # 缓存空结果
        cache.set(cache_key, json.dumps(empty_result), timeout=3600)  # 1小时过期
        return JsonResponse(empty_result)

    # 获取当前用户的聚类信息
    try:
        current_cluster = UserCluster.objects.get(user=user)
        cluster_id = current_cluster.cluster_id
        
        # 获取同一聚类中的其他用户
        similar_users = UserCluster.objects.filter(
            cluster_id=cluster_id
        ).exclude(
            user=user
        ).select_related('user')
        
        # 获取这些用户的基本信息
        potential_users = User.objects.filter(
            id__in=similar_users.values_list('user_id', flat=True),
            is_active=True
        )
    except UserCluster.DoesNotExist:
        # 如果当前用户没有聚类信息，获取所有活跃用户（限制数量以提高性能）
        potential_users = User.objects.filter(
            is_active=True
        ).exclude(id=user.id)[:500]  # 限制为500个用户以提高性能

    # 获取用户已关注的用户ID列表，用于排除
    followed_user_ids = set(
        UserFollow.objects.filter(follower=user).values_list('following_id', flat=True)
    )

    # 过滤掉已关注的用户
    potential_users = potential_users.exclude(id__in=followed_user_ids)

    # 如果聚类中的用户过多，进行二次采样以提高性能
    potential_users_list = list(potential_users)
    if len(potential_users_list) > 5000:  # 如果同一聚类用户超过5000，进行采样
        import random
        sampled_users = random.sample(potential_users_list, 5000)
    else:
        sampled_users = potential_users_list

    # 批量获取所有用户的向量，避免N+1查询问题
    user_ids = [u.id for u in sampled_users]
    all_user_vectors = {}
    user_vectors_qs = UserInterestVector.objects.filter(user_id__in=user_ids).select_related('tag')
    
    for vector in user_vectors_qs:
        if vector.user_id not in all_user_vectors:
            all_user_vectors[vector.user_id] = {}
        all_user_vectors[vector.user_id][vector.tag.name] = max(0.0, vector.weight)

    # 计算相似度（限制计算数量）
    similar_users_data = []
    for target_user in sampled_users:
        target_user_vector = all_user_vectors.get(target_user.id, {})
        if target_user_vector:
            # 使用预计算的向量进行相似度计算
            similarity = calculate_similarity(current_user_vector, target_user_vector)
            if similarity > 0.3:  # 相似度过滤
                similar_users_data.append({
                    'user': target_user,
                    'similarity': similarity
                })

    # 按相似度排序
    similar_users_data.sort(key=lambda x: x['similarity'], reverse=True)

    # 限制数量
    similar_users_data = similar_users_data[:limit]

    # 构建响应数据
    result = []
    for item in similar_users_data:
        target_user = item['user']
        similarity = item['similarity']
        
        # 使用预计算的向量
        target_user_vector = all_user_vectors.get(target_user.id, {})
        
        # 获取共同标签（优化：使用集合操作）
        current_user_tags = set(current_user_vector.keys())
        target_user_tags = set(target_user_vector.keys())
        common_tags = list(current_user_tags.intersection(target_user_tags))[:5]  # 最多5个
        
        # 获取共同阅读的书籍（优化：批量查询）
        current_books_set = set(
            UserBookRelation.objects.filter(user=user).values_list('book_id', flat=True)
        )
        target_books_set = set(
            UserBookRelation.objects.filter(user=target_user).values_list('book_id', flat=True)
        )
        common_book_ids = list(current_books_set.intersection(target_books_set))[:5]  # 最多5本
        
        # 获取目标用户最近阅读的书籍
        recent_relations = UserBookRelation.objects.filter(
            user=target_user,
            status='read'
        ).select_related('book').order_by('-updated_at')[:3]
        recent_books = []
        for rel in recent_relations:
            contributors = BookContributor.objects.filter(
                book=rel.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
            
            recent_books.append({
                'id': rel.book.id,
                'title': rel.book.title,
                'cover_url': rel.book.cover_url
            })
        
        # 生成推荐原因 - 传入预计算的向量
        recommendation_reasons = generate_recommendation_reasons(
            user, target_user, current_user_vector, target_user_vector, 
            common_tags, common_book_ids, all_user_vectors
        )
        
        user_data = {
            'user_id': target_user.id,
            'similarity_score': round(similarity, 2),
            'username': target_user.username,
            'nickname': target_user.nickname or target_user.username,
            'avatar_url': target_user.avatar_url,
            'bio': target_user.bio,
            'common_tags': common_tags,
            'common_books_count': len(common_book_ids),
            'recent_books': recent_books,
            'recommendation_reasons': recommendation_reasons,
        }
        result.append(user_data)

    # 保存到缓存
    cache.set(cache_key, json.dumps({
        'data': result,
        'updated_at': timezone.now().isoformat()
    }), 86400)  # 24小时过期

    return JsonResponse({
        'code': 200,
        'message': 'success',
        'data': result,
        'updated_at': timezone.now().isoformat()
    })


def generate_recommendation_reasons(current_user, target_user, current_user_vector, target_user_vector, common_tags, common_book_ids, all_user_vectors):
    """
    优化的推荐原因生成函数，减少数据库查询
    """
    reasons = []
    
    # 1. 共同兴趣标签
    if common_tags:
        reasons.append({
            'type': 'common_interests',
            'title': '共同兴趣',
            'description': f'你们都喜欢 {", ".join(common_tags[:3])} 等书籍类型',
            'details': common_tags[:5]
        })

    # 2. 共同阅读的书籍
    if common_book_ids:
        common_books = Book.objects.filter(id__in=common_book_ids[:3])  # 最多3本示例
        book_titles = [book.title for book in common_books]
        reasons.append({
            'type': 'common_reading',
            'title': '共同阅读',
            'description': f'你们都读过 {"、".join(book_titles)} 等书籍',
            'details': book_titles
        })

    # 3. 相似的评分偏好 - 优化：使用缓存的用户向量
    # 先检查是否有评分数据
    current_rated_books = UserBookRelation.objects.filter(
        user=current_user,
        rating__isnull=False
    ).values('book_id', 'rating')
    
    target_rated_books = UserBookRelation.objects.filter(
        user=target_user,
        rating__isnull=False
    ).values('book_id', 'rating')
    
    if current_rated_books.exists() and target_rated_books.exists():
        # 构建评分映射
        current_ratings = {item['book_id']: item['rating'] for item in current_rated_books}
        target_ratings = {item['book_id']: item['rating'] for item in target_rated_books}

        # 找到两人共同评分的书籍
        common_rated_books = set(current_ratings.keys()).intersection(set(target_ratings.keys()))

        # 只考虑评分接近的书籍（差异小于等于1分）
        similar_rated_books = [
            book_id for book_id in common_rated_books 
            if abs(current_ratings[book_id] - target_ratings[book_id]) <= 1.0
        ]

        if similar_rated_books:
            similar_books = Book.objects.filter(id__in=similar_rated_books[:3])
            book_titles = [book.title for book in similar_books]
            reasons.append({
                'type': 'similar_ratings',
                'title': '相似评分',
                'description': f'你们对 {"、".join(book_titles)} 等书籍的评价很相似',
                'details': book_titles
            })

    # 4. 相似的书评活动 - 优化：减少重复查询
    # 批量获取当前用户和目标用户的所有评论书籍
    user_ids_to_check = [current_user.id, target_user.id]
    all_reviews = Review.objects.filter(user_id__in=user_ids_to_check).values('user_id', 'book_id')
    
    current_reviewed_books = {item['book_id'] for item in all_reviews if item['user_id'] == current_user.id}
    target_reviewed_books = {item['book_id'] for item in all_reviews if item['user_id'] == target_user.id}
    
    common_reviewed_books = list(current_reviewed_books.intersection(target_reviewed_books))

    if common_reviewed_books:
        reviewed_books = Book.objects.filter(id__in=common_reviewed_books[:3])
        book_titles = [book.title for book in reviewed_books]
        reasons.append({
            'type': 'common_reviews',
            'title': '共同评论',
            'description': f'你们都评论过 {"、".join(book_titles)} 等书籍',
            'details': book_titles
        })

    # 5. 活跃度相似 - 使用缓存的向量数据
    # 直接使用all_user_vectors中的数据统计活跃度
    current_user_activity = len(current_user_vector)  # 使用向量长度作为活跃度的一个指标
    target_user_activity = len(target_user_vector)
    
    # 如果活跃度相近（差异不超过50%）
    if current_user_activity > 0 and target_user_activity > 0:
        activity_ratio = max(current_user_activity, target_user_activity) / min(current_user_activity, target_user_activity)
        if activity_ratio <= 1.5:  # 差异不超过50%
            reasons.append({
                'type': 'similar_activity',
                'title': '阅读活跃度相似',
                'description': '你们在平台上的阅读活跃度很相似',
                'details': f'您的活动数: {current_user_activity}, 对方活动数: {target_user_activity}'
            })

    return reasons


def get_book_recommendations(request):
    """
    获取书籍推荐 - 简化版，提高性能和新鲜度
    """
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    limit = min(int(request.GET.get('limit', 10)), 20)

    # 使用带随机因子的缓存键，避免完全相同的结果
    import time
    random_factor = int(time.time()) // 1800  # 每30分钟改变一次，增加新鲜感
    cache_key = f"recommendations:books:{user.id}:{random_factor}"
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return JsonResponse(json.loads(cached_result))

    # 获取用户的兴趣向量
    user_vector = get_user_vector_dict(user.id)
    
    if not user_vector:
        # 如果用户没有兴趣向量，返回热门书籍
        popular_books = Book.objects.order_by('-rating_avg', '-rating_count')[:limit]
        result = []
        for book in popular_books:
            contributors = BookContributor.objects.filter(
                book=book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
            
            result.append({
                'id': book.id,
                'title': book.title,
                'author': authors,
                'cover_url': book.cover_url,
                'rating_avg': float(book.rating_avg) if book.rating_avg is not None else 0.0,
                'recommendation_reason': '热门推荐'
            })
    else:
        # 简单推荐逻辑
        result = simple_recommendation_logic(user, user_vector, limit)

    # 构建响应
    response_data = {
        'code': 200,
        'message': 'success',
        'data': result,
        'updated_at': timezone.now().isoformat()
    }
    
    # 缓存结果（较短时间以增加变化）
    cache.set(cache_key, json.dumps(response_data), timeout=1800)  # 30分钟
    
    return JsonResponse(response_data)


def simple_recommendation_logic(user, user_vector, limit=10):
    """
    简单的推荐逻辑
    """
    import random
    
    # 获取用户已读/在读的书籍
    user_book_ids = set(
        UserBookRelation.objects.filter(user=user).values_list('book_id', flat=True)
    ).union(
        set(Review.objects.filter(user=user).values_list('book_id', flat=True))
    ).union(
        set(Comment.objects.filter(user=user).values_list('book_id', flat=True))
    )
    
    # 获取系统标签
    system_tag_names = set(Tag.objects.filter(is_system=True).values_list('name', flat=True))
    
    # 查询用户未读的书籍（限制数量以提高性能）
    candidate_books = Book.objects.exclude(id__in=user_book_ids)[:1500]
    
    # 预加载书籍标签，避免N+1查询
    book_tags_map = {}
    book_ids = [book.id for book in candidate_books]
    book_tags = BookTag.objects.filter(
        book_id__in=book_ids,
        tag__name__in=system_tag_names
    ).select_related('tag')
    
    for bt in book_tags:
        if bt.book_id not in book_tags_map:
            book_tags_map[bt.book_id] = []
        book_tags_map[bt.book_id].append(bt.tag.name)
    
    # 计算每本书的相关性得分
    book_scores = []
    for book in candidate_books:
        tags = book_tags_map.get(book.id, [])
        # 只计算用户兴趣向量中存在的标签的权重
        score = sum(user_vector.get(tag, 0) for tag in tags if tag in user_vector)
        
        if score > 0:
            # 添加随机扰动，避免重复推荐
            perturbed_score = score * (1 + random.uniform(-0.03, 0.03))
            # 获取与用户兴趣匹配的标签
            matching_tags = [tag for tag in tags if tag in user_vector and user_vector[tag] > 0]
            book_scores.append((book, perturbed_score, matching_tags))
    
    # 按得分排序
    book_scores.sort(key=lambda x: x[1], reverse=True)
    
    # 返回前limit个推荐
    recommended_books = book_scores[:limit]
    
    # 构建返回结果
    result = []
    for book, score, matching_tags in recommended_books:
        contributors = BookContributor.objects.filter(
            book=book
        ).select_related('contributor')
        authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
        
        # 基于用户兴趣向量中的标签生成推荐理由
        if matching_tags:
            # 选择权重最高的几个标签
            sorted_tags = sorted(matching_tags, key=lambda t: user_vector[t], reverse=True)
            top_tags = sorted_tags[:3]  # 取权重最高的3个标签
            recommendation_reason = f'基于您对{", ".join(top_tags)}的兴趣'
        else:
            recommendation_reason = '热门推荐'
        
        result.append({
            'id': book.id,
            'title': book.title,
            'author': authors,
            'cover_url': book.cover_url,
            'rating_avg': float(book.rating_avg) if book.rating_avg is not None else 0.0,
            'recommendation_reason': recommendation_reason
        })
    
    return result


def update_all_user_vectors():
    """
    优化版批量更新所有用户向量 - 使用批量查询
    """
    users = User.objects.filter(is_active=True)
    user_count = users.count()
    
    logger.info(f"开始更新{user_count}个用户的兴趣向量...")
    print(f"开始更新{user_count}个用户的兴趣向量...")
    
    # 分批处理以节省内存和提高性能
    batch_size = 100
    processed_count = 0
    
    for i in range(0, user_count, batch_size):
        batch_user_ids = [user.id for user in users[i:i+batch_size]]
        
        # 批量获取这一批用户的兴趣向量
        batch_vectors = get_user_interest_vector_batch(batch_user_ids)
        
        # 逐个更新用户的兴趣向量
        for user_id, interest_vector in batch_vectors.items():
            try:
                # 使用事务确保数据一致性
                with transaction.atomic():
                    # 删除旧的兴趣向量
                    UserInterestVector.objects.filter(user_id=user_id).delete()
                    
                    if not interest_vector:
                        continue
                    
                    # 批量获取所有涉及的系统标签
                    tag_names = list(interest_vector.keys())
                    existing_tags = {tag.name: tag for tag in Tag.objects.filter(
                        name__in=tag_names,
                        is_system=True
                    )}
                    
                    # 创建不存在的系统标签
                    missing_tag_names = set(tag_names) - set(existing_tags.keys())
                    if missing_tag_names:
                        new_tags = [Tag(name=name, is_system=True) for name in missing_tag_names]
                        Tag.objects.bulk_create(new_tags, ignore_conflicts=True)
                        all_tags = {tag.name: tag for tag in Tag.objects.filter(
                            name__in=tag_names,
                            is_system=True
                        )}
                    else: 
                        all_tags = existing_tags
                    
                    # 准备要创建的对象列表
                    vectors_to_create = []
                    for tag_name, weight in interest_vector.items():
                        if weight > 0.01:
                            tag = all_tags[tag_name]
                            vector = UserInterestVector(
                                user_id=user_id,
                                tag=tag,
                                weight=weight,
                                source_type='computed'
                            )
                            vectors_to_create.append(vector)
                    
                    # 批量创建兴趣向量
                    if vectors_to_create:
                        UserInterestVector.objects.bulk_create(vectors_to_create, batch_size=1000)
                
                processed_count += 1
                
                # 每处理一定数量输出进度
                if processed_count % 500 == 0:
                    logger.info(f"已处理 {processed_count}/{user_count} 个用户")
                    print(f"已处理 {processed_count}/{user_count} 个用户")
                    
            except Exception as e:
                logger.error(f"更新用户 {user_id} 的兴趣向量时出错: {str(e)}")
    
    logger.info(f"已更新{processed_count}个用户的兴趣向量")
    print(f"已更新{processed_count}个用户的兴趣向量")


def run_clustering_task():
    """
    执行聚类任务（用于定期任务）
    """
    perform_clustering()
    logger.info("已完成用户聚类任务")


def validate_user_vectors():
    """
    验证用户向量是否存在问题（如负权重）
    """
    negative_weight_count = UserInterestVector.objects.filter(weight__lt=0).count()
    zero_weight_count = UserInterestVector.objects.filter(weight=0).count()
    
    logger.info(f"发现 {negative_weight_count} 个负权重向量")
    logger.info(f"发现 {zero_weight_count} 个零权重向量")
    
    if negative_weight_count > 0:
        logger.warning("检测到负权重向量，正在进行修复...")
        UserInterestVector.objects.filter(weight__lt=0).update(weight=0.0)
        logger.info("负权重向量修复完成")
    
    return {
        'negative_weights': negative_weight_count,
        'zero_weights': zero_weight_count
    }