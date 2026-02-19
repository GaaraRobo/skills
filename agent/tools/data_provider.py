"""A股财务数据获取层，通过 akshare 在线获取（新浪优先，东方财富回退）"""

from __future__ import annotations

import logging
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)

from models.financial_data import (
    BalanceSheet,
    CashFlowStatement,
    CompanyInfo,
    IncomeStatement,
)

_USE_AKSHARE = True
# try:
import akshare as ak
# except ImportError:
#     _USE_AKSHARE = False


def _safe_float(val) -> float:
    try:
        if pd.isna(val):
            return 0.0
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def _normalize_stock_code(code: str) -> str:
    """去除前缀，保留6位纯数字代码"""
    code = code.strip().upper()
    for prefix in ("SH", "SZ", "BJ", "sh", "sz", "bj"):
        if code.startswith(prefix):
            code = code[len(prefix):]
    code = code.replace(".", "")
    return code.zfill(6)


def _full_code(code: str) -> str:
    """为 akshare 调用拼上交易所前缀"""
    c = _normalize_stock_code(code)
    if c.startswith("6"):
        return f"SH{c}"
    elif c.startswith("0") or c.startswith("3"):
        return f"SZ{c}"
    elif c.startswith("4") or c.startswith("8") or c.startswith("9"):
        return f"BJ{c}"
    return c


# ---------------------------------------------------------------------------
# AKShare 在线数据获取
# ---------------------------------------------------------------------------

def fetch_company_info(stock_code: str) -> CompanyInfo:
    code = _normalize_stock_code(stock_code)
    info = CompanyInfo(stock_code=code)

    if _USE_AKSHARE:
        try:
            df = ak.stock_individual_info_em(symbol=code)
            mapping = dict(zip(df["item"], df["value"]))
            info.stock_name = str(mapping.get("股票简称", ""))
            info.industry = str(mapping.get("行业", ""))
            info.market = str(mapping.get("上市时间", ""))
        except Exception:
            pass

    return info


def fetch_income_statements(
    stock_code: str, count: int = 5
) -> list[IncomeStatement]:
    """获取利润表，最近 count 期年报"""
    code = _normalize_stock_code(stock_code)
    df = _fetch_financial_df("income", code)
    if df is not None:
        return _parse_income_from_df(df, count)
    return []


def fetch_balance_sheets(
    stock_code: str, count: int = 5
) -> list[BalanceSheet]:
    """获取资产负债表，最近 count 期年报"""
    code = _normalize_stock_code(stock_code)
    df = _fetch_financial_df("balance", code)
    if df is not None:
        return _parse_balance_from_df(df, count)
    return []


def fetch_cashflow_statements(
    stock_code: str, count: int = 5
) -> list[CashFlowStatement]:
    """获取现金流量表，最近 count 期年报"""
    code = _normalize_stock_code(stock_code)
    df = _fetch_financial_df("cashflow", code)
    if df is not None:
        return _parse_cashflow_from_df(df, count)
    return []


# ---------------------------------------------------------------------------
# 东方财富 (EM) 接口解析
# ---------------------------------------------------------------------------

