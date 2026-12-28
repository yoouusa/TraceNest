# TraceNest · 知溯

一个能把检索结果定位到原文行号的知识库 Demo。用浏览器体验离线检索，或启动 [WeKnora v0.9.3](https://github.com/Tencent/WeKnora/tree/v0.9.3) 体验混合检索和 Wiki 问答。

**[下载项目 ZIP](https://github.com/yoouusa/TraceNest/archive/refs/heads/main.zip)** · [示例文档](examples/Aurora.md) · [本地服务](#启动-weknora-服务)

![TraceNest 检索示例，左侧按相关性排序，右侧定位原文](docs/preview.jpg)

## 30 秒体验

1. 下载并解压整个项目，用 Chrome 或 Edge 打开 `demo/index.html`。无需安装依赖或填写 API Key。
2. 默认问题会定位到 `Aurora.md` 第 7 行。归档周期为 **37 天**，从审核通过当天开始计算。
3. 点击「缺少签名怎么办？」查看第 11 行的例外规则。点击「复制引用」可一起复制段落、文件名和行号。
4. 通过「导入文档」添加自己的 UTF-8 Markdown 或 TXT。同名导入会更新本页中的文档，可用左上方下拉框限定检索范围。

离线模式按行切分正文，长行按 400 字符分块，重叠 40 字符。中文使用相邻双字切词，英文按词匹配，使用 BM25 排序，最多显示 12 条。分数用于同一次检索内排序。页面只展示原文，不调用生成模型。文件仅存于当前页面内存，刷新后恢复示例。最多 20 份文档，每份不超过 512 KB、10,000 行。

## 启动 WeKnora 服务

需要 Python 3.9+、Docker Desktop（Linux 容器）或 Docker Engine，以及 Docker Compose v2.24.4+。首次启动需联网下载镜像并预留数 GB 空间。

| 操作 | Windows | Linux / macOS |
| --- | --- | --- |
| 启动 | 双击 `start.bat` | `python3 run.py start` |
| 创建知识库与智能体 | 双击 `setup-kb.bat` | `python3 deploy/setup_kb.py` |
| 停止并保留数据 | 双击 `stop.bat` | `python3 run.py stop` |

1. 启动后打开 [TraceNest](http://127.0.0.1:18180/tracenest/)，点击「Wiki 问答」，或直接进入 [WeKnora](http://127.0.0.1:18180/) 注册本地账号。
2. 在模型管理中配置支持工具调用的对话模型和向量模型，测试连通性，确认向量维度。可选配置重排模型。
3. 运行建库向导，按提示登录并选择模型。每次执行会新建一个知识库和绑定该库的智能体。向导启用关键词、向量检索、父子分块与自动 Wiki，选择重排模型后还会向智能体开放原文检索工具。
4. 在 WeKnora 知识库中上传 `examples/Aurora.md`，等待处理完成，在快速问答中复查归档期限。等 Wiki 生成后，再让维基问答智能体核对缺签场景。离线页面与后端数据互相独立，文件不会自动同步。

**数据与费用**　首次运行会生成本机 `.env`。请和 Docker 数据卷一起备份，勿提交密钥、日志和私有资料。外部模型可能接收文档内容并产生费用，建议先使用虚构样例。此配置用于本机演示，默认仅绑定回环地址。

### 运行检查

在项目根目录运行以下命令。Windows 可用 `py -3` 替换 `python3`。

```bash
python3 run.py check   # 初始化配置并执行 docker compose config -q
python3 run.py status  # 查看容器状态
python3 run.py logs    # 查看最近日志，分享前请脱敏
```

- 端口冲突时修改 `.env` 中的 `FRONTEND_PORT` 和 `APP_PORT`，再执行 start。默认后端健康检查位于 [127.0.0.1:18181/health](http://127.0.0.1:18181/health)。
- `docreader-auth-init` 是一次性任务，正常完成后应退出。若网页一直无法就绪，先检查镜像拉取、容器状态和模型连通性。
- 部署脚本使用独立 Compose 项目 `tracenest`。在同一 Docker 主机上运行多个副本会共用项目名和数据卷。

### 自动化测试

下列测试不依赖 Docker、外部模型或账号。检索测试需要 Node.js 18+。Python 测试使用临时配置和模拟 API，不会改动本地知识库。

```bash
node --test tests/search.test.js
python3 -m unittest discover -s tests
```

## 实现范围与来源

- `demo/` 包含独立的浏览器检索页面、分块与排序逻辑、行号定位和引用复制。三份示例均为虚构资料。
- `run.py`、`compose.yaml`、`deploy/` 提供本地部署、建库向导与两条问答路由映射。前端端口的 `/sessions/{id}/knowledge-qa` 和 `/sessions/{id}/agent-qa` 转发到上游鉴权接口，保留流式响应。
- Docker 模式直接使用腾讯 WeKnora 发布镜像。文档解析、向量检索、Wiki 生成、智能体与服务端界面由上游提供，保留上游名称。仓库不包含镜像、模型权重或完整上游源码。
- 部署配置和 Nginx 模板基于 [Tencent/WeKnora v0.9.3](https://github.com/Tencent/WeKnora/tree/v0.9.3) 适配。上游版权与第三方组件说明见 [LICENSE](LICENSE)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和 [上游许可证目录](https://github.com/Tencent/WeKnora/tree/v0.9.3/licenses)。
