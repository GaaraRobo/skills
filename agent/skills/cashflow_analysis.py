"""技能：现金流量表深度分析"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import fetch_cashflow_statements, fetch_income_statements


def _yi(val: float) -> str:
    return f"{val / 1e8:.2f}亿"


def _pct(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b * 100, 2)


class CashFlowAnalysisSkill(Skill):
    @property
    def name(self) -> str:
        return "analyze_cash_flow"

    @property
    def description(self) -> str:
        return (
            "深度分析A股上市公司现金流量表，包括：经营/投资/筹资现金流结构、"
            "自由现金流、现金流与利润匹配度（收现比、净现比）等。"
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
        cfs = fetch_cashflow_statements(code, count)
        incomes = fetch_income_statements(code, count)

        if not cfs:
            return self._err(f"无法获取 {code} 的现金流量表数据")

        income_map = {s.report_date: s for s in incomes}

        periods = []
        for cf in cfs:
            inc = income_map.get(cf.report_date)
            rev = inc.operating_revenue if inc else 0
            net_profit = inc.net_profit if inc else 0

            cash_to_revenue = _pct(cf.cash_from_operating, rev) if rev else 0
            net_cash_to_profit = (
                _pct(cf.net_cash_from_operating, net_profit) if net_profit else 0
            )

            cf_type = _classify_cashflow(
                cf.net_cash_from_operating,
                cf.net_cash_from_investing,
                cf.net_cash_from_financing,
            )

            periods.append({
                "报告期": cf.report_date,
                "经营活动净现金流": _yi(cf.net_cash_from_operating),
                "投资活动净现金流": _yi(cf.net_cash_from_investing),
                "筹资活动净现金流": _yi(cf.net_cash_from_financing),
                "自由现金流": _yi(cf.free_cash_flow),
                "现金净增加额": _yi(cf.net_increase_in_cash),
                "收现比%": cash_to_revenue,
                "净现比%": net_cash_to_profit,
                "现金流类型": cf_type,
            })

        return self._ok({
            "分析类型": "现金流量表分析",
            "股票代码": code,
            "期数": len(periods),
            "各期数据": periods,
        })


def _classify_cashflow(op: float, inv: float, fin: float) -> str:
    """根据三类现金流正负号判断企业经营阶段"""
    signs = (op >= 0, inv >= 0, fin >= 0)
    mapping = {
        (True, False, True): "初创成长型（+−+）：经营赚钱+融资+投资扩张",
        (True, False, False): "成熟稳健型（+−−）：经营赚钱+投资扩张+偿债/分红",
        (True, True, False): "收缩转型型（++−）：经营赚钱+回收投资+偿债",
        (True, True, True): "资金充裕型（+++）：各渠道净流入",
        (False, True, True): "经营困难型（−++）：主业亏损靠变卖资产和融资维持",
        (False, False, True): "扩张激进型（−−+）：大量投资+融资补血",
        (False, True, False): "衰退型（−+−）：经营亏损+变卖资产偿债",
        (False, False, False): "危机型（−−−）：全面现金流出",
    }
    return mapping.get(signs, "未知类型")
