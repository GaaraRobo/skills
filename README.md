# A股财报分析 Agent

基于 **Claude Skills 架构** 的 A 股上市公司财务报表智能分析工具。

## 架构设计

```
┌──────────────────────────────────────────────┐
│                   用户输入                     │
│          "帮我分析贵州茅台的财报"                │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────┐
│              Orchestrator                     │
│         (Claude Tool-Use 循环)                │
│                                              │
│  1. 发送 query + tool 定义给 Claude           │
│  2. Claude 决定调用哪些 Skill                 │
│  3. 执行 Skill，结果回传 Claude               │
│  4. Claude 生成最终分析报告                   │
└──────────────────┬───────────────────────────┘
                   │
      ┌────────────┼────────────┐
      ▼            ▼            ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│ Skill 1  │ │ Skill 2  │ │ Skill N  │
│ 获取数据  │ │ 利润分析  │ │ 综合分析  │
└──────────┘ └──────────┘ └──────────┘
      │
      ▼
┌──────────────────────────────────────────────┐
│           Data Provider                       │
│   AKShare（新浪优先 / 东方财富回退）            │
└──────────────────────────────────────────────┘
```

## 可用技能 (Skills)

| 技能 | 说明 |
|------|------|
| `fetch_financial_data` | 获取三大财务报表原始数据 |
| `fetch_company_info` | 获取公司基本信息 |
| `analyze_income_statement` | 利润表深度分析（营收趋势、毛利率、费用结构） |
| `analyze_balance_sheet` | 资产负债表分析（资产结构、偿债能力） |
| `analyze_cash_flow` | 现金流量表分析（自由现金流、收现比、现金流类型判断） |
| `analyze_financial_ratios` | 财务比率综合分析（含杜邦分析分解 ROE） |
| `comprehensive_analysis` | 全面综合财报分析（一键生成完整报告） |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 Anthropic API Key
```

### 3. 运行

```bash
python main.py
```

### 4. 使用示例

```
> 帮我全面分析贵州茅台 600519 的财务状况
> 分析比亚迪 002594 的盈利能力和成长性
> 对比分析 600519 最近5年的现金流变化趋势
> 000858 的杜邦分析
```

## 交互命令

| 命令 | 说明 |
|------|------|
| 直接输入问题 | 自然语言提问，Agent 自动选择合适的技能 |
| `/save` | 保存上一次分析报告为 Markdown 文件 |
| `/reset` | 重置对话上下文 |
| `/skills` | 查看所有可用技能 |
| `/quit` | 退出程序 |

## 数据来源

- **在线数据**: 通过 [AKShare](https://github.com/akfamily/akshare) 获取新浪财经 / 东方财富数据（新浪优先，东方财富回退）

## 调试 data_provider

`data_provider` 模块内置了 CLI 调试入口，可单独运行以检查数据获取和解析是否正常。

```bash
python -m agent.tools.data_provider [股票代码] [选项]
```

### 常用命令

```bash
# 获取贵州茅台三表 + 公司信息（默认最近 3 期）
python -m agent.tools.data_provider 600519

# 只看利润表，最近 2 期
python -m agent.tools.data_provider 600519 -t income -n 2

# 只看公司基本信息
python -m agent.tools.data_provider 600519 -t info

# 查看原始 DataFrame（列名、shape、前 N 行），用于排查接口返回格式
python -m agent.tools.data_provider 600519 -t balance --raw

# 开启 DEBUG 日志，查看接口调用链路和异常详情
python -m agent.tools.data_provider 600519 -v
```

### 参数说明

| 参数 | 说明 |
|------|------|
| `stock` | 股票代码，默认 `600519`（贵州茅台） |
| `-t, --type` | 报表类型：`income` / `balance` / `cashflow` / `info` / `all`（默认 `all`） |
| `-n, --count` | 获取最近几期，默认 `3` |
| `--raw` | 只打印原始 DataFrame，不做结构化解析 |
| `-v, --verbose` | 打印 DEBUG 级别日志（接口选择、成功/失败、异常信息） |

## 项目结构

```
financial-report-agent/
├── main.py                          # 入口文件，交互式 CLI
├── config.py                        # 配置管理
├── agent/
│   ├── orchestrator.py              # Agent 编排器 (Claude Tool-Use 循环)
│   ├── skills/
│   │   ├── base.py                  # Skill 基类 + SkillRegistry
│   │   ├── fetch_data.py            # 数据获取技能
│   │   ├── income_analysis.py       # 利润表分析技能
│   │   ├── balance_analysis.py      # 资产负债表分析技能
│   │   ├── cashflow_analysis.py     # 现金流量表分析技能
│   │   ├── ratio_analysis.py        # 财务比率分析技能（含杜邦）
│   │   └── comprehensive_analysis.py# 综合分析技能
│   └── tools/
│       └── data_provider.py         # 数据获取层 (AKShare，含 CLI 调试入口)
├── models/
│   └── financial_data.py            # Pydantic 数据模型
├── data/sample/                     # 样本数据
├── output/                          # 报告输出目录
├── requirements.txt
└── .env.example
```
