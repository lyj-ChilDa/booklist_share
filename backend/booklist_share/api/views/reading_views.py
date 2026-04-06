import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, F, Avg
from django.utils import timezone
from datetime import timedelta
from ..models import User, Book, UserBookRelation, Review, BookContributor
from .common import authenticate_user


@csrf_exempt
def reading_list_handler(request):
    """处理阅读清单列表相关的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_reading_list(request)
    elif request.method == 'POST':
        return add_to_reading_list(request)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_reading_list(request):
    """获取阅读清单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    status_param = request.GET.get('status', None)
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)
    sort = request.GET.get('sort', 'updated_at')  # 'updated_at' 或 'created_at'

    # 构建查询条件
    filters = Q(user=user)
    
    if status_param:
        if status_param in ['want_to_read', 'reading', 'read']:
            filters &= Q(status=status_param)
        else:
            return JsonResponse({
                'code': 400,
                'message': '状态参数无效',
                'data': {}
            }, status=400)

    # 查询用户书籍关系
    relations = UserBookRelation.objects.filter(filters).select_related('book').order_by(
        '-updated_at' if sort == 'updated_at' else '-created_at'
    )

    # 分页
    paginator = Paginator(relations, limit)
    relations_page = paginator.get_page(page)

    # 按状态分组
    if not status_param:
        all_relations = UserBookRelation.objects.filter(user=user).select_related('book')
        
        want_to_read_data = []
        reading_data = []
        read_data = []
        
        for relation in all_relations:
            # 获取书籍的作者信息
            contributors = BookContributor.objects.filter(
                book=relation.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
            
            book_data = {
                'id': relation.book.id,
                'title': relation.book.title,
                'author': authors,  # 返回数组而不是字符串
                'cover_url': relation.book.cover_url
            }
            
            relation_data = {
                'id': relation.id,
                'book_id': relation.book.id,
                'book': book_data,
                'status': relation.status,
                'rating': relation.rating,
                'added_at': relation.created_at.isoformat(),
                'updated_at': relation.updated_at.isoformat()
            }
            
            # 添加特定状态的额外字段
            if relation.status == 'reading':
                relation_data['start_date'] = relation.start_date.isoformat() if relation.start_date else None
            elif relation.status == 'read':
                relation_data['rating'] = relation.rating
                relation_data['finish_date'] = relation.finish_date.isoformat() if relation.finish_date else None
            elif relation.status == 'want_to_read':
                relation_data['added_at'] = relation.created_at.isoformat()
                
            if relation.status == 'want_to_read':
                want_to_read_data.append(relation_data)
            elif relation.status == 'reading':
                reading_data.append(relation_data)
            elif relation.status == 'read':
                read_data.append(relation_data)

        response_data = {
            'want_to_read': want_to_read_data,  # 直接返回数组
            'reading': reading_data,             # 直接返回数组
            'read': read_data,                   # 直接返回数组
        }
        
        pagination_data = {
            'page': page,
            'limit': limit,
            'total': all_relations.count()
        }
    else:
        # 如果指定了状态，则只返回该状态的数据
        relations_data = []
        for relation in relations_page:
            # 获取书籍的作者信息
            contributors = BookContributor.objects.filter(
                book=relation.book
            ).select_related('contributor')
            authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']
            
            book_data = {
                'id': relation.book.id,
                'title': relation.book.title,
                'author': authors,  # 返回数组而不是字符串
                'cover_url': relation.book.cover_url
            }
            
            relation_data = {
                'id': relation.id,
                'book_id': relation.book.id,
                'book': book_data,
                'status': relation.status,
                'rating': relation.rating,
                'added_at': relation.created_at.isoformat(),
                'updated_at': relation.updated_at.isoformat()
            }
            
            # 添加特定状态的额外字段
            if relation.status == 'reading':
                relation_data['start_date'] = relation.start_date.isoformat() if relation.start_date else None
            elif relation.status == 'read':
                relation_data['rating'] = relation.rating
                relation_data['finish_date'] = relation.finish_date.isoformat() if relation.finish_date else None
            elif relation.status == 'want_to_read':
                relation_data['added_at'] = relation.created_at.isoformat()
                
            relations_data.append(relation_data)

        response_data = {
            status_param: relations_data,  # 直接返回数组
        }
        
        pagination_data = {
            'page': relations_page.number,
            'limit': limit,
            'total': paginator.count
        }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': response_data,
        'pagination': pagination_data  # 确保pagination属性存在
    })


