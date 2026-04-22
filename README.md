# mcp-authz

`mcp-authz` 是一个面向 LLM Agent 的工具调用授权与策略执行层，统一治理本地 Tool（LangChain）与 MCP Tool。

核心原则：
- Never trust the LLM
- 所有工具必须先注册为 `Capability`
- 所有调用必须经过 `InvocationGateway`
- 路由层不直接调用本地函数或 MCP client

## 1. 项目目标

本项目在执行层实现统一治理：
- 暴露前过滤：`ToolExposureFilter`
- 调用前授权：`PolicyEngine`
- 调用中分发：`InvocationGateway + Adapter`
- 调用后处理：`PostInvokeGuard`
- 全链路审计：`AuditLogger`

支持工具来源：
- 本地 LangChain `@tool`（`local_langchain.*`）
- MCP 工具（`mcp.*`）

## 2. 架构组件

- `CapabilityRegistry`：统一注册、查询能力
- `PolicyEngine`：RBAC + 参数级 self-scope（如 `user_id` 必须匹配 `identity.subject`）
- `InvocationGateway`：唯一执行入口
- `ToolExposureFilter`：按角色裁剪能力可见性
- `PostInvokeGuard`：统一敏感字段脱敏
- `AuditLogger`：记录 allow/deny、参数哈希、时延

## 3. 目录结构

```text
app/
  main.py
  config.py
  bootstrap.py
  core/
    capability.py
    identity.py
    invocation.py
  registry/
    registry.py
  policy/
    engine.py
    models.py
  gateway/
    gateway.py
    exposure.py
    post_guard.py
  adapters/
    base.py
    local.py
    langchain.py
    mcp.py
  examples/
    langchain_tools.py
    mcp_server.py
  api/
    routes.py
  observability/
    audit.py
    tracing.py
  storage/
    db.py
    models.py
tests/
  test_mvp.py
  test_langchain_integration.py
  test_mcp_integration.py
  test_end_to_end.py
scripts/
  dev.sh
  test.sh
requirements.txt
Makefile
.env.example
```

## 4. 本地开发环境

### 4.1 推荐方式（Makefile）

```bash
cp .env.example .env
make install
make run
```

服务默认启动：`http://127.0.0.1:8000`

### 4.2 手动方式

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 5. MCP 运行模式

通过环境变量 `MCP_TRANSPORT_MODE` 控制：

- `inprocess`（默认）
  - 使用真实 FastMCP Server + Client，适合本地稳定测试。
- `stdio`
  - 通过子进程 stdio 连接 MCP server。

`.env.example` 默认值：

```env
MCP_SERVER_ENABLED=true
MCP_TRANSPORT_MODE=inprocess
MCP_SERVER_COMMAND=python3
MCP_SERVER_ARGS=-m app.examples.mcp_server
```

## 6. 启动示例 MCP Server

用于手动联调 stdio 模式：

```bash
make mcp-server
```

或：

```bash
python -m app.examples.mcp_server
```

## 7. API 使用示例

### 7.1 查询全部能力

```bash
curl http://127.0.0.1:8000/capabilities
```

### 7.2 通过网关调用本地 LangChain Tool

```bash
curl -X POST http://127.0.0.1:8000/invoke \
  -H 'Content-Type: application/json' \
  -d '{
    "capability_id": "local_langchain.get_my_profile",
    "arguments": {"user_id": "alice"},
    "identity": {
      "subject": "alice",
      "tenant": "t1",
      "roles": ["user"],
      "scopes": []
    }
  }'
```

### 7.3 通过网关调用 MCP Tool

```bash
curl -X POST http://127.0.0.1:8000/invoke \
  -H 'Content-Type: application/json' \
  -d '{
    "capability_id": "mcp.lookup_ticket",
    "arguments": {"ticket_id": "T-123"},
    "identity": {
      "subject": "alice",
      "tenant": "t1",
      "roles": ["user"],
      "scopes": []
    }
  }'
```

### 7.4 查看审计日志

```bash
curl http://127.0.0.1:8000/audit
```

## 8. 测试

运行全部测试：

```bash
make test
```

或：

```bash
.venv/bin/pytest -q
```

当前覆盖：
- `tests/test_mvp.py`：核心策略与网关基础行为
- `tests/test_langchain_integration.py`：LangChain tool 注册、调用、越权拒绝、脱敏
- `tests/test_mcp_integration.py`：MCP tool 发现、调用、越权拒绝、脱敏
- `tests/test_end_to_end.py`：API 端到端（capabilities/invoke/audit/未注册/禁止绕过）

## 9. 统一治理验证清单

1. `GET /capabilities` 同时返回 `local_langchain.*` 与 `mcp.*`
2. 两类工具均通过 `POST /invoke` 调用成功
3. 非本人 `user_id` 调用被 `PolicyEngine` 拒绝
4. `salary/email/ssn_masked` 被 `PostInvokeGuard` 脱敏
5. `GET /audit` 记录本地与 MCP 两类调用
6. 未注册工具返回 `404`
7. 不存在绕过 Gateway 的路由（例如 `/invoke-direct`）

## 10. 常用命令

```bash
make install     # 安装依赖
make run         # 启动 FastAPI
make mcp-server  # 启动示例 MCP Server（stdio）
make test        # 运行测试
make lint        # 静态检查
```
