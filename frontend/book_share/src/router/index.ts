import { createRouter, createWebHistory } from 'vue-router'

import AuthView from '../views/AuthView.vue'
import Login from '../components/auth/Login.vue'
import Register from '../components/auth/Register.vue'
import RegisterSuccess from '@/components/auth/RegisterSuccess.vue'
import Profile from '../views/ProfileView.vue'
import BookListDetail from '../views/BookListDetailView.vue'  // 新增书单详情页路由
import UserView from '@/views/UserView.vue'
import BookView from '@/views/BookView.vue'


const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('../views/HomeView.vue')
    },
    {
      path: '/auth',
      name: 'Auth',
      component: AuthView,
      children:[
        {
          path: '/login',
          name: 'Login',
          component: Login,
        },
        {
          path: '/register',
          name: 'Register',
          component: Register,
        },
        {
          path: '/register-success',
          name: 'RegisterSuccess',
          component: RegisterSuccess,
        },
      ]
    },
    {
      path: '/profile',
      name: 'Profile',
      component: Profile,
    },
    {
      path: '/booklist/:id',
      name: 'BookListDetail',
      component: BookListDetail,
      props: true
    },
    {
      path: '/user/:id',
      name: 'UserProfile',
      component: UserView,
      props: true
    },
    {
      path: '/book/:id',
      name: 'Book',
      component: BookView,
      props: true
    },
    {
      path: '/search/books',
      name: 'SearchBooks',
      component: () => import('../views/SearchBooksView.vue'),
      props: route => ({
        q: route.query.q,
        tag: route.query.tag,
        author: route.query.author,
        publisher: route.query.publisher,
        isbn: route.query.isbn
      })
    },
    {
      path: '/search/users',
      name: 'SearchUsers',
      component: () => import('../views/SearchUsersView.vue'),
      props: route => ({ q: route.query.q })
    },
    {
      path: '/search/book-lists',
      name: 'SearchBookLists',
      component: () => import('../views/SearchBookListsView.vue'),
      props: route => ({ q: route.query.q })
    }
  ],
})

export default router