"""
NapCat 群友批量改名工具
======================
基于 NapCat (OneBot v11) 正向 WebSocket，批量修改 QQ 群成员的群名片 (card name)。

用法: uv run python main.py
"""

import asyncio
import json
import sys
import tomllib
from pathlib import Path
from typing import Any

import websockets


# ──────────────────────────── 配置加载 ────────────────────────────

def load_config(path: str = "config.toml") -> dict:
    """加载 config.toml 配置文件"""
    config_path = Path(path)
    if not config_path.exists():
        print(f"[错误] 配置文件 {path} 不存在，请先创建配置文件。")
        sys.exit(1)
    with open(config_path, "rb") as f:
        return tomllib.load(f)


# ──────────────────────────── OneBot API ────────────────────────────

class OneBotClient:
    """OneBot v11 正向 WebSocket 客户端"""

    def __init__(self, ws_url: str, access_token: str = ""):
        self.ws_url = ws_url
        self.access_token = access_token
        self._ws: websockets.ClientConnection | None = None
        self._echo_counter = 0

    async def connect(self):
        """建立 WebSocket 连接"""
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        try:
            self._ws = await websockets.connect(
                self.ws_url,
                additional_headers=headers,
            )
            print(f"[连接] 已连接到 NapCat: {self.ws_url}")
        except Exception as e:
            print(f"[错误] 无法连接到 NapCat ({self.ws_url}): {e}")
            print("[提示] 请确认:")
            print("  1. NapCat 已启动并开启了正向 WebSocket 服务")
            print("  2. config.toml 中的 ws_url 地址和端口正确")
            print("  3. access_token 与 NapCat 设置一致")
            sys.exit(1)

    async def close(self):
        """关闭连接"""
        if self._ws:
            await self._ws.close()
            print("[连接] 已断开连接")

    async def call_api(self, action: str, params: dict | None = None) -> dict:
        """
        调用 OneBot API

        Args:
            action: API 动作名称，如 'get_group_member_list'
            params: API 参数

        Returns:
            API 返回数据
        """
        self._echo_counter += 1
        echo = str(self._echo_counter)

        request = {
            "action": action,
            "params": params or {},
            "echo": echo,
        }

        assert self._ws is not None, "未连接，请先调用 connect()"
        await self._ws.send(json.dumps(request))

        # 等待匹配的响应（跳过事件推送）
        while True:
            raw = await asyncio.wait_for(self._ws.recv(), timeout=30)
            response = json.loads(raw)
            # OneBot 事件没有 echo 字段，跳过
            if response.get("echo") == echo:
                if response.get("status") == "failed":
                    print(f"[API 错误] {action}: {response.get('message', '未知错误')}")
                return response

    async def get_login_info(self) -> dict:
        """获取登录号信息"""
        resp = await self.call_api("get_login_info")
        return resp.get("data", {})

    async def get_group_member_list(self, group_id: int) -> list[dict]:
        """获取群成员列表"""
        resp = await self.call_api("get_group_member_list", {"group_id": group_id})
        return resp.get("data", [])

    async def set_group_card(self, group_id: int, user_id: int, card: str) -> bool:
        """
        设置群名片

        Args:
            group_id: 群号
            user_id: QQ 号
            card: 新群名片（空字符串表示删除群名片）

        Returns:
            是否成功
        """
        resp = await self.call_api("set_group_card", {
            "group_id": group_id,
            "user_id": user_id,
            "card": card,
        })
        return resp.get("status") != "failed"


# ──────────────────────────── 成员筛选 ────────────────────────────

def _match_keywords(card: str, nickname: str, match_mode: str, keywords: list[str]) -> bool:
    """
    检测群名片/昵称是否匹配关键词

    Returns:
        True = 匹配到了关键词
    """
    if match_mode == "exact":
        return card in keywords or nickname in keywords

    if match_mode == "contains":
        for kw in keywords:
            if kw in card or kw in nickname:
                return True
        return False

    return False


def should_rename(member: dict, config: dict, self_id: int) -> bool:
    """
    判断成员是否应该被改名

    支持两种逻辑:
      - 正常模式 (invert_match=false): 匹配到关键词 → 改名
      - 合规检测模式 (invert_match=true): 先检测群名片是否符合条件，
        不符合（不匹配关键词）→ 改名

    Args:
        member: 群成员信息
        config: rename 配置节
        self_id: 机器人自身 QQ 号

    Returns:
        是否应该改名
    """
    user_id = member.get("user_id", 0)
    role = member.get("role", "member")  # owner / admin / member

    # 排除自己
    if config.get("exclude_self", True) and user_id == self_id:
        return False

    # 排除管理员和群主
    if config.get("exclude_admin", False) and role in ("owner", "admin"):
        return False

    match_mode = config.get("match_mode", "all")
    invert_match = config.get("invert_match", False)

    # "all" 模式：选所有人，invert_match 在此模式下无效
    if match_mode == "all":
        return True

    # 获取当前群名片和昵称
    card = member.get("card", "") or ""
    nickname = member.get("nickname", "") or ""
    keywords = config.get("keywords", [])

    if not keywords:
        print("[警告] match_mode 不是 'all'，但 keywords 为空，将不会匹配任何成员")
        return False

    matched = _match_keywords(card, nickname, match_mode, keywords)

    if invert_match:
        # 合规检测模式：匹配到 = 符合条件 = 不需要改，没匹配到 = 不符合 = 需要改
        return not matched
    else:
        # 正常模式：匹配到 = 需要改
        return matched


