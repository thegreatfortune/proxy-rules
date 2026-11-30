# Proxy Rules

自用 Shadowrocket（小火箭）分流规则集与 iOS App 域名提取工具。

## 目录结构

```text
proxy-rules/
├── rules/
│   └── Direct_Bank.list   # 银行类直连 / 指定出口规则集
├── scripts/
│   └── extract.py         # 从 iOS App 隐私报告 (.ndjson) 提取 DOMAIN-SUFFIX 规则
└── README.md
```

## Shadowrocket（小火箭）接入方式

在 **配置 → 当前配置 `ⓘ` → 规则 → `+`** 中选择类型 **`RULE-SET`**，填写对应 Raw 地址并指定策略，放在 `[Rule]` 顶部：

- **Direct_Bank.list**（当前包含：ZA Bank 众安银行）
  ```text
  https://raw.githubusercontent.com/thegreatfortune/proxy-rules/main/rules/Direct_Bank.list
  ```

### `.list` 文件格式约定

- 每行只写规则类型与值，**不写末尾策略名**（策略由小火箭 `RULE-SET` 统一指定）。
- 常用语法：
  - `DOMAIN-SUFFIX,example.com`（推荐，匹配主域名及子域名）
  - `DOMAIN,sub.example.com`（精确匹配单域名）
  - `IP-CIDR,1.2.3.0/24,no-resolve`（IP 段务必带 `no-resolve`）
- 注释以 `#` 开头，按 App 分段维护。

## 新增 App 规则工作流（使用 `scripts/extract.py`）

1. 在 iPhone 开启 **设置 → 隐私与安全性 → App 隐私报告**；
2. 打开目标 App 把核心功能点一遍（约 1~2 分钟）；
3. 回到 **App 隐私报告** 页面底部点 **导出 App 隐私报告**，AirDrop 到 Mac 的 `~/Downloads`；
4. 在 Mac 终端运行脚本提取规则（纯 Python 标准库，无第三方依赖）：

```zsh
# 1. 自动读取 ~/Downloads 里最新的隐私报告，按 App 输出可直接复制的规则
python3 scripts/extract.py

# 2. 只看指定 App（按 bundleID 模糊过滤）
python3 scripts/extract.py --app za

# 3. 展开原始子域名，核对主域名归并是否正确
python3 scripts/extract.py --app za --detail

# 4. 指定任意路径的 .ndjson 文件
python3 scripts/extract.py ~/Downloads/App_Privacy_Report_xxx.ndjson
```

5. 脚本会自动：
   - 将子域名归并成二级主域名（兼容 `.com.hk` / `.com.cn` / `.co.uk` 等双后缀）并输出 `DOMAIN-SUFFIX,...`；
   - 将 Apple / Google / Firebase / Facebook / AppsFlyer / 极光 / 友盟等常见第三方 SDK 单独列在注释行，避免误加；
   - 单独列出直连 IP 供参考。
6. 将筛选后的规则贴入 `rules/` 下对应的 `.list` 文件，提交并推送到 GitHub，等待约 3~5 分钟 CDN 刷新后在小火箭点击 **更新外部资源** 即可生效。
