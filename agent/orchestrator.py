"""Agent 编排器 —— Claude Skills 架构核心

工作流程：
  1. 用户提问 → 发送给 Claude（附带所有 skill 的 tool 定义）
  2. Claude 决定调用哪些 tool → Orchestrator 执行对应 skill
  3. 将 tool 结果回传 Claude → Claude 生成最终分析报告
  4. 支持多轮 tool 调用（agentic loop）
"""

from __future__ import annotations

import json
from typing import Any, Callable

import anthropic

import config
from agent.skills.balance_analysis import BalanceAnalysisSkill
from agent.skills.base import SkillRegistry
from agent.skills.cashflow_analysis import CashFlowAnalysisSkill
from agent.skills.comprehensive_analysis import ComprehensiveAnalysisSkill
from agent.skills.fetch_data import FetchCompanyInfoSkill, FetchFinancialDataSkill
from agent.skills.income_analysis import IncomeAnalysisSkill
from agent.skills.ratio_analysis import RatioAnalysisSkill

SYSTEM_PROMPT = """你是一位专业的A股上市公司财务分析师。你精通中国会计准则，擅长对上市公司三大报表（利润表、资产负债表、现金流量表）进行深度分析。

你的分析风格：
1. 先获取数据，再进行分析
2. 使用具体数字说话，用"亿元"作单位，百分比保留两位小数
3. 分析维度全面：盈利能力、偿债能力、运营效率、成长性、现金流质量
4. 善用杜邦分析分解ROE驱动因素
5. 注意纵向对比（历年趋势）和横向分析（结构变化）
6. 最后给出客观的综合评价和风险提示

输出格式要求：
- 使用清晰的中文 Markdown 格式
- 重要指标用表格展示
- 关键发现用加粗标注
- 最后以"综合评价"和"风险提示"收尾

注意：你的分析仅供参考，不构成投资建议。"""


def build_registry() -> SkillRegistry:
    registry = SkillRegistry()
    registry.register(FetchFinancialDataSkill())
    registry.register(FetchCompanyInfoSkill())
    registry.register(IncomeAnalysisSkill())
    registry.register(BalanceAnalysisSkill())
    registry.register(CashFlowAnalysisSkill())
    registry.register(RatioAnalysisSkill())
    registry.register(ComprehensiveAnalysisSkill())
    return registry


class Orchestrator:
    def __init__(
        self,
        on_tool_start: Callable[[str, dict], None] | None = None,
        on_tool_end: Callable[[str, str], None] | None = None,
        on_text_chunk: Callable[[str], None] | None = None,
    ) -> None:
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.registry = build_registry()
        self.conversation: list[dict[str, Any]] = []

        self._on_tool_start = on_tool_start or (lambda *_: None)
        self._on_tool_end = on_tool_end or (lambda *_: None)
        self._on_text_chunk = on_text_chunk or (lambda *_: None)

    def chat(self, user_message: str) -> str:
        """处理用户消息，返回最终文本回复（支持多轮 tool 调用）"""
        self.conversation.append({"role": "user", "content": user_message})

        full_text = ""
        while True:
            response = self.client.messages.create(
                model=config.MODEL_NAME,
                max_tokens=config.MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=self.registry.all_tools(),
                messages=self.conversation,
            )

            assistant_content = response.content
            self.conversation.append(
                {"role": "assistant", "content": assistant_content}
            )

            tool_uses = [b for b in assistant_content if b.type == "tool_use"]

            if not tool_uses:
                for block in assistant_content:
                    if hasattr(block, "text"):
                        full_text += block.text
                        self._on_text_chunk(block.text)
                break

            tool_results = []
            for tu in tool_uses:
                self._on_tool_start(tu.name, tu.input)
                result = self.registry.execute(tu.name, **tu.input)
                self._on_tool_end(tu.name, result)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": result,
                    }
                )

            self.conversation.append({"role": "user", "content": tool_results})

        return full_text

    def reset(self) -> None:
        self.conversation.clear()

    def chat_stream(self, user_message: str) -> str:
        """流式处理用户消息，实时输出文本"""
        self.conversation.append({"role": "user", "content": user_message})

        full_text = ""
        while True:
            collected_content: list[Any] = []
            current_text = ""
            tool_inputs: dict[str, dict] = {}
            tool_names: dict[str, str] = {}
            current_tool_id: str | None = None

            with self.client.messages.stream(
                model=config.MODEL_NAME,
                max_tokens=config.MAX_TOKENS,
                system=SYSTEM_PROMPT,
                tools=self.registry.all_tools(),
                messages=self.conversation,
            ) as stream:
                response = stream.get_final_message()

            assistant_content = response.content
            self.conversation.append(
                {"role": "assistant", "content": assistant_content}
            )

            tool_uses = [b for b in assistant_content if b.type == "tool_use"]

            if not tool_uses:
                for block in assistant_content:
                    if hasattr(block, "text"):
                        full_text += block.text
                        self._on_text_chunk(block.text)
                break

            tool_results = []
            for tu in tool_uses:
                self._on_tool_start(tu.name, tu.input)
                result = self.registry.execute(tu.name, **tu.input)
                self._on_tool_end(tu.name, result)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": result,
                    }
                )

            self.conversation.append({"role": "user", "content": tool_results})

        return full_text