def format_new_card(template: str, member: dict) -> str:
    """
    根据模板生成新群名片

    支持占位符:
        {original_card} - 原群名片
        {original_nick} - 原 QQ 昵称
        {qq}             - QQ 号
    """
    card = member.get("card", "") or ""
    nickname = member.get("nickname", "") or ""
    user_id = member.get("user_id", 0)

    return template.format(
        original_card=card if card else nickname,
        original_nick=nickname,
        qq=str(user_id),
    )


# ──────────────────────────── 主流程 ────────────────────────────

async def main():
    print("=" * 60)
    print("  NapCat 群友批量改名工具")
    print("=" * 60)
    print()

    # 1. 加载配置
    config = load_config()
    napcat_cfg = config.get("napcat", {})
    target_cfg = config.get("target", {})
    rename_cfg = config.get("rename", {})

    ws_url = napcat_cfg.get("ws_url", "ws://127.0.0.1:3001")
    access_token = napcat_cfg.get("access_token", "")
    group_id = target_cfg.get("group_id")

    if not group_id:
        print("[错误] 请在 config.toml 中配置 target.group_id (目标群号)")
        sys.exit(1)

    new_card_template = rename_cfg.get("new_card", "")
    if not new_card_template:
        print("[错误] 请在 config.toml 中配置 rename.new_card (新群名片)")
        sys.exit(1)

    match_mode = rename_cfg.get("match_mode", "all")
    keywords = rename_cfg.get("keywords", [])
    invert_match = rename_cfg.get("invert_match", False)

    print(f"[配置] 目标群号: {group_id}")
    print(f"[配置] 匹配模式: {match_mode}")
    if invert_match:
        print("[配置] 合规检测模式: 已开启 (不符合条件的成员将被改名)")
    if match_mode != "all":
        print(f"[配置] 匹配关键词: {keywords}")
    print(f"[配置] 新群名片模板: {new_card_template}")
    print(f"[配置] 排除自己: {rename_cfg.get('exclude_self', True)}")
    print(f"[配置] 排除管理员: {rename_cfg.get('exclude_admin', False)}")
    print()

    # 2. 连接 NapCat
    client = OneBotClient(ws_url, access_token)
    await client.connect()

    try:
        # 获取机器人自身 QQ 号
        login_info = await client.get_login_info()
        self_id = login_info.get("user_id", 0)
        print(f"[信息] 当前登录账号: {login_info.get('nickname', '未知')} ({self_id})")
        print()

        # 3. 获取群成员列表
        print(f"[操作] 正在获取群 {group_id} 的成员列表...")
        members = await client.get_group_member_list(group_id)

        if not members:
            print("[错误] 获取群成员列表失败或群成员为空")
            return

        print(f"[信息] 群成员总数: {len(members)}")

        # 4. 筛选需要改名的成员
        targets: list[dict[str, Any]] = []
        for m in members:
            if should_rename(m, rename_cfg, self_id):
                targets.append(m)

        print(f"[信息] 符合条件的成员数: {len(targets)}")
        print()

        if not targets:
            print("[完成] 没有符合条件的成员需要改名")
            return

        # 5. 确认操作
        print("即将改名的成员列表:")
        print("-" * 50)
        for i, m in enumerate(targets, 1):
            card = m.get("card", "") or ""
            nick = m.get("nickname", "") or ""
            display = card if card else nick
            new_card = format_new_card(new_card_template, m)
            print(f"  {i:3d}. {display} ({m['user_id']})  →  {new_card}")
        print("-" * 50)
        print()

        confirm = input(f"确认要修改以上 {len(targets)} 位成员的群名片吗？(y/N): ").strip().lower()
        if confirm != "y":
            print("[取消] 用户取消操作")
            return

        print()

        # 6. 执行改名
        success_count = 0
        fail_count = 0

        for i, m in enumerate(targets, 1):
            user_id = m["user_id"]
            card = m.get("card", "") or ""
            nick = m.get("nickname", "") or ""
            display = card if card else nick
            new_card = format_new_card(new_card_template, m)

            ok = await client.set_group_card(group_id, user_id, new_card)

            if ok:
                success_count += 1
                print(f"  [{i}/{len(targets)}] ✓ {display} → {new_card}")
            else:
                fail_count += 1
                print(f"  [{i}/{len(targets)}] ✗ {display} → 改名失败")

            # 避免请求过快被限制
            await asyncio.sleep(0.5)

        # 7. 结果统计
        print()
        print("=" * 40)
        print(f"  改名完成！成功: {success_count}  失败: {fail_count}")
        print("=" * 40)

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
