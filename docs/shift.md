# 隔页 · 社区音乐练习室隔音验收索引值班交接

上游提供练习室隔音验收报告及索引事件序号，下游采用可灰度切换且阻止撤回报告回显的实时报表检索。

报告撤销晚于索引代际仍禁止旧代或回滚重新展示。在线计算依据为验收日志游标增量倒排、稳定流量桶与回滚后当前资格重验。

## 模块和业务规则

- 练习室结构验收台账。登记练习室隔音上限与构造。封闭房间时撤回所有验收查询中的可使用提示。
- 隔音验收报告。报告保留现场平均噪声读数与描述，以房间版及报告状态裁决是否具备上线依据。
- 索引事务日志。发布记录读写按实际验收事件顺序；报告版与日志行为一致，生成新索引按连续游标回放。
- 索引代际与增量倒排。每代复制父代已验收文档，再按游标差异更新倒排。完成后代不可直接编辑；可对比热词和覆盖度。
- 灰度线上查询与回滚。稳定请求桶控制索引切流，回滚只切指针；旧代仍需逐验实时报告和房间资格。
- 转场单。开单时冻结当时仍开放、当月报告仍有效的房间，晚到的撤回只影响下一张新单。两馆各出一间配成一对，同一间房在一张单上只用一次；先配足对数，再让需重新调音的场次最少，最后让相差最多的那对尽量接近。

## 使用演示记录走完整班次

1. `search-reports`（viewer）提交 `{"route": "route-base", "query": "quiet cello", "visitor": "visitor-7"}`。响应状态 200，核对 `{"reason": "matched", "generation": "base"}`。
2. `withdraw-report`（admin）提交 `{"report": "report9", "revision": 1}`。响应状态 200，核对 `{"revision": 2}`。
3. `append-change`（operator）提交 `{"change": "erase", "report": "report9", "revision": 2, "action": "remove"}`。响应状态 200，核对 `{"change": "erase"}`。
4. `build-generation`（admin）提交 `{"generation": "next", "parent": "base", "through": 2}`。响应状态 200，核对 `{"generation": "next"}`。
5. `shift-traffic`（admin）提交 `{"route": "route-base", "revision": 1, "live_generation": "base", "gray_generation": "next", "percent": 100}`。响应状态 200，核对 `{"revision": 2}`。
6. `search-reports`（viewer）提交 `{"route": "route-base", "query": "quiet cello", "visitor": "visitor-7"}`。响应状态 200，核对 `{"reason": "no_current_report", "generation": "next"}`。
7. `shift-traffic`（admin）提交 `{"route": "route-base", "revision": 2, "live_generation": "base", "gray_generation": "next", "percent": 0}`。响应状态 200，核对 `{"revision": 3}`。
8. `search-reports`（viewer）提交 `{"route": "route-base", "query": "quiet cello", "visitor": "visitor-7"}`。响应状态 200，核对 `{"reason": "no_current_report", "generation": "base"}`。

## 开转场单与查配对

`open-transfer`（operator/admin）提交 `{"transfer_order": "T1", "month": 6, "east_centre": "hall-east", "west_centre": "hall-west"}`。
可选字段缺省时两馆分别为 `hall-east`、`hall-west`。响应给出开单时两馆各有多少间可用、
配成几对、需重新调音几场、最大相差几分贝，以及每对的房号和差值、落单的房间。

同一单号重试返回签单时保存的配对，不会换房；晚到的撤回记录从下一张新单起算。
`transfer-record`（三角色）按单号读取同一份结果。
