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

**先启动后端（端口 8000）：**

```bash
cd backend
venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
```

**再启动前端（以下方式任选一种）：**

**方式一：使用 VS Code Live Server（推荐）**
- 在 VS Code 中打开 `frontend/index.html`
- 点击右下角 "Go Live" 或右键选择 "Open with Live Server"
- 会自动打开浏览器访问 `http://127.0.0.1:5500`

**方式二：使用 Python 静态服务器**
```bash
# 在项目根目录执行
python -m http.server 3000 --bind 127.0.0.1 --directory frontend
```
然后浏览器访问：**`http://localhost:3000`** 或 **`http://127.0.0.1:3000`**

**方式三：直接双击打开（不推荐，部分功能可能受限）**
- 直接双击 `frontend/index.html` 用浏览器打开
- 注意：某些浏览器的安全策略可能限制 `file://` 协议下的功能

### 3. 使用

1. 确保后端已启动（http://localhost:8000）
2. 打开前端页面
3. 输入 GitHub 仓库地址，例如：`https://github.com/ripperhe/Bob`
4. 点击"开始分析"，等待 AI 分析完成
5. 查看 7 大维度分析报告
6. 使用源码问答功能深入理解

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

## 常见问题

**Q: 前端页面显示空白或无法加载？**
- 检查后端是否已启动（访问 http://localhost:8000/api/projects 看是否有返回）
- 确保使用 `http://localhost:3000` 访问，而不是 `file://` 协议

**Q: 分析时提示 API 错误？**
- 检查 `backend/.env` 中的 `DEEPSEEK_API_KEY` 是否已正确配置

## 未来发展

- [ ] 支持 GitLab、Gitee 等更多代码托管平台
- [ ] 文件级代码导航与跳转
- [ ] 分析结果导出为 PDF/Markdown
- [ ] 多模型支持（OpenAI、Claude、本地模型）
- [ ] 代码变更对比分析
