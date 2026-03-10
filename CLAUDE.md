# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述
这是一个数据分类Agent服务项目，提供Web操作界面，支持：
- 上传xlsx格式的数据文件
- 实时查看文件处理过程日志
- 下载处理完成后的xlsx结果文件

## 核心架构
```
├── agent.py           # 核心业务逻辑类，对外提供三个接口
├── app.py             # Flask Web服务入口，处理HTTP请求和用户会话
├── templates/
│   └── index.html     # 单页前端界面
├── uploads/           # 上传文件临时存储目录
├── outputs/           # 处理结果文件存储目录
└── agentVenv/         # Python虚拟环境
```

### 核心类和接口
`DataClassificationAgent` (agent.py) 是业务核心类，包含三个对外接口：
1. `read_file(file_path: str) -> bool` - 读取上传的xlsx文件
2. `invoke(params: Dict) -> bool` - 执行数据分类处理逻辑
3. `write_file(output_path: str) -> bool` - 导出处理结果到xlsx文件
4. `get_logs() -> list` - 获取处理过程日志（用于前端实时展示）

### Web交互逻辑
- 每个用户会话独立持有一个Agent实例，数据互不干扰
- 前端通过定时轮询 `/logs` 接口实现实时日志展示（1秒拉取一次）
- 所有文件使用用户session ID前缀命名，避免冲突

## 常用命令
### 开发环境
```bash
# 激活虚拟环境
source agentVenv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动开发服务（默认端口5000，支持外部访问）
python app.py
```

### 依赖说明
- Flask: Web框架
- pandas: 数据处理
- openpyxl: Excel文件读写
