"""技能：利润表深度分析"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import fetch_income_statements


def _yi(val: float) -> str:
    """将元转换为亿元显示"""
    return f"{val / 1e8:.2f}亿"


def _pct(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b * 100, 2)


class IncomeAnalysisSkill(Skill):
    @property
    def name(self) -> str:
        return "analyze_income_statement"

    @property
    def description(self) -> str:
        return (
            "深度分析A股上市公司利润表，包括：营收趋势、毛利率/净利率变化、"
            "费用结构（三费占比）、盈利质量等。需先获取数据再调用此工具。"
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
                        "description": "分析最近多少期年报，默认 5",
                        "default": 5,
                    },
                },
                "required": ["stock_code"],
            },
        }

    def execute(self, **kwargs: Any) -> str:
        code = kwargs["stock_code"]
        count = kwargs.get("count", 5)
        stmts = fetch_income_statements(code, count)

        if not stmts:
            return self._err(f"无法获取 {code} 的利润表数据")

        periods = []
        for s in stmts:
            rev = s.operating_revenue or s.total_revenue
            gross_margin = _pct(s.gross_profit, rev)
            net_margin = _pct(s.net_profit, rev)
            three_fee = s.selling_expense + s.admin_expense + s.finance_expense
            three_fee_ratio = _pct(three_fee, rev)
            rd_ratio = _pct(s.rd_expense, rev)

            periods.append({
                "报告期": s.report_date,
                "营业收入": _yi(rev),
                "营业收入_原值": rev,
                "毛利润": _yi(s.gross_profit),
                "净利润": _yi(s.net_profit),
                "归母净利润": _yi(s.net_profit_atop),
                "毛利率%": gross_margin,
                "净利率%": net_margin,
                "销售费用率%": _pct(s.selling_expense, rev),
                "管理费用率%": _pct(s.admin_expense, rev),
                "财务费用率%": _pct(s.finance_expense, rev),
                "三费合计占比%": three_fee_ratio,
                "研发费用率%": rd_ratio,
                "基本每股收益": s.eps,
            })

        growth_data = []
        for i in range(len(periods) - 1):
            curr = periods[i]["营业收入_原值"]
            prev = periods[i + 1]["营业收入_原值"]
            rev_growth = _pct(curr - prev, abs(prev)) if prev else 0
            growth_data.append({
                "期间": f"{periods[i + 1]['报告期']} → {periods[i]['报告期']}",
                "营收增长率%": rev_growth,
            })

        return self._ok({
            "分析类型": "利润表分析",
            "股票代码": code,
            "期数": len(periods),
            "各期数据": periods,
            "增长趋势": growth_data,
        })
