// src/utils/apiConfig.ts
// API 配置文件
const API_BASE_URL = import.meta.env.MODE === 'production' 
  ? 'https://your-production-domain.com/api/v1'  // 生产环境 API 地址
  : 'http://localhost:8000/api/v1';              // 开发环境 API 地址

// 如果你想在开发环境中通过代理解决跨域问题，也可以这样配置：
// const API_BASE_URL = '/api';  // 在 vite.config.js 中配置代理

export default API_BASE_URL;

// 或者，如果你希望更灵活地配置不同的环境变量
export const API_CONFIG = {
  BASE_URL: API_BASE_URL,
  TIMEOUT: 10000, // 请求超时时间 10s
};