def _parse_income_from_df_em(df: pd.DataFrame, count: int) -> list[IncomeStatement]:
    results: list[IncomeStatement] = []
    df = df.head(count)
    col = lambda *names: next((n for n in names if n in df.columns), None)

    for _, row in df.iterrows():
        date_col = col("REPORT_DATE_NAME", "REPORT_DATE", "报告期", "报告日")
        report_date = str(row.get(date_col, "")) if date_col else ""
        results.append(
            IncomeStatement(
                report_date=report_date[:10],
                total_revenue=_safe_float(row.get(col("TOTAL_OPERATE_INCOME", "营业总收入"), 0)),
                operating_revenue=_safe_float(row.get(col("OPERATE_INCOME", "营业收入"), 0)),
                operating_cost=_safe_float(row.get(col("OPERATE_COST", "营业成本"), 0)),
                selling_expense=_safe_float(row.get(col("SALE_EXPENSE", "销售费用"), 0)),
                admin_expense=_safe_float(row.get(col("MANAGE_EXPENSE", "管理费用"), 0)),
                rd_expense=_safe_float(row.get(col("RESEARCH_EXPENSE", "研发费用"), 0)),
                finance_expense=_safe_float(row.get(col("FINANCE_EXPENSE", "财务费用"), 0)),
                operating_profit=_safe_float(row.get(col("OPERATE_PROFIT", "营业利润"), 0)),
                total_profit=_safe_float(row.get(col("TOTAL_PROFIT", "利润总额"), 0)),
                net_profit=_safe_float(row.get(col("NETPROFIT", "净利润"), 0)),
                net_profit_atop=_safe_float(row.get(col("PARENT_NETPROFIT", "归属于母公司所有者的净利润"), 0)),
                eps=_safe_float(row.get(col("BASIC_EPS", "基本每股收益"), 0)),
                gross_profit=_safe_float(row.get(col("OPERATE_INCOME", "营业收入"), 0))
                - _safe_float(row.get(col("OPERATE_COST", "营业成本"), 0)),
            )
        )
    return results


def _parse_balance_from_df_em(df: pd.DataFrame, count: int) -> list[BalanceSheet]:
    results: list[BalanceSheet] = []
    df = df.head(count)
    col = lambda *names: next((n for n in names if n in df.columns), None)

    for _, row in df.iterrows():
        date_col = col("REPORT_DATE_NAME", "REPORT_DATE", "报告期", "报告日")
        report_date = str(row.get(date_col, "")) if date_col else ""
        results.append(
            BalanceSheet(
                report_date=report_date[:10],
                total_assets=_safe_float(row.get(col("TOTAL_ASSETS", "资产总计"), 0)),
                total_liabilities=_safe_float(row.get(col("TOTAL_LIABILITIES", "负债合计"), 0)),
                total_equity=_safe_float(row.get(col("TOTAL_EQUITY", "所有者权益合计", "所有者权益(或股东权益)合计"), 0)),
                equity_atop=_safe_float(row.get(col("TOTAL_PARENT_EQUITY", "归属于母公司所有者权益合计", "归属于母公司股东权益合计"), 0)),
                cash_and_equivalents=_safe_float(row.get(col("MONETARYFUNDS", "货币资金"), 0)),
                accounts_receivable=_safe_float(row.get(col("ACCOUNTS_RECE", "应收账款"), 0)),
                inventory=_safe_float(row.get(col("INVENTORY", "存货"), 0)),
                total_current_assets=_safe_float(row.get(col("TOTAL_CURRENT_ASSETS", "流动资产合计"), 0)),
                fixed_assets=_safe_float(row.get(col("FIXED_ASSET", "固定资产", "固定资产净额"), 0)),
                intangible_assets=_safe_float(row.get(col("INTANGIBLE_ASSET", "无形资产"), 0)),
                goodwill=_safe_float(row.get(col("GOODWILL", "商誉"), 0)),
                total_non_current_assets=_safe_float(row.get(col("TOTAL_NONCURRENT_ASSETS", "非流动资产合计"), 0)),
                short_term_borrowing=_safe_float(row.get(col("SHORT_LOAN", "短期借款"), 0)),
                accounts_payable=_safe_float(row.get(col("ACCOUNTS_PAYABLE", "应付账款"), 0)),
                total_current_liabilities=_safe_float(row.get(col("TOTAL_CURRENT_LIAB", "流动负债合计"), 0)),
                long_term_borrowing=_safe_float(row.get(col("LONG_LOAN", "长期借款"), 0)),
                total_non_current_liabilities=_safe_float(row.get(col("TOTAL_NONCURRENT_LIAB", "非流动负债合计"), 0)),
            )
        )
    return results


