"""技能：综合财报分析 —— 一键生成完整分析报告"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import (
    fetch_balance_sheets,
    fetch_cashflow_statements,
    fetch_company_info,
    fetch_income_statements,
)


def _yi(val: float) -> str:
    return f"{val / 1e8:.2f}亿"


def _pct(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b * 100, 2)


def _ratio(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return round(a / b, 4)


class ComprehensiveAnalysisSkill(Skill):
    @property
    def name(self) -> str:
        return "comprehensive_analysis"

    @property
    def description(self) -> str:
        return (
            "对A股上市公司进行全面财报分析，一次性获取三大报表并计算所有关键指标，"
            "包括盈利能力、偿债能力、运营效率、成长性、现金流质量和杜邦分析。"
            "适合用户要求全面分析或不指定具体分析维度时使用。"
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
                        "description": "A股股票代码，如 600519、000858",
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

        info = fetch_company_info(code)
        incomes = fetch_income_statements(code, count)
        balances = fetch_balance_sheets(code, count)
        cashflows = fetch_cashflow_statements(code, count)

        if not incomes and not balances:
            return self._err(f"无法获取 {code} 的财务数据，请确认股票代码正确")

        bal_map = {b.report_date: b for b in balances}
        cf_map = {c.report_date: c for c in cashflows}

        periods = []
        for i, inc in enumerate(incomes):
            bal = bal_map.get(inc.report_date)
            cf = cf_map.get(inc.report_date)
            rev = inc.operating_revenue or inc.total_revenue

            period: dict[str, Any] = {"报告期": inc.report_date}

            # ---- 利润表核心 ----
            gross_margin = _pct(inc.gross_profit, rev)
            net_margin = _pct(inc.net_profit, rev)
            three_fee = inc.selling_expense + inc.admin_expense + inc.finance_expense

            period["利润表"] = {
                "营业收入": _yi(rev),
                "毛利润": _yi(inc.gross_profit),
                "净利润": _yi(inc.net_profit),
                "归母净利润": _yi(inc.net_profit_atop),
                "毛利率%": gross_margin,
                "净利率%": net_margin,
                "三费占营收比%": _pct(three_fee, rev),
                "研发费用率%": _pct(inc.rd_expense, rev),
                "EPS": inc.eps,
            }

            # ---- 成长性 ----
            if i + 1 < len(incomes):
                prev = incomes[i + 1]
                prev_rev = prev.operating_revenue or prev.total_revenue
                period["成长性"] = {
                    "营收增长率%": _pct(rev - prev_rev, abs(prev_rev)) if prev_rev else 0,
                    "净利润增长率%": (
                        _pct(inc.net_profit - prev.net_profit, abs(prev.net_profit))
                        if prev.net_profit
                        else 0
                    ),
                }

            # ---- 资产负债表 ----
            if bal:
                debt_ratio = _pct(bal.total_liabilities, bal.total_assets)
                current_ratio = _ratio(bal.total_current_assets, bal.total_current_liabilities)
                quick_ratio = _ratio(
                    bal.total_current_assets - bal.inventory,
                    bal.total_current_liabilities,
                )
                equity_multiplier = _ratio(bal.total_assets, bal.total_equity)
                asset_turnover = _ratio(rev, bal.total_assets)
                roe = _pct(inc.net_profit_atop, bal.equity_atop)
                roa = _pct(inc.net_profit, bal.total_assets)

                period["资产负债表"] = {
                    "总资产": _yi(bal.total_assets),
                    "净资产": _yi(bal.total_equity),
                    "货币资金": _yi(bal.cash_and_equivalents),
                    "商誉": _yi(bal.goodwill),
                    "资产负债率%": debt_ratio,
                    "流动比率": current_ratio,
                    "速动比率": quick_ratio,
                }

                period["核心比率"] = {
                    "ROE%": roe,
                    "ROA%": roa,
                    "总资产周转率": asset_turnover,
                    "权益乘数": equity_multiplier,
                }

                # 杜邦分析
                dupont_roe = round(
                    (net_margin / 100) * asset_turnover * equity_multiplier * 100, 2
                )
                period["杜邦分析"] = {
                    "净利率%": net_margin,
                    "总资产周转率": asset_turnover,
                    "权益乘数": equity_multiplier,
                    "杜邦ROE%": dupont_roe,
                }

            # ---- 现金流 ----
            if cf:
                ocf_to_profit = _pct(cf.net_cash_from_operating, inc.net_profit)
                cash_to_revenue = _pct(cf.cash_from_operating, rev)
                period["现金流"] = {
                    "经营净现金流": _yi(cf.net_cash_from_operating),
                    "投资净现金流": _yi(cf.net_cash_from_investing),
                    "筹资净现金流": _yi(cf.net_cash_from_financing),
                    "自由现金流": _yi(cf.free_cash_flow),
                    "收现比%": cash_to_revenue,
                    "净现比%": ocf_to_profit,
                }

            periods.append(period)

        return self._ok({
            "分析类型": "综合财报分析",
            "公司信息": info.model_dump(),
            "期数": len(periods),
            "各期数据": periods,
        })
