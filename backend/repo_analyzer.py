import os
import re
import git
import asyncio
from pathlib import Path
from typing import List, Dict, Any
from config import get_settings

settings = get_settings()

# 要忽略的文件和目录
IGNORE_PATTERNS = [
    r'\.git',
    r'node_modules',
    r'__pycache__',
    r'\.venv',
    r'venv',
    r'\.env',
    r'dist',
    r'build',
    r'\.idea',
    r'\.vscode',
    r'\.pytest_cache',
    r'\.mypy_cache',
    r'\.tox',
    r'\.egg-info',
    r'\.eggs',
    r'\.coverage',
    r'htmlcov',
    r'\.DS_Store',
    r'Thumbs\.db',
    r'\.lock',
    r'package-lock\.json',
    r'yarn\.lock',
    r'pnpm-lock\.yaml',
    r'\.min\.(js|css)$',
    r'\.map$',
    r'\.ico$',
    r'\.png$',
    r'\.jpg$',
    r'\.jpeg$',
    r'\.gif$',
    r'\.svg$',
    r'\.woff$',
    r'\.woff2$',
    r'\.ttf$',
    r'\.eot$',
    r'\.mp4$',
    r'\.mp3$',
    r'\.wav$',
    r'\.zip$',
    r'\.tar$',
    r'\.gz$',
    r'\.rar$',
    r'\.7z$',
    r'\.pdf$',
    r'\.doc$',
    r'\.docx$',
]

IGNORE_REGEX = re.compile('|'.join(IGNORE_PATTERNS))

def should_ignore(path: str) -> bool:
    return bool(IGNORE_REGEX.search(path))

def clone_repo(repo_url: str, clone_dir: str) -> str:
    """克隆仓库到本地，返回本地路径"""
    repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')
    local_path = Path(clone_dir) / repo_name

    if local_path.exists():
        import shutil
        shutil.rmtree(local_path)

    git.Repo.clone_from(repo_url, str(local_path), depth=1)
    return str(local_path)

def get_directory_tree(local_path: str, max_depth: int = 4) -> str:
    """生成目录树结构"""
    path = Path(local_path)
    lines = []

    def tree(p: Path, prefix: str = "", depth: int = 0):
        if depth > max_depth:
            return
        try:
            entries = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except PermissionError:
            return

        entries = [e for e in entries if not should_ignore(str(e))]
        for i, entry in enumerate(entries):
            is_last = i == len(entries) - 1
            connector = "└── " if is_last else "├── "
            lines.append(f"{prefix}{connector}{entry.name}")
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                tree(entry, prefix + extension, depth + 1)

    lines.append(path.name + "/")
    tree(path)
    return "\n".join(lines)

def get_code_files(local_path: str, max_files: int = 50) -> List[Dict[str, Any]]:
    """获取代码文件列表和内容摘要"""
    path = Path(local_path)
    files = []

    for p in path.rglob("*"):
        if p.is_file() and not should_ignore(str(p)):
            try:
                size = p.stat().st_size
                if size > settings.MAX_FILE_SIZE:
                    continue
                content = p.read_text(encoding='utf-8', errors='ignore')
                rel_path = str(p.relative_to(path))
                files.append({
                    "path": rel_path,
                    "size": size,
                    "content": content,
                    "lines": len(content.splitlines())
                })
            except Exception:
                continue

    # 按重要性排序（优先核心代码文件）
    def importance(f):
        name = f["path"].lower()
        score = 0
        if "readme" in name: score += 100
        if "main" in name or "app" in name or "index" in name: score += 50
        if "config" in name or "settings" in name: score += 40
        if "router" in name or "controller" in name: score += 30
        if "model" in name or "schema" in name: score += 20
        return score

    files.sort(key=importance, reverse=True)
    return files[:max_files]

def detect_tech_stack(local_path: str) -> Dict[str, Any]:
    """检测技术栈"""
    path = Path(local_path)
    tech_stack = {
        "languages": set(),
        "frameworks": set(),
        "tools": set(),
        "dependencies": []
    }

    # 检测语言
    ext_map = {
        '.py': 'Python', '.js': 'JavaScript', '.ts': 'TypeScript',
        '.jsx': 'React', '.tsx': 'React', '.vue': 'Vue',
        '.go': 'Go', '.rs': 'Rust', '.java': 'Java',
        '.rb': 'Ruby', '.php': 'PHP', '.cs': 'C#',
        '.cpp': 'C++', '.c': 'C', '.h': 'C/C++',
        '.swift': 'Swift', '.kt': 'Kotlin', '.scala': 'Scala',
        '.r': 'R', '.m': 'Objective-C', '.sh': 'Shell',
        '.dart': 'Dart', '.lua': 'Lua', '.ex': 'Elixir'
    }

    for p in path.rglob("*"):
        if p.is_file() and not should_ignore(str(p)):
            ext = p.suffix.lower()
            if ext in ext_map:
                tech_stack["languages"].add(ext_map[ext])

    # 检测框架和工具
    framework_signatures = {
        'package.json': ['Node.js'],
        'requirements.txt': ['Python'],
        'Cargo.toml': ['Rust'],
        'go.mod': ['Go'],
        'pom.xml': ['Java/Maven'],
        'build.gradle': ['Java/Gradle'],
        'Gemfile': ['Ruby'],
        'composer.json': ['PHP'],
        'Dockerfile': ['Docker'],
        'docker-compose.yml': ['Docker Compose'],
        'Makefile': ['Make'],
        'CMakeLists.txt': ['CMake'],
        'setup.py': ['Python'],
        'pyproject.toml': ['Python'],
    }

    for sig, techs in framework_signatures.items():
        if (path / sig).exists():
            for tech in techs:
                tech_stack["tools"].add(tech)

    # 读取依赖文件
    if (path / 'package.json').exists():
        try:
            import json
            pkg = json.loads((path / 'package.json').read_text())
            deps = list(pkg.get('dependencies', {}).keys())[:20]
            tech_stack["dependencies"].extend(deps)
            if 'react' in str(deps).lower():
                tech_stack["frameworks"].add('React')
            if 'vue' in str(deps).lower():
                tech_stack["frameworks"].add('Vue')
            if 'express' in str(deps).lower():
                tech_stack["frameworks"].add('Express')
            if 'next' in str(deps).lower():
                tech_stack["frameworks"].add('Next.js')
        except Exception:
            pass

    if (path / 'requirements.txt').exists():
        try:
            reqs = (path / 'requirements.txt').read_text().splitlines()
            tech_stack["dependencies"].extend([r.strip() for r in reqs if r.strip() and not r.startswith('#')][:20])
        except Exception:
            pass

    tech_stack["languages"] = list(tech_stack["languages"])
    tech_stack["frameworks"] = list(tech_stack["frameworks"])
    tech_stack["tools"] = list(tech_stack["tools"])

    return tech_stack

def extract_file_summaries(files: List[Dict]) -> str:
    """提取文件摘要"""
    summaries = []
    for f in files[:20]:
        content = f["content"]
        lines = content.splitlines()
        # 提取前30行作为预览
        preview = "\n".join(lines[:30])
        summaries.append(f"### {f['path']}\n```\n{preview}\n```\n")
    return "\n".join(summaries)