def _parse_cashflow_from_df_em(df: pd.DataFrame, count: int) -> list[CashFlowStatement]:
    results: list[CashFlowStatement] = []
    df = df.head(count)
    col = lambda *names: next((n for n in names if n in df.columns), None)

    for _, row in df.iterrows():
        date_col = col("REPORT_DATE_NAME", "REPORT_DATE", "报告期", "报告日")
        report_date = str(row.get(date_col, "")) if date_col else ""
        net_op = _safe_float(row.get(col("NETCASH_OPERATE", "经营活动产生的现金流量净额"), 0))
        net_inv = _safe_float(row.get(col("NETCASH_INVEST", "投资活动产生的现金流量净额"), 0))
        net_fin = _safe_float(row.get(col("NETCASH_FINANCE", "筹资活动产生的现金流量净额"), 0))
        results.append(
            CashFlowStatement(
                report_date=report_date[:10],
                cash_from_operating=_safe_float(row.get(col("TOTAL_OPERATE_INFLOW", "经营活动现金流入小计"), 0)),
                cash_to_operating=_safe_float(row.get(col("TOTAL_OPERATE_OUTFLOW", "经营活动现金流出小计"), 0)),
                net_cash_from_operating=net_op,
                cash_from_investing=_safe_float(row.get(col("TOTAL_INVEST_INFLOW", "投资活动现金流入小计"), 0)),
                cash_to_investing=_safe_float(row.get(col("TOTAL_INVEST_OUTFLOW", "投资活动现金流出小计"), 0)),
                net_cash_from_investing=net_inv,
                cash_from_financing=_safe_float(row.get(col("TOTAL_FINANCE_INFLOW", "筹资活动现金流入小计"), 0)),
                cash_to_financing=_safe_float(row.get(col("TOTAL_FINANCE_OUTFLOW", "筹资活动现金流出小计"), 0)),
                net_cash_from_financing=net_fin,
                net_increase_in_cash=_safe_float(row.get(col("CCE_ADD", "现金及现金等价物净增加额"), 0)),
                free_cash_flow=net_op + net_inv,
            )
        )
    return results


# ---------------------------------------------------------------------------
# 新浪接口解析（转置格式，列名为报告期）
# ---------------------------------------------------------------------------

def _is_row_per_period(df: pd.DataFrame) -> bool:
    """判断 DataFrame 是否为「每行一个报告期」格式（EM 接口或新浪新版接口均属此类）"""
    markers = {
        "REPORT_DATE", "REPORT_DATE_NAME", "报表日期", "报告期", "报告日",
        "TOTAL_OPERATE_INCOME", "OPERATE_INCOME", "NETPROFIT",
        "TOTAL_ASSETS", "NETCASH_OPERATE",
        "营业总收入", "营业收入", "资产总计", "经营活动产生的现金流量净额",
    }
    return bool(markers & set(df.columns))


def _parse_income_from_df(df: pd.DataFrame, count: int) -> list[IncomeStatement]:
    results: list[IncomeStatement] = []
    if df.empty:
        return results

    if _is_row_per_period(df):
        return _parse_income_from_df_em(df, count)

    date_cols = [c for c in df.columns if c not in ("报表日期", "报告日")]
    for col_name in date_cols[:count]:
        def v(key: str) -> float:
            try:
                return _safe_float(df.loc[df.iloc[:, 0] == key, col_name].values[0])
            except (IndexError, KeyError):
                return 0.0

        rev = v("营业收入") or v("一、营业总收入")
        cost = v("营业成本") or v("减:营业成本")
        results.append(
            IncomeStatement(
                report_date=str(col_name)[:10],
                total_revenue=v("一、营业总收入") or rev,
                operating_revenue=rev,
                operating_cost=cost,
                gross_profit=rev - cost,
                selling_expense=v("销售费用") or v("减:销售费用"),
                admin_expense=v("管理费用") or v("减:管理费用"),
                rd_expense=v("研发费用"),
                finance_expense=v("财务费用") or v("减:财务费用"),
                operating_profit=v("三、营业利润"),
                total_profit=v("四、利润总额"),
                net_profit=v("五、净利润"),
                net_profit_atop=v("归属于母公司所有者的净利润"),
                eps=v("基本每股收益"),
            )
        )
    return results


