# Resume Protocol

当前项目已完成协议初始化，主开发单元为 `P0-U1`。

恢复时优先顺序：

1. 运行 `session-start.py --strict`
2. 查看 `DEV-STATE.yaml` 当前状态和 `OP-LOG.yaml` 最近记录
3. 若处于 `spec/path/test/impl`，优先补齐 `_dev/phases/P0/` 内文档与对应测试
4. 若处于 `wired/frozen`，优先执行 `pre-freeze-sync.py --unit P0-U1`
