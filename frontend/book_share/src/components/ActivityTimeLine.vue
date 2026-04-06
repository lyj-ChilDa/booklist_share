<template>
  <el-timeline style="padding-left: 5px;">
    <el-timeline-item 
      v-for="(group, index) in groupedActivities" 
      :key="index" 
      :timestamp="group.date" 
      placement="top"
    >
      <el-card :body-style="{paddingBottom: '0px'}">
        <div 
          v-for="(activity, actIndex) in group.activities" 
          :key="actIndex" 
          style="margin-bottom: 15px; padding-bottom: 10px;" 
          :style="actIndex !== group.activities.length - 1 ? 'border-bottom: 1px solid #eee;' : ''"
        >
          <!-- 用户信息区域 -->
          <div class="user-info" v-if="activity.user">
            <el-avatar 
              :size="30" 
              :src="activity.user.avatar_url || defaultAvatar" 
              @click="$router.push(`/user/${activity.user.id}`)"
              style="cursor: pointer; margin-right: 8px;"
            />
            <span 
              class="user-nickname" 
              @click="$router.push(`/user/${activity.user.id}`)"
              style="cursor: pointer; color: #409eff;"
            >
              {{ activity.user.nickname }} (@{{ activity.user.username }})
            </span>
          </div>
          
          <div style="font-weight: bold; margin-bottom: 8px;">
            {{ activityType(activity.action_type) }}
          </div>
          <Booklist 
            v-if="activity.action_type == 'create_book_list'" 
            :list="activity.target" 
            :id="activity.target_id"
          />
          <BookComment 
            v-else-if="activity.action_type == 'write_comment'" 
            :target="activity.target"
          />
          <FinishRead 
            v-else-if="activity.action_type == 'finish_book'" 
            :target="activity.target"
            :rating="Number(activity.target?.rating)/2"
          />
        </div>
      </el-card>
    </el-timeline-item>
  </el-timeline>
</template>

<script setup lang="ts">
import BookComment from '@/components/activity/BookComment.vue';
import Booklist from '@/components/activity/Booklist.vue';
import FinishRead from '@/components/activity/FinishRead.vue';
import { useRouter } from 'vue-router';
import { computed } from 'vue';

const router = useRouter();

// 默认头像
const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b0d39583f48206768a7534e55bcpng.png';

// 定义类型
interface User {
  id: number;
  username: string;
  nickname: string;
  avatar_url: string | null;
}

interface Activity {
  id: number;
  action_type: string;
  timestamp: string;
  target: any;
  target_id: number;
  user?: User; // 可选的用户信息
}

interface GroupedActivity {
  date: string;
  activities: Activity[];
}

interface Props {
  activities: Activity[];
}

const props = defineProps<Props>();

// 按日期分组活动
const groupActivitiesByDate = (activities: Activity[]): GroupedActivity[] => {
  if (!activities || activities.length === 0) return []
  
  const grouped: Record<string, Activity[]> = {}
  activities.forEach(activity => {
    const date = formatDate(activity.timestamp)
    if (!grouped[date]) {
      grouped[date] = []
    }
    grouped[date].push(activity)
  })
  
  // 转换为数组格式并按日期排序（最新的在前）
  return Object.entries(grouped).map(([date, items]) => ({
    date,
    activities: items.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()) // 按时间戳降序排列
  })).sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime()) // 按日期降序排列
}

// 格式化日期
const formatDate = (dateString: string): string => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleDateString('zh-CN');
};

const activityType = (type: string): string => {
  switch(type){
    case 'create_book_list':
      return '创建了书单'
    case 'finish_book':
      return '读完了一本书'
    case 'write_review':
      return '撰写了书评'
    case 'write_comment':
      return '发表短评'
    default:
      return type
  }
}

const groupedActivities = computed(() => {
  return groupActivitiesByDate(props.activities);
});
</script>

<style scoped>
.user-info {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}

.user-nickname {
  font-weight: normal;
}
</style>