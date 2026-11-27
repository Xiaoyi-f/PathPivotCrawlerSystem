"""反检测脚本：注入到 Playwright 页面，隐藏自动化特征"""
# 说明：BOSS直聘等平台会检测 navigator.webdriver 等特征，
# 通过 add_init_script 在页面加载前注入，模拟真实浏览器环境

# 浏览器伪装
INIT_SCRIPT = """
Object.defineProperty(navigator, "webdriver", { get: () => undefined });
window.chrome = { runtime: {} };
Object.defineProperty(navigator, "languages", { get: () => ['zh-CN', 'zh', 'en'] });
Object.defineProperty(navigator, "plugins", {
    get: () => {
        const pluginList = [
            { name: "PDF Viewer", filename: "internal-pdf-viewer", description: "Portable Document Format", length: 1 },
            { name: "Chrome PDF Viewer", filename: "mhjfbmdgcfjbbpaeojofohoefgiehjai", description: "", length: 1 },
            { name: "Chromium PDF Viewer", filename: "internal-pdf-viewer", description: "Portable Document Format", length: 1 },
        ];
        pluginList.item = function (idx) { return this[idx] || null; };
        pluginList.namedItem = function (name) { return this.find(p => p.name === name) || null; };
        return pluginList;
    }
});
const _orig_query = window.navigator.permissions.query;
window.navigator.permissions.query = (p) =>
    p.name === "notifications"
        ? Promise.resolve({ state: Notification.permission })
        : _orig_query(p);
"""

# 身份伪装
# 常见 User-Agent（可轮换，降低封禁概率）
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
]