def add_to_reading_list(request):
    """添加到阅读清单"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    book_id = data.get('book_id')
    status = data.get('status', 'want_to_read')  # 默认为想读
    start_date_str = data.get('start_date')

    if not book_id:
        return JsonResponse({
            'code': 400,
            'message': '书籍ID是必填项',
            'data': {}
        }, status=400)

    if status not in ['want_to_read', 'reading', 'read']:
        return JsonResponse({
            'code': 400,
            'message': '无效的阅读状态',
            'data': {}
        }, status=400)

    try:
        book = Book.objects.get(id=book_id)
    except Book.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '书籍不存在',
            'data': {}
        }, status=404)

    # 检查是否已存在关系
    existing_relation = UserBookRelation.objects.filter(user=user, book=book).first()
    if existing_relation:
        return JsonResponse({
            'code': 409,
            'message': '书籍已在阅读清单中',
            'data': {}
        }, status=409)

    # 处理开始日期
    start_date = None
    if start_date_str and status in ['reading', 'read']:
        try:
            from datetime import datetime
            start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00')).date()
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': '日期格式无效',
                'data': {}
            }, status=400)
    elif status in ['reading', 'read']:
        # 如果没有提供开始日期但状态为reading或read，自动设置为今天
        from datetime import date
        start_date = date.today()

    # 处理完成日期
    finish_date = None
    if status == 'read':
        if data.get('finish_date'):
            try:
                from datetime import datetime
                finish_date = datetime.fromisoformat(data.get('finish_date').replace('Z', '+00:00')).date()
            except ValueError:
                return JsonResponse({
                    'code': 400,
                    'message': '完成日期格式无效',
                    'data': {}
                }, status=400)
        else:
            # 如果没有提供完成日期但状态为read，自动设置为今天
            from datetime import date
            finish_date = date.today()

    # 创建新的关系
    relation = UserBookRelation.objects.create(
        user=user,
        book=book,
        status=status,
        start_date=start_date,
        finish_date=finish_date
    )

    # 增加书籍计数
    if status == 'want_to_read':
        book.want_read_count = F('want_read_count') + 1
    elif status == 'reading':
        book.reading_count = F('reading_count') + 1
    elif status == 'read':
        book.read_count = F('read_count') + 1
    
    book.save(update_fields=['want_read_count', 'reading_count', 'read_count'])

    # 准备响应数据
    contributors = BookContributor.objects.filter(
        book=book
    ).select_related('contributor')
    authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

    book_data = {
        'id': book.id,
        'title': book.title,
        'author': ', '.join(authors),
        'cover_url': book.cover_url
    }

    response_data = {
        'id': relation.id,
        'book_id': book.id,
        'status': relation.status,
        'rating': relation.rating,
        'start_date': relation.start_date.isoformat() if relation.start_date else None,
        'finish_date': relation.finish_date.isoformat() if relation.finish_date else None,
        'added_at': relation.created_at.isoformat(),
        'updated_at': relation.updated_at.isoformat(),
        'book': book_data
    }

    return JsonResponse({
        'code': 201,
        'message': '添加成功',
        'data': response_data
    })


@csrf_exempt
def reading_detail_handler(request, relation_id):
    """处理阅读详情相关的请求，根据HTTP方法分发处理"""
    if request.method == 'GET':
        return get_reading_detail(request, relation_id)
    elif request.method == 'PUT':
        return update_reading_status(request, relation_id)
    elif request.method == 'DELETE':
        return remove_from_reading_list(request, relation_id)
    else:
        return JsonResponse({
            'code': 405,
            'message': '方法不允许',
            'data': {}
        }, status=405)


def get_reading_detail(request, relation_id):
    """获取阅读详情"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        relation = UserBookRelation.objects.select_related('book').get(
            id=relation_id,
            user=user
        )
    except UserBookRelation.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '阅读记录不存在',
            'data': {}
        }, status=404)

    # 获取书籍的作者信息
    contributors = BookContributor.objects.filter(
        book=relation.book
    ).select_related('contributor')
    authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

    book_data = {
        'id': relation.book.id,
        'isbn': relation.book.isbn,
        'title': relation.book.title,
        'subtitle': relation.book.subtitle,
        'author': authors,  # 返回数组而不是字符串
        'publisher': relation.book.publisher,
        'cover_url': relation.book.cover_url,
        'summary': relation.book.summary
    }

    relation_data = {
        'id': relation.id,
        'book_id': relation.book.id,
        'status': relation.status,
        'rating': relation.rating,
        'start_date': relation.start_date.isoformat() if relation.start_date else None,
        'finish_date': relation.finish_date.isoformat() if relation.finish_date else None,
        'added_at': relation.created_at.isoformat(),
        'updated_at': relation.updated_at.isoformat(),
        'book': book_data
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': relation_data
    })


