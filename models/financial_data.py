"""A股上市公司财务数据模型"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CompanyInfo(BaseModel):
    stock_code: str = Field(description="股票代码，如 600519")
    stock_name: str = Field(default="", description="股票名称，如 贵州茅台")
    industry: str = Field(default="", description="所属行业")
    market: str = Field(default="", description="上市板块: 主板/创业板/科创板")


class IncomeStatement(BaseModel):
    """利润表"""

    report_date: str = Field(description="报告期，如 2024-12-31")
    total_revenue: float = Field(default=0, description="营业总收入（元）")
    operating_revenue: float = Field(default=0, description="营业收入（元）")
    operating_cost: float = Field(default=0, description="营业成本（元）")
    gross_profit: float = Field(default=0, description="毛利润（元）")
    selling_expense: float = Field(default=0, description="销售费用（元）")
    admin_expense: float = Field(default=0, description="管理费用（元）")
    rd_expense: float = Field(default=0, description="研发费用（元）")
    finance_expense: float = Field(default=0, description="财务费用（元）")
    operating_profit: float = Field(default=0, description="营业利润（元）")
    total_profit: float = Field(default=0, description="利润总额（元）")
    net_profit: float = Field(default=0, description="净利润（元）")
    net_profit_atop: float = Field(
        default=0, description="归属于母公司所有者的净利润（元）"
    )
    eps: float = Field(default=0, description="基本每股收益（元）")


class BalanceSheet(BaseModel):
    """资产负债表"""

    report_date: str = Field(description="报告期")
    total_assets: float = Field(default=0, description="资产总计（元）")
    total_liabilities: float = Field(default=0, description="负债合计（元）")
    total_equity: float = Field(default=0, description="所有者权益合计（元）")
    equity_atop: float = Field(
        default=0, description="归属于母公司所有者权益合计（元）"
    )

    # 流动资产
    cash_and_equivalents: float = Field(
        default=0, description="货币资金（元）"
    )
    accounts_receivable: float = Field(default=0, description="应收账款（元）")
    inventory: float = Field(default=0, description="存货（元）")
    total_current_assets: float = Field(default=0, description="流动资产合计（元）")

    # 非流动资产
    fixed_assets: float = Field(default=0, description="固定资产（元）")
    intangible_assets: float = Field(default=0, description="无形资产（元）")
    goodwill: float = Field(default=0, description="商誉（元）")
    total_non_current_assets: float = Field(
        default=0, description="非流动资产合计（元）"
    )

    # 流动负债
    short_term_borrowing: float = Field(default=0, description="短期借款（元）")
    accounts_payable: float = Field(default=0, description="应付账款（元）")
    total_current_liabilities: float = Field(
        default=0, description="流动负债合计（元）"
    )

    # 非流动负债
    long_term_borrowing: float = Field(default=0, description="长期借款（元）")
    total_non_current_liabilities: float = Field(
        default=0, description="非流动负债合计（元）"
    )


class CashFlowStatement(BaseModel):
    """现金流量表"""

    report_date: str = Field(description="报告期")

    # 经营活动
    cash_from_operating: float = Field(
        default=0, description="经营活动现金流入小计（元）"
    )
    cash_to_operating: float = Field(
        default=0, description="经营活动现金流出小计（元）"
    )
    net_cash_from_operating: float = Field(
        default=0, description="经营活动产生的现金流量净额（元）"
    )

    # 投资活动
    cash_from_investing: float = Field(
        default=0, description="投资活动现金流入小计（元）"
    )
    cash_to_investing: float = Field(
        default=0, description="投资活动现金流出小计（元）"
    )
    net_cash_from_investing: float = Field(
        default=0, description="投资活动产生的现金流量净额（元）"
    )

    # 筹资活动
    cash_from_financing: float = Field(
        default=0, description="筹资活动现金流入小计（元）"
    )
    cash_to_financing: float = Field(
        default=0, description="筹资活动现金流出小计（元）"
    )
    net_cash_from_financing: float = Field(
        default=0, description="筹资活动产生的现金流量净额（元）"
    )

    net_increase_in_cash: float = Field(
        default=0, description="现金及现金等价物净增加额（元）"
    )
    free_cash_flow: float = Field(default=0, description="自由现金流（元）")


class FinancialRatios(BaseModel):
    """财务比率指标"""

    report_date: str = Field(description="报告期")

    # 盈利能力
    gross_margin: float = Field(default=0, description="毛利率 (%)")
    net_margin: float = Field(default=0, description="净利率 (%)")
    roe: float = Field(default=0, description="净资产收益率 ROE (%)")
    roa: float = Field(default=0, description="总资产收益率 ROA (%)")

    # 偿债能力
    current_ratio: float = Field(default=0, description="流动比率")
    quick_ratio: float = Field(default=0, description="速动比率")
    debt_to_asset_ratio: float = Field(default=0, description="资产负债率 (%)")

    # 运营能力
    inventory_turnover: float = Field(default=0, description="存货周转率（次）")
    receivable_turnover: float = Field(
        default=0, description="应收账款周转率（次）"
    )
    total_asset_turnover: float = Field(
        default=0, description="总资产周转率（次）"
    )

    # 成长能力
    revenue_growth: float = Field(default=0, description="营收同比增长率 (%)")
    net_profit_growth: float = Field(
        default=0, description="净利润同比增长率 (%)"
    )

    # 杜邦分析
    equity_multiplier: float = Field(default=0, description="权益乘数")


class AnalysisResult(BaseModel):
    """分析结果"""

    skill_name: str = Field(description="技能名称")
    summary: str = Field(default="", description="分析摘要")
    details: dict = Field(default_factory=dict, description="详细数据")
    suggestions: list[str] = Field(
        default_factory=list, description="投资建议/风险提示"
    )