def _parse_balance_from_df(df: pd.DataFrame, count: int) -> list[BalanceSheet]:
    results: list[BalanceSheet] = []
    if df.empty:
        return results

    if _is_row_per_period(df):
        return _parse_balance_from_df_em(df, count)

    date_cols = [c for c in df.columns if c not in ("报表日期", "报告日")]
    for col_name in date_cols[:count]:
        def v(key: str) -> float:
            try:
                return _safe_float(df.loc[df.iloc[:, 0] == key, col_name].values[0])
            except (IndexError, KeyError):
                return 0.0

        results.append(
            BalanceSheet(
                report_date=str(col_name)[:10],
                total_assets=v("资产总计"),
                total_liabilities=v("负债合计"),
                total_equity=v("所有者权益(或股东权益)合计") or v("所有者权益合计"),
                equity_atop=v("归属于母公司股东权益合计") or v("归属于母公司所有者权益合计"),
                cash_and_equivalents=v("货币资金"),
                accounts_receivable=v("应收账款"),
                inventory=v("存货"),
                total_current_assets=v("流动资产合计"),
                fixed_assets=v("固定资产"),
                intangible_assets=v("无形资产"),
                goodwill=v("商誉"),
                total_non_current_assets=v("非流动资产合计"),
                short_term_borrowing=v("短期借款"),
                accounts_payable=v("应付账款"),
                total_current_liabilities=v("流动负债合计"),
                long_term_borrowing=v("长期借款"),
                total_non_current_liabilities=v("非流动负债合计"),
            )
        )
    return results


def _parse_cashflow_from_df(df: pd.DataFrame, count: int) -> list[CashFlowStatement]:
    results: list[CashFlowStatement] = []
    if df.empty:
        return results

    if _is_row_per_period(df):
        return _parse_cashflow_from_df_em(df, count)

    date_cols = [c for c in df.columns if c not in ("报表日期", "报告日")]
    for col_name in date_cols[:count]:
        def v(key: str) -> float:
            try:
                return _safe_float(df.loc[df.iloc[:, 0] == key, col_name].values[0])
            except (IndexError, KeyError):
                return 0.0

        net_op = v("经营活动产生的现金流量净额")
        net_inv = v("投资活动产生的现金流量净额")
        net_fin = v("筹资活动产生的现金流量净额")
        results.append(
            CashFlowStatement(
                report_date=str(col_name)[:10],
                cash_from_operating=v("经营活动现金流入小计"),
                cash_to_operating=v("经营活动现金流出小计"),
                net_cash_from_operating=net_op,
                cash_from_investing=v("投资活动现金流入小计"),
                cash_to_investing=v("投资活动现金流出小计"),
                net_cash_from_investing=net_inv,
                cash_from_financing=v("筹资活动现金流入小计"),
                cash_to_financing=v("筹资活动现金流出小计"),
                net_cash_from_financing=net_fin,
                net_increase_in_cash=v("现金及现金等价物净增加额"),
                free_cash_flow=net_op + net_inv,
            )
        )
    return results


# ---------------------------------------------------------------------------
# AKShare 统一获取 DataFrame
# ---------------------------------------------------------------------------

_SHEET_TYPE_MAP: dict[str, tuple[str, str]] = {
    "income": ("利润表", "stock_profit_sheet_by_report_em"),
    "balance": ("资产负债表", "stock_balance_sheet_by_report_em"),
    "cashflow": ("现金流量表", "stock_cash_flow_sheet_by_report_em"),
}