def update_reading_status(request, relation_id):
    """更新阅读状态"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        relation = UserBookRelation.objects.select_related('book').get(
            id=relation_id,
            user=user
        )
    except UserBookRelation.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '阅读记录不存在',
            'data': {}
        }, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'code': 400,
            'message': '无效的JSON格式',
            'data': {}
        }, status=400)

    # 保存原始状态
    old_status = relation.status
    
    # 更新状态
    new_status = data.get('status')
    if new_status and new_status in ['want_to_read', 'reading', 'read']:
        old_status = relation.status
        relation.status = new_status
        
        # 更新书籍计数
        if old_status != new_status:
            book = relation.book
            # 减少旧状态计数
            if old_status == 'want_to_read':
                book.want_read_count = F('want_read_count') - 1
            elif old_status == 'reading':
                book.reading_count = F('reading_count') - 1
            elif old_status == 'read':
                book.read_count = F('read_count') - 1
            
            # 增加新状态计数
            if new_status == 'want_to_read':
                book.want_read_count = F('want_read_count') + 1
            elif new_status == 'reading':
                book.reading_count = F('reading_count') + 1
            elif new_status == 'read':
                book.read_count = F('read_count') + 1
            
            book.save(update_fields=['want_read_count', 'reading_count', 'read_count'])

    # 更新开始阅读日期
    start_date = data.get('start_date')
    if start_date:
        try:
            from datetime import datetime
            relation.start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00')).date()
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': '日期格式无效',
                'data': {}
            }, status=400)

    # 更新完成阅读日期
    finish_date = data.get('finish_date')
    if finish_date:
        try:
            from datetime import datetime
            relation.finish_date = datetime.fromisoformat(finish_date.replace('Z', '+00:00')).date()
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': '日期格式无效',
                'data': {}
            }, status=400)

    # 检查是否需要自动设置日期
    today = timezone.now().date()
    if old_status == 'want_to_read' and new_status == 'reading' and not relation.start_date:
        relation.start_date = today
    elif old_status == 'reading' and new_status == 'read' and not relation.finish_date:
        relation.finish_date = today

    relation.save(update_fields=['status', 'rating', 'start_date', 'finish_date', 'updated_at'])

    # 准备响应数据
    contributors = BookContributor.objects.filter(
        book=relation.book
    ).select_related('contributor')
    authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

    book_data = {
        'id': relation.book.id,
        'title': relation.book.title,
        'author': authors,  # 返回数组而不是字符串
        'cover_url': relation.book.cover_url
    }

    response_data = {
        'id': relation.id,
        'book_id': relation.book.id,
        'book': book_data,
        'status': relation.status,
        'rating': relation.rating,
        'start_date': relation.start_date.isoformat() if relation.start_date else None,
        'finish_date': relation.finish_date.isoformat() if relation.finish_date else None,
        'updated_at': relation.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '更新成功',
        'data': response_data
    })


def remove_from_reading_list(request, relation_id):
    """从阅读清单移除"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({
            'code': 401,
            'message': '认证失败',
            'data': {}
        }, status=401)

    try:
        relation = UserBookRelation.objects.select_related('book').get(
            id=relation_id,
            user=user
        )
    except UserBookRelation.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '阅读记录不存在',
            'data': {}
        }, status=404)

    book = relation.book
    status = relation.status

    # 删除关系
    relation.delete()

    # 更新书籍计数
    if status == 'want_to_read':
        book.want_read_count = F('want_read_count') - 1
    elif status == 'reading':
        book.reading_count = F('reading_count') - 1
    elif status == 'read':
        book.read_count = F('read_count') - 1

    book.save(update_fields=['want_read_count', 'reading_count', 'read_count'])

    # 检查是否有书评
    has_review = Review.objects.filter(user=user, book=book).exists()

    response_data = {
        'book_id': book.id,
        'has_review': has_review
    }

    return JsonResponse({
        'code': 200,
        'message': '已从阅读清单移除',
        'data': response_data
    })


