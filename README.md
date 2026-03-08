# 板块行情 API（基于 AKShare）

基于 [AKShare](https://github.com/akfamily/akshare) 开源项目的板块行情接口，供微信小程序调用。

## 安装

```bash
pip install -r requirements.txt
```

## 运行

```bash
python app.py
```

默认监听 `http://0.0.0.0:5000`。

## 数据源

- **行业/概念**：同花顺(ths) 优先 → 新浪/东财 → demo（行业网络失败时）
- **地域**：东财

## API

### GET /api/sector

| 参数 | 说明 |
|------|------|
| type | industry（行业）\| concept（概念）\| region（地域）|

**响应示例：**
```json
{
  "code": 0,
  "data": [
    {"code": "BK0880", "name": "银行", "changePercent": 0.74, "netFlow": 0}
  ],
  "source": "ths"
}
```

## 部署

可部署到 Railway、Render、自建服务器等。确保将服务地址配置到小程序的 `SECTOR_API_BASE`。

## 微信小程序配置

1. 部署后得到如 `https://your-api.example.com`
2. 在 `pages/market/market.js` 顶部设置 `SECTOR_API_BASE`
3. 在微信公众平台 request 合法域名中添加该域名

---

## API 访问排查（本地打不开时）

### 1. 启动 API

在项目根目录打开终端（或 VS Code 集成终端），执行：

```bash
cd akshare-sector-api
pip install -r requirements.txt
python app.py
```

看到 `Running on http://0.0.0.0:5000` 表示启动成功，**保持此窗口不要关闭**。

### 2. 本机浏览器测试

在**同一台电脑**的浏览器地址栏输入：

- `http://127.0.0.1:5000/` —— 应看到接口说明
- `http://127.0.0.1:5000/api/sector?type=industry` —— 应返回 JSON 数组

若浏览器也打不开，检查：
- 端口 5000 是否被占用（改 `app.py` 最后一行的 `port=5000` 为其他端口如 `5001`）
- 防火墙是否拦截（临时关闭测试，或放行 Python）

### 3. 小程序配置

在 `pages/market/market.js` 第 6 行：

| 调试环境 | SECTOR_API_BASE |
|----------|-----------------|
| 微信开发者工具（本机） | `'http://127.0.0.1:5000/'` |
| 真机预览（手机和电脑同一 WiFi） | `'http://你的电脑IP:5000/'` |

本机 IP 可在 PowerShell 执行 `ipconfig` 查看 IPv4 地址（如 `192.168.10.101`）。

### 4. 开发者工具设置

微信开发者工具 → 右上角「详情」→「本地设置」→ 勾选：

- **不校验合法域名、web-view（业务域名）、TLS 版本以及 HTTPS 证书**

否则无法请求 `http://` 本地地址。

### 5. 真机预览

真机需能访问 API，请确认：

1. **SECTOR_API_BASE** 使用电脑局域网 IP（如 `http://192.168.10.101:5000/`），不要用 `127.0.0.1`
2. **手机与电脑连同一 WiFi**
3. **Windows 防火墙**：放行 Python 或 5000 端口（控制面板 → Windows Defender 防火墙 → 高级设置 → 入站规则 → 新建规则 → 端口 → TCP 5000）
4. 使用「真机调试」而非「预览」，以便应用「不校验合法域名」设置
