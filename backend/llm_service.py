import os
import json
import httpx
from typing import AsyncGenerator, List, Dict, Any
from config import get_settings

settings = get_settings()

SYSTEM_PROMPT_ANALYSIS = """你是一位资深全栈工程师和技术文档专家。你的任务是为初学者详细分析开源项目源码，生成通俗易懂的报告。

要求：
1. 不假定用户有前置知识，对每个重要概念进行简单解释。如果无法简单解释，请给出学习方法和搜索关键词。
2. 使用生动的类比来解释复杂的技术概念，让"傻子也能懂"。
3. 功能驱动型解释：先说明这部分要做什么、达成什么效果，再解释实现方式。
4. 对可能产生质疑/理解偏差的部分，指出可以在代码的哪个位置找到相关实现。
5. 使用中文回答，技术术语保留英文。
6. 输出格式使用 Markdown，代码块标注语言类型。
"""

SYSTEM_PROMPT_CHAT = """你是一位耐心的技术导师，正在帮助用户理解开源项目源码。

要求：
1. 不假定用户有前置知识，对每个重要概念进行简单解释。
2. 使用生动的类比来解释复杂概念。
3. 功能驱动型解释：先说明要做什么，再解释怎么做。
4. 如果需要查看代码来回答，请告诉用户具体在哪个文件、哪一行。
5. 使用中文回答，技术术语保留英文。
6. 输出格式使用 Markdown，代码块标注语言类型。
"""

async def analyze_project(
    repo_name: str,
    tech_stack: Dict[str, Any],
    directory_tree: str,
    file_summaries: str
) -> Dict[str, str]:
    """使用 DeepSeek API 分析项目"""

    prompt = f"""请对以下开源项目进行详细分析，生成一份通俗易懂的完整报告。

项目名称：{repo_name}

技术栈：
- 语言：{', '.join(tech_stack.get('languages', []))}
- 框架：{', '.join(tech_stack.get('frameworks', []))}
- 工具：{', '.join(tech_stack.get('tools', []))}
- 主要依赖：{', '.join(tech_stack.get('dependencies', [])[:10])}

目录结构：
```
{directory_tree}
```

核心文件预览：
{file_summaries}

请生成以下7个部分的内容（使用Markdown格式）：

1. **项目概述**：这个项目是做什么的？解决了什么问题？用生活中的类比来解释。
2. **技术栈详解**：每个技术/框架是做什么的？为什么要用它？
3. **目录结构解读**：每个重要目录/文件的作用是什么？
4. **核心模块分析**：最重要的几个模块/文件的功能和实现逻辑。
5. **数据流与交互**：数据如何在系统中流动？各个部分如何协作？
6. **设计模式**：项目中使用了哪些设计模式？为什么要用？
7. **阅读建议**：给初学者的阅读顺序和学习建议。

请确保内容通俗易懂，避免过于抽象的描述。"""

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.DEEPSEEK_API_BASE}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT_ANALYSIS},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 8000
            },
            timeout=120.0
        )
        response.raise_for_status()
        result = response.json()
        content = result["choices"][0]["message"]["content"]

        # 解析内容到各个部分
        sections = parse_analysis_sections(content)
        return sections

def parse_analysis_sections(content: str) -> Dict[str, str]:
    """解析分析内容为各个部分"""
    sections = {
        "overview": "",
        "tech_stack": "",
        "directory_structure": "",
        "core_modules": "",
        "data_flow": "",
        "design_patterns": "",
        "reading_guide": ""
    }

    # 简单的基于标题的解析
    import re
    patterns = [
        ("overview", r"(?:1\.\s*)?\*\*项目概述\*\*|项目概述"),
        ("tech_stack", r"(?:2\.\s*)?\*\*技术栈详解\*\*|技术栈"),
        ("directory_structure", r"(?:3\.\s*)?\*\*目录结构解读\*\*|目录结构"),
        ("core_modules", r"(?:4\.\s*)?\*\*核心模块分析\*\*|核心模块"),
        ("data_flow", r"(?:5\.\s*)?\*\*数据流与交互\*\*|数据流"),
        ("design_patterns", r"(?:6\.\s*)?\*\*设计模式\*\*|设计模式"),
        ("reading_guide", r"(?:7\.\s*)?\*\*阅读建议\*\*|阅读建议"),
    ]

    # 找到所有章节的位置
    positions = []
    for key, pattern in patterns:
        for match in re.finditer(pattern, content, re.IGNORECASE):
            positions.append((match.start(), key))

    positions.sort()

    # 提取各章节内容
    for i, (start, key) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(content)
        section_content = content[start:end].strip()
        # 移除章节标题本身
        lines = section_content.split('\n')
        if len(lines) > 1:
            sections[key] = '\n'.join(lines[1:]).strip()
        else:
            sections[key] = section_content

    return sections

async def chat_stream(
    messages: List[Dict[str, str]],
    project_context: str = ""
) -> AsyncGenerator[str, None]:
    """流式对话"""

    system_msg = SYSTEM_PROMPT_CHAT
    if project_context:
        system_msg += f"\n\n当前项目上下文：\n{project_context}"

    all_messages = [{"role": "system", "content": system_msg}] + messages

    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            f"{settings.DEEPSEEK_API_BASE}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": all_messages,
                "temperature": 0.7,
                "max_tokens": 4000,
                "stream": True
            },
            timeout=120.0
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0]["delta"]
                        if "content" in delta:
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError):
                        continue
