#!/usr/bin/env python3
"""A股财报分析 Agent —— 交互式命令行界面"""

from __future__ import annotations

import os
import sys
import json
import datetime

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme

import config
from agent.orchestrator import Orchestrator

custom_theme = Theme({
    "info": "cyan",
    "success": "green",
    "warning": "yellow",
    "error": "red bold",
    "tool": "magenta",
})

console = Console(theme=custom_theme)

TOOL_NAME_MAP = {
    "fetch_financial_data": "获取财务报表数据",
    "fetch_company_info": "获取公司基本信息",
    "analyze_income_statement": "分析利润表",
    "analyze_balance_sheet": "分析资产负债表",
    "analyze_cash_flow": "分析现金流量表",
    "analyze_financial_ratios": "计算财务比率（含杜邦分析）",
    "comprehensive_analysis": "综合财报分析",
}


def on_tool_start(name: str, params: dict) -> None:
    display = TOOL_NAME_MAP.get(name, name)
    code = params.get("stock_code", "")
    console.print(f"  [tool]⚙ 调用技能:[/tool] {display}", end="")
    if code:
        console.print(f"  [dim]({code})[/dim]", end="")
    console.print()


def on_tool_end(name: str, result: str) -> None:
    try:
        data = json.loads(result)
        if "error" in data:
            console.print(f"  [error]✗ 失败: {data['error']}[/error]")
        else:
            console.print(f"  [success]✓ 完成[/success]")
    except json.JSONDecodeError:
        console.print(f"  [success]✓ 完成[/success]")


def on_text_chunk(text: str) -> None:
    pass


def save_report(content: str, stock_code: str = "") -> str | None:
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{stock_code}_{ts}.md" if stock_code else f"report_{ts}.md"
    path = os.path.join(config.OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def print_banner() -> None:
    banner = Text()
    banner.append("━" * 52 + "\n", style="cyan")
    banner.append("  A股财报分析 Agent\n", style="bold cyan")
    banner.append("  基于 Claude Skills 架构\n", style="dim")
    banner.append("━" * 52, style="cyan")
    console.print(Panel(banner, border_style="cyan", expand=False))
    console.print()
    console.print("[dim]可用命令:[/dim]")
    console.print("  [info]分析 + 股票代码[/info]  例: 分析贵州茅台 600519")
    console.print("  [info]/save[/info]           保存上一次分析报告")
    console.print("  [info]/reset[/info]          重置对话上下文")
    console.print("  [info]/skills[/info]         查看可用分析技能")
    console.print("  [info]/quit[/info]           退出")
    console.print()


def print_skills(orchestrator: Orchestrator) -> None:
    console.print("\n[bold]可用分析技能:[/bold]\n")
    for name in orchestrator.registry.list_names():
        skill = orchestrator.registry.get(name)
        if skill:
            display = TOOL_NAME_MAP.get(name, name)
            console.print(f"  [tool]{display}[/tool]")
            console.print(f"    [dim]{skill.description}[/dim]\n")


def main() -> None:
    if not config.ANTHROPIC_API_KEY:
        console.print(
            "[error]错误: 未设置 ANTHROPIC_API_KEY[/error]\n"
            "请复制 .env.example 为 .env 并填入你的 API Key:\n"
            "  cp .env.example .env"
        )
        sys.exit(1)

    orchestrator = Orchestrator(
        on_tool_start=on_tool_start,
        on_tool_end=on_tool_end,
        on_text_chunk=on_text_chunk,
    )

    print_banner()

    last_response = ""

    while True:
        try:
            user_input = console.input("[bold green]> [/bold green]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]再见！[/dim]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("/quit", "/exit", "quit", "exit"):
            console.print("[dim]再见！[/dim]")
            break

        if user_input.lower() == "/reset":
            orchestrator.reset()
            console.print("[info]对话已重置[/info]\n")
            continue

        if user_input.lower() == "/skills":
            print_skills(orchestrator)
            continue

        if user_input.lower() == "/save":
            if not last_response:
                console.print("[warning]暂无可保存的分析报告[/warning]")
                continue
            path = save_report(last_response)
            console.print(f"[success]报告已保存至: {path}[/success]\n")
            continue

        console.print()
        console.print("[dim]正在分析，Claude 思考中...[/dim]\n")

        try:
            response = orchestrator.chat(user_input)
            last_response = response
            console.print()
            console.print(
                Panel(Markdown(response), title="分析报告", border_style="green")
            )
            console.print()
        except Exception as e:
            console.print(f"\n[error]分析出错: {e}[/error]\n")


if __name__ == "__main__":
    main()
