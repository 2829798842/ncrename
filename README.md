# 🔄 NapCat 群友批量改名工具 (ncrename)

# 用于修正群聊被管理员爆破昵称

> 基于 [NapCat](https://github.com/NapNeko/NapCatQQ) (OneBot v11 协议) 的 QQ 群成员群名片批量修改工具。  
> 一行命令，精准筛选，统一改名。

---

## 📋 目录

- [功能特性](#-功能特性)
- [前置知识：card name vs nickname](#-前置知识card-name-vs-nickname)
- [环境准备](#-环境准备)
- [NapCat 端配置（重要）](#-napcat-端配置重要)
- [安装与运行](#-安装与运行)
- [配置文件详解](#-配置文件详解)
- [使用示例](#-使用示例)
- [常见问题](#-常见问题)
- [License](#-license)

---

## ✨ 功能特性

| 功能              | 说明                                                      |
| ----------------- | --------------------------------------------------------- |
| 🎯 **一键全选**   | `match_mode = "all"`，选中所有群友进行改名                |
| 🔍 **精确匹配**   | 群名片或昵称**等于**关键词列表中的任一项                  |
| 📦 **包含匹配**   | 群名片或昵称**包含**关键词列表中的任一项（模糊匹配）      |
| 🏷️ **模板化改名** | 支持 `{original_card}`、`{original_nick}`、`{qq}` 占位符  |
| 🛡️ **安全确认**   | 执行前列出所有目标成员并显示改名预览，需手动输入 `y` 确认 |
| ⚙️ **灵活过滤**   | 可选排除机器人自身、排除管理员/群主                       |

---

## 📖 前置知识：card name vs nickname

> 本工具修改的是**群名片 (card name)**，而**不是** QQ 昵称 (nickname)。理解两者的区别非常重要。

|                    | 群名片 (card name)                        | 昵称 (nickname)                  |
| ------------------ | ----------------------------------------- | -------------------------------- |
| **是什么**         | 某个群里显示的名称                        | QQ 账号全局昵称                  |
| **作用范围**       | 仅在设置的那个群内生效                    | 全局可见（所有群、好友、空间等） |
| **谁能改**         | **群管理员/群主**可以修改任何成员的群名片 | **仅自己**可以修改自己的昵称     |
| **本工具能否修改** | ✅ 能（需要管理员权限）                   | ❌ 不能                          |

简单来说：

- 如果某人在群里显示为 `张三`，这个名字就是他的**群名片**（如果设置了的话），或者是他的 **QQ 昵称**（如果没设置群名片）
- 本工具修改的就是群名片，修改后只在当前群里生效

---

## 🔧 环境准备

### 必需软件

| 软件       | 最低版本 | 安装方式                                                                                   |
| ---------- | -------- | ------------------------------------------------------------------------------------------ |
| **Python** | 3.12+    | [python.org](https://www.python.org/downloads/)                                            |
| **uv**     | 最新版   | `pip install uv` 或参见 [uv 文档](https://docs.astral.sh/uv/getting-started/installation/) |
| **NapCat** | 最新版   | 参见 [NapCat 文档](https://github.com/NapNeko/NapCatQQ)                                    |

### 机器人账号要求

- ⚠️ **机器人 QQ 账号必须是目标群的管理员或群主**，否则无权修改他人群名片
- NapCat 已成功登录该 QQ 账号

---

## 🔌 NapCat 端配置（重要）

### ✅ 使用正向 WebSocket（Forward WebSocket）

本工具使用 **正向 WebSocket** 连接 NapCat。

> **什么是正向 WebSocket？**
>
> - **正向 WS**：NapCat 作为 WebSocket **服务端**，本工具主动连接它
> - **反向 WS**：本工具作为服务端，NapCat 主动连接过来
>
> 本工具是一次性执行的脚本，不需要常驻运行，因此使用**正向 WS** 最为简单直接。

### NapCat 配置步骤

1. 打开 NapCat 的 **WebUI 管理面板**
   - 通常地址为 `http://127.0.0.1:6099`
   - 首次使用需要设置管理密码

2. 进入 **网络配置** 页面

3. 点击 **添加配置** → 选择 **正向 WebSocket**

4. 按以下参数配置：

   | 设置项       | 推荐值       | 说明                                                        |
   | ------------ | ------------ | ----------------------------------------------------------- |
   | **启用**     | ✅ 开        | 必须开启                                                    |
   | **名称**     | `ncrename`   | 随便起个名字                                                |
   | **监听地址** | `0.0.0.0`    | `127.0.0.1` = 仅本机，`0.0.0.0` = 允许远程                  |
   | **端口**     | `3001`       | 默认端口，可自定义，需与 `config.toml` 一致                 |
   | **Token**    | 留空或自定义 | 如果填写，需在 `config.toml` 的 `access_token` 中填写相同值 |
   | **消息格式** | `数组`       | 推荐使用数组格式                                            |

5. 点击 **保存** 并确认生效

### ❌ 不要使用反向 WebSocket

反向 WebSocket 需要本工具先启动一个 WebSocket 服务端并持续监听，等待 NapCat 来连接。这对于一次性执行的批量操作脚本来说增加了不必要的复杂度。**请务必使用正向 WebSocket。**

---

## 🚀 安装与运行

```bash
# 1. 克隆/下载项目
git clone <repo-url>
cd ncrename

# 2. 创建 uv 虚拟环境
uv venv

# 3. 安装依赖（使用阿里云镜像加速）
uv pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple --upgrade

# 4. 编辑配置文件（按实际情况填写）
#    修改 config.toml 中的群号、改名规则等

# 5. 运行！
uv run python main.py
```

运行后程序会：

1. 连接 NapCat
2. 获取目标群的成员列表
3. 根据匹配规则筛选出需要改名的成员
4. **列出所有即将改名的成员及预览**
5. 等待你输入 `y` 确认后才执行改名

---

## 📝 配置文件详解

所有配置都写在项目根目录的 `config.toml` 中：

### `[napcat]` — NapCat 连接配置

```toml
[napcat]
ws_url = "ws://127.0.0.1:3001"   # NapCat 正向 WS 地址
access_token = ""                 # Token（与 NapCat 设置保持一致，没有则留空）
```

### `[target]` — 目标群配置

```toml
[target]
group_id = 123456789   # 要操作的群号
```

### `[rename]` — 改名规则

```toml
[rename]
new_card = "新名片"              # 新群名片（支持模板占位符）
match_mode = "all"               # 匹配模式: "all" / "exact" / "contains"
keywords = ["关键词1", "关键词2"] # 关键词列表（all 模式下忽略）
invert_match = false             # 反转匹配（合规检测模式），默认为 false
exclude_self = true              # 是否排除机器人自己
exclude_admin = false            # 是否排除管理员和群主
```

### 占位符说明

在 `new_card` 中可以使用以下占位符，程序会自动替换为每个成员的实际信息：

| 占位符            | 替换为                     | 示例       |
| ----------------- | -------------------------- | ---------- |
| `{original_card}` | 原群名片（若为空则用昵称） | `张三`     |
| `{original_nick}` | 原 QQ 昵称                 | `zhangsan` |
| `{qq}`            | QQ 号码                    | `1234567`  |

### 匹配模式详解

#### `"all"` — 一键全选

选中群内所有成员（受 `exclude_self` 和 `exclude_admin` 约束），不需要配置 `keywords`。

```toml
match_mode = "all"
new_card = "【已认证】{original_card}"
# 结果: 所有人的群名片前面都加上 "【已认证】"
```

#### `"exact"` — 精确匹配

群名片或昵称**完全等于** `keywords` 列表中的某一项时，才会被选中。

```toml
match_mode = "exact"
keywords = ["张三", "李四", "王五"]
new_card = "【VIP】{original_card}"
# 结果: 只有群名片/昵称为 "张三"、"李四"、"王五" 的人会被改名
```

#### `"contains"` — 包含匹配

群名片或昵称**包含** `keywords` 列表中的某一项时，就会被选中。这是一个模糊匹配模式。

```toml
match_mode = "contains"
keywords = ["未认证", "新人", "待审核"]
new_card = "【请改名】{original_card}"
# 结果: 群名片或昵称中含有 "未认证"、"新人"、"待审核" 的人都会被选中
# 例如 "未认证-张三"、"新人小王" 都会被匹配到
```

### 合规检测模式 (`invert_match`)

当 `invert_match = true` 时，匹配逻辑**反转**：

- 正常模式：匹配到关键词 → 改名
- **合规检测模式**：先检测群名片是否**符合条件**（匹配关键词），**不符合的**才改名

这在以下场景非常有用：要求所有群友的群名片必须包含某些字眼（如班级、姓名格式），不包含的统一改掉。

```toml
# 检测群名片是否包含「级」或「班」，不包含的统一改为 QQ 昵称
match_mode = "contains"
keywords = ["级", "班"]
invert_match = true
new_card = "{original_nick}"

# 结果：
# "21级-张三"   → 包含「级」→ 符合条件 → 不改
# "李四"         → 不包含     → 不符合   → 改为 QQ 昵称
# "王五同学"     → 不包含     → 不符合   → 改为 QQ 昵称
```

---

## 💡 使用示例

### 场景 1：给全员加统一前缀

```toml
[rename]
new_card = "【XXX群】{original_card}"
match_mode = "all"
exclude_self = true
exclude_admin = true   # 不动管理员
```

### 场景 2：把包含违规字眼的群名片改掉

```toml
[rename]
new_card = "请修改群名片"
match_mode = "contains"
keywords = ["广告", "代购", "加微信", "招代理"]
```

### 场景 3：给特定人改名

```toml
[rename]
new_card = "【管理组】{original_card}"
match_mode = "exact"
keywords = ["张三", "李四"]
```

### 场景 4：合规检测 — 群名片不含必要信息就重置为昵称

> 要求所有人群名片必须包含「级」字（如 "21级-张三"），不包含的一律重置为 QQ 昵称。

```toml
[rename]
new_card = "{original_nick}"
match_mode = "contains"
keywords = ["级"]
invert_match = true
```

### 场景 5：统一格式 - 全部使用 QQ 号作为群名片

```toml
[rename]
new_card = "{qq}"
match_mode = "all"
exclude_self = true
```

---

## ❓ 常见问题

### Q: 连接失败怎么办？

检查以下几点：

1. NapCat 是否已启动并成功登录 QQ
2. NapCat 是否启用了**正向 WebSocket** 服务（不是反向！）
3. `config.toml` 中的 `ws_url` 端口是否与 NapCat 设置一致
4. `access_token` 是否与 NapCat 的 Token 设置一致（区分大小写）
5. 防火墙是否放行了对应端口

### Q: 改名没有生效？

- 确认机器人 QQ 账号是**群管理员或群主**
- 群主的群名片只有群主自己能改，管理员无法修改群主的群名片

### Q: 能改 QQ 昵称 (nickname) 吗？

**不能。** QQ 昵称是用户个人设置，只能由本人修改。本工具只能修改群名片 (card name)，即群内显示的名字。详见 [card name vs nickname](#-前置知识card-name-vs-nickname)。

### Q: 改名速度能不能快一点？

程序默认每改一个人间隔 0.5 秒，这是为了避免触发 QQ 的频率限制。如果去掉间隔可能会导致请求被拦截或账号受限，不建议修改。

### Q: 支持多个群同时操作吗？

目前 `config.toml` 只支持配置一个群。如果需要操作多个群，可以修改 `group_id` 后再次运行。

---

## 📄 License

本项目采用 [GNU General Public License v3.0 (GPLv3)](LICENSE) 许可证。

简单来说：

- ✅ 可以自由使用、修改和分发
- ✅ 修改后的版本也必须开源并使用 GPLv3
- ✅ 必须保留原始版权和许可声明
