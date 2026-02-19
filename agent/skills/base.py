"""Skill 基类 —— Claude Skills 架构核心

每个 Skill 需要：
  1. 定义 tool_definition() 返回 Claude tool schema
  2. 实现 execute(**kwargs) 执行具体分析逻辑
  3. 注册到 SkillRegistry 供 Orchestrator 使用
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any


class Skill(ABC):
    """所有分析技能的抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """技能名称，与 Claude tool name 对应"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """技能描述，告诉 Claude 何时使用此工具"""
        ...

    @abstractmethod
    def tool_definition(self) -> dict:
        """返回 Claude tool-use 的 JSON Schema 定义"""
        ...

    @abstractmethod
    def execute(self, **kwargs: Any) -> str:
        """执行技能，返回 JSON 格式字符串结果"""
        ...

    def _ok(self, data: Any) -> str:
        return json.dumps(data, ensure_ascii=False, default=str)

    def _err(self, msg: str) -> str:
        return json.dumps({"error": msg}, ensure_ascii=False)


class SkillRegistry:
    """技能注册表，管理所有可用 skill"""

    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        self._skills[skill.name] = skill

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def all_tools(self) -> list[dict]:
        """返回所有 skill 的 Claude tool 定义列表"""
        return [s.tool_definition() for s in self._skills.values()]

    def list_names(self) -> list[str]:
        return list(self._skills.keys())

    def execute(self, name: str, **kwargs: Any) -> str:
        skill = self._skills.get(name)
        if skill is None:
            return json.dumps({"error": f"未知技能: {name}"}, ensure_ascii=False)
        try:
            return skill.execute(**kwargs)
        except Exception as e:
            return json.dumps(
                {"error": f"技能 {name} 执行失败: {e}"}, ensure_ascii=False
            )
