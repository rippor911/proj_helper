# Project Helper（项目学习助手）

帮助用户快速读懂任意开源项目源码，AI 生成通俗易懂的完整分析报告。

## 使用方法

### 1. 配置环境

```bash
# 后端
cd backend
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key

python -m venv venv
venv\Scripts\pip install fastapi uvicorn python-multipart aiosqlite pydantic pydantic-settings GitPython aiofiles python-dotenv httpx numpy
```

### 2. 启动服务

```bash
# 启动后端（端口 8000）
cd backend
venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000

# 前端直接用浏览器打开 frontend/index.html
# 或使用任意静态服务器
python -m http.server 3000 --directory frontend
```

### 3. 使用

1. 打开前端页面
2. 输入 GitHub 仓库地址
3. 等待 AI 分析完成
4. 查看 7 大维度分析报告
5. 使用源码问答功能深入理解

## 项目简介

- **自动克隆**：输入 GitHub 地址自动拉取代码
- **智能分析**：AI 分析技术栈、目录结构、核心模块、数据流、设计模式
- **实时进度**：分析过程实时推送进度
- **自动缓存**：已分析项目自动缓存，无需重复分析
- **交互问答**：针对源码进行流式对话问答
- **傻子也能懂**：使用类比和通俗语言解释复杂概念

## 技术栈

- 后端：Python FastAPI + SQLite + DeepSeek API
- 前端：Vue 3 + Highlight.js + Marked（单 HTML 文件，零构建）

## 未来发展

- [ ] 支持 GitLab、Gitee 等更多代码托管平台
- [ ] 文件级代码导航与跳转
- [ ] 分析结果导出为 PDF/Markdown
- [ ] 多模型支持（OpenAI、Claude、本地模型）
- [ ] 代码变更对比分析
