"""技能：资产负债表深度分析"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import fetch_balance_sheets


def _yi(val: float) -> str:
    return f"{val / 1e8:.2f}亿"


def _pct(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b * 100, 2)


class BalanceAnalysisSkill(Skill):
    @property
    def name(self) -> str:
        return "analyze_balance_sheet"

    @property
    def description(self) -> str:
        return (
            "深度分析A股上市公司资产负债表，包括：资产结构、负债结构、"
            "偿债能力（流动/速动比率、资产负债率）、资产质量等。"
        )

    def tool_definition(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": {
                    "stock_code": {
                        "type": "string",
                        "description": "A股股票代码",
                    },
                    "count": {
                        "type": "integer",
                        "description": "分析最近多少期年报，默认 3",
                        "default": 3,
                    },
                },
                "required": ["stock_code"],
            },
        }

    def execute(self, **kwargs: Any) -> str:
        code = kwargs["stock_code"]
        count = kwargs.get("count", 5)
        sheets = fetch_balance_sheets(code, count)

        if not sheets:
            return self._err(f"无法获取 {code} 的资产负债表数据")

        periods = []
        for s in sheets:
            current_ratio = (
                round(s.total_current_assets / s.total_current_liabilities, 2)
                if s.total_current_liabilities
                else 0
            )
            quick_assets = s.total_current_assets - s.inventory
            quick_ratio = (
                round(quick_assets / s.total_current_liabilities, 2)
                if s.total_current_liabilities
                else 0
            )
            debt_ratio = _pct(s.total_liabilities, s.total_assets)
            equity_multiplier = (
                round(s.total_assets / s.total_equity, 2)
                if s.total_equity
                else 0
            )

            periods.append({
                "报告期": s.report_date,
                "资产总计": _yi(s.total_assets),
                "负债合计": _yi(s.total_liabilities),
                "所有者权益": _yi(s.total_equity),
                "归母净资产": _yi(s.equity_atop),
                "货币资金": _yi(s.cash_and_equivalents),
                "应收账款": _yi(s.accounts_receivable),
                "存货": _yi(s.inventory),
                "商誉": _yi(s.goodwill),
                "流动资产占比%": _pct(s.total_current_assets, s.total_assets),
                "流动比率": current_ratio,
                "速动比率": quick_ratio,
                "资产负债率%": debt_ratio,
                "权益乘数": equity_multiplier,
                "有息负债": _yi(s.short_term_borrowing + s.long_term_borrowing),
            })

        return self._ok({
            "分析类型": "资产负债表分析",
            "股票代码": code,
            "期数": len(periods),
            "各期数据": periods,
        })
