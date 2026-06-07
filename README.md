# 📊 股票投资小助手

> 一个本地可运行的 A 股投资辅助工具，自动拉取行情，生成「市场日报 + 热门板块 + 个股观察清单」。
>
> 🎯 **零成本体验**：无需 Tushare Token 也能用内置模拟数据跑通全流程。
> 🤖 **AI 解读**：连接本地 Ollama 模型（如 qwen3:4b），生成专业级市场分析和板块轮动解读。

---

## ✨ 功能

| 功能 | 说明 |
|------|------|
| 📅 **数据获取** | 自动识别交易日，拉取全市场日行情 + 指数行情（Tushare 真实数据 / 模拟数据自动切换） |
| 📈 **市场情绪** | 涨跌分布、情绪评分（0-100）、大盘风格判断 |
| 🤖 **AI 市场解读** | 连接本地 Ollama 模型，生成通俗易懂的市场日报 |
| 🔥 **板块热力** | 行业聚合 + 热度排序，找出当日资金聚焦方向 |
| ⭐ **个股评分** | 多因子规则评分（涨跌幅/成交量/量价配合），筛选值得关注的个股清单 |
| 📝 **完整日报** | 一键输出含市场/板块/个股/AI解读 四合一 Markdown 报告 |

---

## 🔧 环境要求

- **Python**: 3.10+
- **Ollama**（可选）: 用于 AI 解读，建议模型 `qwen3:4b`
- **Tushare Token**（可选）: 获取真实 A 股行情数据（[免费注册](https://tushare.pro)）

> 💡 不配置 Tushare Token 也完全可用 — 项目会自动使用**模拟数据**跑通全流程。  
> 💡 已配置 Token 但积分不足时，也会自动降级到模拟数据并给出提示。

---

## 📦 安装

### 1. 安装依赖

```bash
cd stock-assistant
pip install -r requirements.txt
```

### 2. 配置环境变量（可选）

```bash
# 复制环境变量模板
cp .env.example .env
```

编辑 `.env` 文件：

```ini
# Tushare Token（留空则自动使用模拟数据）
TUSHARE_TOKEN=

# Ollama 配置（留空则跳过 AI 解读）
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b
```

---

## 🚀 快速上手

### 方式一：一键运行（推荐）

```bash
python run.py
```

或直接在文件管理器中**双击 `run.bat`**（Windows）。

### 方式二：模块运行

```bash
python -m stock_assistant
```

### 方式三：分步执行

```bash
python run.py --steps 01            # 仅获取数据
python run.py --steps 02            # 市场分析 + AI 解读
python run.py --steps 03            # 板块与个股分析 + 生成日报
python run.py --steps 01,02,03      # 全流程（等价于不加 --steps）
```

### 常用选项

```bash
python run.py --date 20260605       # 指定日期
python run.py --no-llm              # 不使用 LLM（纯规则版，速度更快）
python run.py --help                # 查看所有参数
```

---

## 📄 输出示例

运行后生成 `data/reports/daily_report_YYYYMMDD.md`，包含 5 个章节：

```
📊 股票投资小助手 — 市场日报

一、市场概览（涨跌家数 / 成交额 / 情绪评分 / 指数表现）
二、AI 市场解读（Ollama 模型生成的市场分析）
三、热门板块 TOP 5（热度排行 / 领涨个股 / 板块指标）
四、个股观察清单（多因子评分排序 / 风险标签）
五、AI 板块轮动分析（Ollama 模型生成的板块解读与次日关注）
⚠️ 免责声明
```

### AI 解读节选（qwen3:4b 真实输出）

> **市场综述**：今日A股市场整体情绪偏强，42只股票中27只上涨（占比64.3%），平均涨幅0.32%，显示投资者信心较为积极……
>
> **板块轮动**：今日板块轮动呈现"电信领涨、航空联动、全板块普涨"特征。电信运营板块热度最高（87.0），平均涨幅达+5.87%……
>
> **次日关注**：次日重点关注电信运营板块，中国电信放量大涨（+7.14%）已验证资金强势，存在次日延续性空间……

---

## 📁 项目结构

```
stock-assistant/
├── run.bat                        # Windows 一键运行（双击即可）
├── run.py                         # 一键运行脚本
├── README.md                      # 项目说明
├── requirements.txt               # Python 依赖
├── .env.example                   # 环境变量模板
├── .gitignore
├── data/
│   ├── a_share_out/               # 日行情数据缓存（CSV）
│   ├── mock/                      # 模拟数据
│   └── reports/                   # 生成的日报 Markdown
├── src/
│   └── stock_assistant/
│       ├── __main__.py            # python -m 入口
│       ├── cli.py                 # 命令行参数与步骤编排
│       ├── config.py              # 配置管理（Token / Ollama）
│       ├── data/
│       │   ├── calendar.py        # 交易日工具（回退/解析）
│       │   ├── fetcher.py         # 数据获取器（Tushare + 模拟降级）
│       │   └── mock_data.py       # 模拟数据生成（42只代表性股票）
│       ├── analysis/
│       │   ├── market.py          # 市场情绪分析（情绪评分/涨跌分布）
│       │   ├── sector.py          # 板块热度分析（行业聚合/热力公式）
│       │   └── stock.py           # 个股多因子评分（四因子/风险标签）
│       ├── llm/
│       │   ├── client.py          # Ollama API 封装（超时/重试/降级）
│       │   └── prompts.py         # 提示词模板（市场分析/板块轮动）
│       └── report/
│           └── builder.py         # 日报生成器（Markdown 拼装）
├── scripts/
│   ├── 01_fetch.py                # 数据获取（快捷脚本）
│   ├── 02_analyze.py              # 市场分析（快捷脚本）
│   └── 03_recommend.py            # 板块个股+日报（快捷脚本）
└── tests/
    └── test_calendar.py           # 交易日工具测试
```

---

## 🧪 运行测试

```bash
python tests/test_calendar.py
```

---

## 🤖 Ollama 模型下载（如需 AI 解读）

```bash
# 下载推荐模型
ollama pull qwen3:4b

# 确认运行中
ollama list
curl http://localhost:11434/api/tags
```

> ⚠️ 首次调用时模型加载较慢（约 30-60 秒），后续调用速度会明显提升。

---

## 📡 Tushare Token 说明

| 情况 | 行为 |
|------|------|
| `.env` 中未填写 Token | 自动使用**模拟数据**，直接运行 |
| 已填写 Token，积分足够 | 自动使用 **Tushare 真实数据** |
| 已填写 Token，积分不足 | 自动降级到**模拟数据**，并给出提示 |

> 📌 新注册 Tushare 账号需在 [tushare.pro](https://tushare.pro) 完善个人资料获得基础积分后，  
> 才能调用 `daily` / `index_daily` 等行情接口。积分完全免费。

---

## ⚠️ 免责声明

**本工具仅供学习与研究，不构成任何投资建议。**

- 所有分析基于公开市场数据（或模拟数据），仅供参考
- 不提供实盘下单、券商对接功能
- 不承诺收益率，历史表现不代表未来收益
- **股市有风险，投资需谨慎**

---

## 📌 后续扩展

- [ ] 注入股票术语库（`docs/glossary.md`）
- [ ] 注入投资逻辑（`docs/investment_rules.md`）
- [ ] 个股六维深度分析（技术面 + 基本面）
- [ ] Streamlit 可视化面板
- [ ] LSTM 趋势预测
- [ ] 自选股问答

---

*由 VibeCoding 实战课程生成 · Class19*
