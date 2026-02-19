"""技能：财务比率综合分析（含杜邦分析）"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import (
    fetch_balance_sheets,
    fetch_cashflow_statements,
    fetch_income_statements,
)


def _pct(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b * 100, 2)


def _ratio(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b, 4)


class RatioAnalysisSkill(Skill):
    @property
    def name(self) -> str:
        return "analyze_financial_ratios"

    @property
    def description(self) -> str:
        return (
            "综合计算并分析A股上市公司关键财务比率，涵盖盈利能力、偿债能力、"
            "运营效率、成长能力四大维度，以及杜邦分析分解 ROE。"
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

        incomes = fetch_income_statements(code, count)
        balances = fetch_balance_sheets(code, count)
        cashflows = fetch_cashflow_statements(code, count)

        if not incomes or not balances:
            return self._err(f"无法获取 {code} 的财务数据")

        bal_map = {b.report_date: b for b in balances}
        cf_map = {c.report_date: c for c in cashflows}

        periods = []
        for i, inc in enumerate(incomes):
            bal = bal_map.get(inc.report_date)
            cf = cf_map.get(inc.report_date)
            if not bal:
                continue

            rev = inc.operating_revenue or inc.total_revenue

            # 盈利能力
            gross_margin = _pct(inc.gross_profit, rev)
            net_margin = _pct(inc.net_profit, rev)
            roe = _pct(inc.net_profit_atop, bal.equity_atop)
            roa = _pct(inc.net_profit, bal.total_assets)

            # 偿债能力
            current_ratio = _ratio(bal.total_current_assets, bal.total_current_liabilities)
            quick_ratio = _ratio(
                bal.total_current_assets - bal.inventory,
                bal.total_current_liabilities,
            )
            debt_ratio = _pct(bal.total_liabilities, bal.total_assets)

            # 运营效率
            inv_turnover = _ratio(inc.operating_cost, bal.inventory)
            recv_turnover = _ratio(rev, bal.accounts_receivable)
            asset_turnover = _ratio(rev, bal.total_assets)

            # 杜邦分析: ROE = 净利率 × 总资产周转率 × 权益乘数
            equity_multiplier = _ratio(bal.total_assets, bal.total_equity)
            dupont_roe = round(
                (net_margin / 100) * asset_turnover * equity_multiplier * 100, 2
            )

            # 成长性（与上一期对比）
            rev_growth = 0.0
            profit_growth = 0.0
            if i + 1 < len(incomes):
                prev = incomes[i + 1]
                prev_rev = prev.operating_revenue or prev.total_revenue
                rev_growth = _pct(rev - prev_rev, abs(prev_rev)) if prev_rev else 0
                profit_growth = (
                    _pct(inc.net_profit - prev.net_profit, abs(prev.net_profit))
                    if prev.net_profit
                    else 0
                )

            period_data = {
                "报告期": inc.report_date,
                "盈利能力": {
                    "毛利率%": gross_margin,
                    "净利率%": net_margin,
                    "ROE%": roe,
                    "ROA%": roa,
                },
                "偿债能力": {
                    "流动比率": current_ratio,
                    "速动比率": quick_ratio,
                    "资产负债率%": debt_ratio,
                },
                "运营效率": {
                    "存货周转率": inv_turnover,
                    "应收账款周转率": recv_turnover,
                    "总资产周转率": asset_turnover,
                },
                "成长能力": {
                    "营收增长率%": rev_growth,
                    "净利润增长率%": profit_growth,
                },
                "杜邦分析": {
                    "净利率%": net_margin,
                    "总资产周转率": asset_turnover,
                    "权益乘数": equity_multiplier,
                    "杜邦ROE%": dupont_roe,
                    "实际ROE%": roe,
                },
            }

            if cf:
                ocf_to_profit = _pct(cf.net_cash_from_operating, inc.net_profit)
                period_data["现金流质量"] = {
                    "经营现金流/净利润%": ocf_to_profit,
                    "自由现金流(亿)": round(cf.free_cash_flow / 1e8, 2),
                }

            periods.append(period_data)

        return self._ok({
            "分析类型": "财务比率综合分析（含杜邦分析）",
            "股票代码": code,
            "期数": len(periods),
            "各期数据": periods,
        })
