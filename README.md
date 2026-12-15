# 平板跑原生 DeepSeek Harness，不解锁不刷机，一键启动

一加 Pad 3 Pro 实测跑通：Termux + Ubuntu 容器，桌面小部件点一下，
浏览器自动打开 dsh。不用解锁、不用刷机、不用电脑。
其他 arm64 安卓设备原理相同。

## 常见问题

**1. 为什么不直接用电脑？**
有电脑谁用平板。但没电脑、或者电脑不在手边的时候呢？
宿舍、教室、图书馆，平板掏出来就能改代码，
这就是这个方案存在的意义。

**2. 为什么不用手机版 DeepSeek？**
那只是个聊天框。dsh 能读写本地文件、执行命令、跑完整项目，
是干活的智能体，不是陪聊的。

**3. 适合谁？**
没电脑的学生党；需要随时随地改代码的人；
想玩桌面级 AI 工具、又不想解锁刷机折腾的人。

**4. 额度哪来？这条最重要**
阿里云大学生认证送 300 元 AI 额度，千问 API 直接填进 dsh 就能用。
等于一分钱不花，白嫖一整套桌面级 AI 环境，学生党赶紧去领。

## 为什么要套一层容器

dsh 有原生模块（如 node-pty），没有 Android arm64 预编译包，
直接在 Termux 里装会启动失败。proot-distro 的 Ubuntu 容器是标准
Linux arm64 环境，原生模块有现成包，就算要编译也有工具链。

## 安装步骤

### 1. Termux 里装容器

```bash
termux-wake-lock
pkg install proot-distro
proot-distro install ubuntu   # 拉 Docker Hub 镜像，连不上就开 VPN 重试
proot-distro login ubuntu
```

### 2. 容器里装编译工具和 Node

```bash
apt update && apt install -y curl ca-certificates gnupg build-essential python3 git
```

Node 用国内镜像装（NodeSource 官方源在国内很慢）：

```bash
curl -fsSL https://npmmirror.com/mirrors/node/v24.22.3/node-v24.22.3-linux-arm64.tar.xz -o /tmp/node.tar.xz && tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 && node --version
```

dsh 要求 Node >= 24.22.3。

> apt 慢的话换中科大镜像：
> `sed -i 's|http://archive.ubuntu.com|https://mirrors.ustc.edu.cn|g; s|http://security.ubuntu.com|https://mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/ubuntu.sources`
> 然后关 VPN 再 `apt update`。

### 3. 装 dsh（国内 npm 镜像）

```bash
npm install -g @deepseek-ai/dsh --registry=https://registry.npmmirror.com --fetch-retries=5 --fetch-timeout=600000
```

包很多（约 665 个），大包可能超时，重跑同一条即可，已下载的走缓存。

装完如果提示 install scripts 被拦，放行重跑：

```bash
npm install -g --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty,protobufjs @deepseek-ai/dsh --registry=https://registry.npmmirror.com
```

### 4. 启动验证

```bash
mkdir -p ~/dsh-workspace && cd ~/dsh-workspace && dsh web --no-open
```

把终端打印的完整网址（127.0.0.1:3080 带 token）复制到平板浏览器打开。
首次：填 API 密钥（设置 → 模型；DeepSeek / 千问等均可），选工作区目录。

注意：
- 账号登录和 API 密钥是两条独立的路，登录被拦可以只用密钥。
- 模型调用按 API 价格扣费，不是免费聊天额度。
- Termux 被安卓压后台会断连：分屏保持前台，或开 wakelock +
  Termux 电池设「无限制」。

## 一键启动（Termux:Widget）

装 Termux:Widget（签名须与 Termux 一致，GitHub 版 Termux 配
GitHub 版 Widget）。在 Termux（不是容器）里写脚本：

```bash
mkdir -p ~/.shortcuts
cat > ~/.shortcuts/dsh启动.sh <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
proot-distro login ubuntu -- bash -c 'cd ~/dsh-workspace && dsh web --no-open' 2>&1 | while IFS= read -r line; do
  echo "$line"
  case "$line" in
    *"http://127.0.0.1:3080"*)
      url=$(printf '%s' "$line" | grep -o 'http://127.0.0.1:3080[^ ]*')
      termux-open-url "$url" 2>/dev/null || am start -a android.intent.action.VIEW -d "$url" >/dev/null 2>&1
      ;;
  esac
done
EOF
chmod +x ~/.shortcuts/dsh启动.sh
chmod 700 ~/.shortcuts
```

权限：设置 → 应用 → Termux → 悬浮窗「允许」、「后台弹出界面」「允许」。

桌面长按 → 小部件 → Termux:Widget 拖到桌面，点列表里的
「dsh启动.sh」那一行，等几十秒浏览器自动打开 dsh 页面。
用完直接清理后台即可，登录和密钥都保留。

## 常见坑

- **点小部件只跳进红色界面**：打开 Termux:Widget 点
  「REFRESH WIDGETS」；还不行删掉桌面小部件重新加。
- **端口被占（EADDRINUSE 3080）**：上次的 dsh 没停干净。
  Termux 里 `proot-distro login ubuntu -- pkill -f dsh` 后再启动。
- **浏览器没自动弹**：手动复制 Termux 里打印的完整网址；
  检查上面的悬浮窗 / 后台弹出界面权限。
- **登录一直加载 / 429**：账号接口可能被网络出口 IP 拦截，
  换热点，或跳过账号登录只用 API 密钥。
- **下载慢**：Node 和 npm 都走国内镜像（见上）；apt 换中科大源；
  只有拉 Ubuntu 镜像那一步可能需要 VPN。

## 更新 dsh

```bash
proot-distro login ubuntu
npm install -g @deepseek-ai/dsh --registry=https://registry.npmmirror.com
```