@require_http_methods(["GET"])
def get_reading_timeline(request):
    """获取阅读时间线（已读完的书籍）"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({'code': 401, 'message': '认证失败', 'data': {}}, status=401)

    year = request.GET.get('year', None)
    month = request.GET.get('month', None)
    page = int(request.GET.get('page', 1))
    limit = min(int(request.GET.get('limit', 20)), 100)

    # 构建查询条件
    filters = Q(user=user, status='read')
    
    if year:
        try:
            year = int(year)
            filters &= Q(finish_date__year=year)
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': '年份参数无效',
                'data': {}
            }, status=400)
        
        if month:
            try:
                month = int(month)
                filters &= Q(finish_date__month=month)
            except ValueError:
                return JsonResponse({
                    'code': 400,
                    'message': '月份参数无效',
                    'data': {}
                }, status=400)

    # 查询已读的书籍
    relations = UserBookRelation.objects.filter(filters).select_related(
        'book'
    ).order_by('-finish_date')

    # 分页
    paginator = Paginator(relations, limit)
    relations_page = paginator.get_page(page)

    timeline_data = []
    for relation in relations_page:
        contributors = BookContributor.objects.filter(
            book=relation.book
        ).select_related('contributor')
        authors = [bc.contributor.name for bc in contributors if bc.role_type == 'author']

        item_data = {
            'id': relation.id,
            'book_id': relation.book.id,
            'finish_date': relation.finish_date.isoformat() if relation.finish_date else None,
            'rating': relation.rating,
            'book': {
                'id': relation.book.id,
                'title': relation.book.title,
                'author': ', '.join(authors),
                'cover_url': relation.book.cover_url
            }
        }
        timeline_data.append(item_data)

    pagination = {
        'page': relations_page.number,
        'limit': limit,
        'total': paginator.count
    }

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': timeline_data,
        'pagination': pagination
    })


def get_reading_stats(request):
    """获取阅读统计数据"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({'code': 401, 'message': '认证失败', 'data': {}}, status=401)

    year = request.GET.get('year', None)

    # 构建查询条件
    filters = Q(user=user)
    if year:
        try:
            year = int(year)
            filters &= Q(created_at__year=year)
        except ValueError:
            return JsonResponse({
                'code': 400,
                'message': '年份参数无效',
                'data': {}
            }, status=400)

    # 查询所有用户书籍关系
    relations = UserBookRelation.objects.filter(user=user)

    # 按状态统计
    stats = {
        'total': relations.count(),
        'want_to_read': relations.filter(status='want_to_read').count(),
        'reading': relations.filter(status='reading').count(),
        'read': relations.filter(status='read').count(),
    }

    # 计算平均评分 - 过滤掉负值评分（未评分）
    rated_relations = relations.filter(status='read', rating__isnull=False, rating__gte=0)
    avg_rating = rated_relations.aggregate(Avg('rating'))['rating__avg']
    stats['average_rating'] = round(float(avg_rating) if avg_rating else 0.0, 1)

    # 评分分布（只统计实际存在的评分段，过滤掉负值评分）
    rating_dist = {}
    for rating_value in rated_relations.values_list('rating', flat=True):
        rounded_rating = round(float(rating_value) * 2) / 2  # 四舍五入到0.5的倍数
        str_rating = str(rounded_rating)
        rating_dist[str_rating] = rating_dist.get(str_rating, 0) + 1
    stats['rating_distribution'] = rating_dist

    # 按年份统计 - 过滤掉负值评分
    yearly_stats = {}
    years = UserBookRelation.objects.filter(
        user=user,
        status='read',
        finish_date__isnull=False
    ).dates('finish_date', 'year')
    
    for yr in years:
        year_data = UserBookRelation.objects.filter(
            user=user,
            status='read',
            finish_date__year=yr.year
        )
        
        # 过滤掉负值评分
        avg_rating = year_data.filter(rating__gte=0).aggregate(Avg('rating'))['rating__avg']
        yearly_stats[str(yr.year)] = {
            'read': year_data.count(),
            'average_rating': round(float(avg_rating) if avg_rating else 0.0, 1)
        }
    stats['by_year'] = yearly_stats

    # 按月份统计最近12个月 - 过滤掉负值评分
    monthly_stats = {}
    now = timezone.now()
    for i in range(12):
        month_date = now - timedelta(days=30*i)
        month_key = month_date.strftime('%Y-%m')
        
        count = UserBookRelation.objects.filter(
            user=user,
            status='read',
            finish_date__year=month_date.year,
            finish_date__month=month_date.month,
            rating__gte=0  # 只统计非负值评分
        ).count()
        
        if count > 0:
            monthly_stats[month_key] = count
    stats['by_month'] = monthly_stats

    return JsonResponse({
        'code': 200,
        'message': '获取成功',
        'data': stats
    })


