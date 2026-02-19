"""技能：获取A股上市公司财务数据"""

from __future__ import annotations

from typing import Any

from agent.skills.base import Skill
from agent.tools.data_provider import fetch_all_statements, fetch_company_info


class FetchFinancialDataSkill(Skill):
    @property
    def name(self) -> str:
        return "fetch_financial_data"

    @property
    def description(self) -> str:
        return (
            "根据A股股票代码获取公司最近若干期的三大财务报表（利润表、资产负债表、现金流量表）原始数据。"
            "当用户要求分析某只股票时，首先调用此工具获取数据。"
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
                        "description": "A股股票代码，如 600519、000001",
                    },
                    "count": {
                        "type": "integer",
                        "description": "获取最近多少期年报数据，默认 5",
                        "default": 5,
                    },
                },
                "required": ["stock_code"],
            },
        }

    def execute(self, **kwargs: Any) -> str:
        stock_code = kwargs["stock_code"]
        count = kwargs.get("count", 5)
        data = fetch_all_statements(stock_code, count)
        return self._ok(data)


class FetchCompanyInfoSkill(Skill):
    @property
    def name(self) -> str:
        return "fetch_company_info"

    @property
    def description(self) -> str:
        return "获取A股上市公司的基本信息，包括名称、行业、上市板块等。"

    def tool_definition(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": {
                    "stock_code": {
                        "type": "string",
                        "description": "A股股票代码，如 600519",
                    },
                },
                "required": ["stock_code"],
            },
        }

    def execute(self, **kwargs: Any) -> str:
        info = fetch_company_info(kwargs["stock_code"])
        return self._ok(info.model_dump())