def _fetch_financial_df(sheet_type: str, code: str) -> Optional[pd.DataFrame]:
    """通过 akshare 接口获取财务报表 DataFrame，优先新浪接口，回退东方财富接口"""
    if not _USE_AKSHARE:
        logger.debug("akshare 不可用，跳过在线获取")
        return None
    sina_symbol, em_func_name = _SHEET_TYPE_MAP[sheet_type]
    full = _full_code(code)
    try:
        logger.debug("尝试新浪接口: stock=%s, symbol=%s", full, sina_symbol)
        df = ak.stock_financial_report_sina(stock=full, symbol=sina_symbol)
        logger.debug("新浪接口成功, shape=%s, columns=%s", df.shape, list(df.columns[:8]))
        return df
    except Exception as e:
        logger.debug("新浪接口失败: %s", e)
        try:
            logger.debug("回退东方财富接口: %s(symbol=%s)", em_func_name, code)
            df = getattr(ak, em_func_name)(symbol=code)
            logger.debug("东方财富接口成功, shape=%s, columns=%s", df.shape, list(df.columns[:8]))
            return df
        except Exception as e2:
            logger.warning("所有接口均失败 [%s/%s]: sina=%s, em=%s", sheet_type, code, e, e2)
            return None


# ---------------------------------------------------------------------------
# 汇总接口：一次拿齐三表
# ---------------------------------------------------------------------------

def fetch_all_statements(
    stock_code: str, count: int = 5
) -> dict:
    """返回包含三表数据的字典，值为 Pydantic model 的 list[dict]"""
    info = fetch_company_info(stock_code)
    income = fetch_income_statements(stock_code, count)
    balance = fetch_balance_sheets(stock_code, count)
    cashflow = fetch_cashflow_statements(stock_code, count)
    return {
        "company": info.model_dump(),
        "income_statements": [s.model_dump() for s in income],
        "balance_sheets": [s.model_dump() for s in balance],
        "cashflow_statements": [s.model_dump() for s in cashflow],
    }


# ---------------------------------------------------------------------------
# 调试入口
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(description="调试 data_provider：获取并展示财务数据")
    parser.add_argument("stock", nargs="?", default="600519", help="股票代码，默认 600519（贵州茅台）")
    parser.add_argument("-t", "--type", choices=["income", "balance", "cashflow", "all", "info"], default="all", help="报表类型，默认 all")
    parser.add_argument("-n", "--count", type=int, default=3, help="获取最近几期，默认 3")
    parser.add_argument("--raw", action="store_true", help="只打印原始 DataFrame，不做解析")
    parser.add_argument("-v", "--verbose", action="store_true", help="打印 DEBUG 级别日志")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    code = _normalize_stock_code(args.stock)
    print(f"{'='*60}")
    print(f"  股票代码: {code}  ({_full_code(code)})")
    print(f"  报表类型: {args.type}    期数: {args.count}")
    print(f"{'='*60}\n")

    sheet_types = ["income", "balance", "cashflow"] if args.type == "all" else [args.type]

    if "info" in sheet_types:
        print(">>> 公司信息")
        info = fetch_company_info(code)
        print(json.dumps(info.model_dump(), ensure_ascii=False, indent=2))
        print()
        sys.exit(0)

    for st in sheet_types:
        print(f">>> {st.upper()} {'(原始 DataFrame)' if args.raw else '(解析结果)'}")
        print("-" * 60)

        if args.raw:
            df = _fetch_financial_df(st, code)
            if df is None:
                print("  [获取失败] DataFrame 为 None\n")
                continue
            print(f"  shape: {df.shape}")
            print(f"  columns: {list(df.columns)}\n")
            with pd.option_context("display.max_columns", None, "display.width", 200, "display.max_rows", 20):
                print(df.head(args.count).to_string())
            print()
            continue

        fetch_fn = {
            "income": fetch_income_statements,
            "balance": fetch_balance_sheets,
            "cashflow": fetch_cashflow_statements,
        }[st]

        results = fetch_fn(code, args.count)
        if not results:
            print("  [无数据]\n")
            continue

        print(f"  共 {len(results)} 期\n")
        for item in results:
            print(json.dumps(item.model_dump(), ensure_ascii=False, indent=2))
            print()

    if args.type == "all":
        print(">>> 公司信息")
        info = fetch_company_info(code)
        print(json.dumps(info.model_dump(), ensure_ascii=False, indent=2))
        print()