@csrf_exempt
@require_http_methods(["PUT"])
def rate_book(request, relation_id):
    """为已读的书籍评分"""
    user = authenticate_user(request)
    if not user:
        return JsonResponse({'code': 401, 'message': '认证失败', 'data': {}}, status=401)

    try:
        relation = UserBookRelation.objects.select_related('book').get(id=relation_id, user=user)
    except UserBookRelation.DoesNotExist:
        return JsonResponse({
            'code': 404,
            'message': '阅读记录不存在',
            'data': {}
        }, status=404)

    # 只有已读的书籍才能评分
    if relation.status != 'read':
        return JsonResponse({
            'code': 400,
            'message': '只有已读的书籍才能评分',
            'data': {}
        }, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'code': 400, 'message': '无效的JSON格式', 'data': {}}, status=400)

    if 'rating' not in data:
        return JsonResponse({
            'code': 400,
            'message': '评分是必填字段',
            'data': {}
        }, status=400)

    rating = data['rating']
    if not isinstance(rating, (int, float)) or rating < 1.0 or rating > 10.0 or (rating * 2) % 1 != 0:
        return JsonResponse({
            'code': 400,
            'message': '评分必须是1.0-10.0之间的数字，且步长为0.5',
            'data': {}
        }, status=400)

    # 保存旧评分用于后续计算
    old_rating = relation.rating
    book = relation.book

    # 更新评分
    relation.rating = rating
    relation.save(update_fields=['rating', 'updated_at'])

    # 更新书籍的平均评分和评分人数
    # 如果之前有评分，则替换该评分；如果之前没有评分，则新增一个评分
    if old_rating is not None:
        # 之前有评分，现在更新评分，总评分人数不变
        # 总评分 = 原平均分 * 原评分数
        total_score = float(book.rating_avg) * book.rating_count
        # 新总评分 = 原总评分 - 旧评分 + 新评分
        new_total_score = total_score - float(old_rating) + rating
        # 新平均分 = 新总评分 / 原评分数
        if book.rating_count > 0:
            book.rating_avg = round(new_total_score / book.rating_count, 1)
        else:
            # 特殊情况：如果原评分数为0但rating_avg不为0（数据异常）
            book.rating_avg = round(rating, 1)
    else:
        # 之前没有评分，现在新增评分，评分人数+1
        # 总评分 = 原平均分 * 原评分数 + 新评分
        total_score = float(book.rating_avg) * book.rating_count + rating
        # 新评分数 = 原评分数 + 1
        new_rating_count = book.rating_count + 1
        # 新平均分 = 总评分 / 新评分数
        if new_rating_count > 0:
            book.rating_avg = round(total_score / new_rating_count, 1)
        else:
            book.rating_avg = round(rating, 1)
        # 更新评分人数
        book.rating_count = new_rating_count

    book.save(update_fields=['rating_avg', 'rating_count'])

    response_data = {
        'id': relation.id,
        'book_id': relation.book.id,
        'rating': relation.rating,
        'updated_at': relation.updated_at.isoformat()
    }

    return JsonResponse({
        'code': 200,
        'message': '评分成功',
        'data': response_data
    })