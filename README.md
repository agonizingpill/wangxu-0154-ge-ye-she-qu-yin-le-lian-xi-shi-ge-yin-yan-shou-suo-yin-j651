# 隔页 · 社区音乐练习室隔音验收索引

练习室隔音验收报告及索引事件序号经在线校验后生成可灰度切换且阻止撤回报告回显的实时报表检索。主要处理报告撤销晚于索引代际仍禁止旧代或回滚重新展示。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call search-reports --role viewer --body '{"route":"route-base","query":"quiet cello","visitor":"visitor-7"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19913`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `room-record`、`centre-inventory`、`studio-sizes`、`quiet-rooms`、`panel-groups`、`report-record`、`room-reports`、`monthly-proofs`、`passing-readings`、`change-record`、`report-change-log`、`change-pages`、`action-counts`、`changes-at-revision`、`index-backlog`、`generation-record`、`generation-history`、`posting-terms`、`report-posting-list`、`candidate-coverage`、`route-record`、`gray-sets`、`rollout-levels`、`full-gray`、`search-reports`、`transfer-record`。
- 操作员和管理员可用 `suspended-rooms`、`open-volume`、`record-report`、`examiner-reports`、`closed-certificates`、`weak-soundroom`、`append-change`、`removed-index-events`、`changes-by-centre`、`obsolete-generations`、`branch-extensions`、`stale-posting-review`、`production-index`、`generation-bindings`、`open-transfer`。
- 管理员专用 `register-room`、`suspend-room`、`withdraw-report`、`build-generation`、`retire-generation`、`open-route`、`shift-traffic`。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
