# AgentTimeMachine

**What evidence could an agent have seen at a given instant?**

构建指定时刻的历史资料包，事后检查 Agent 引用是否穿越时间。Python 3.10+，只用标准库，无需密钥。

## 回放一次财报更正

```bash
python -m agenttimemachine examples/events.json --as-of 2025-01-07T13:59:59Z --out out/before.json
python -m agenttimemachine examples/events.json --as-of 2025-01-07T14:00:00Z --out out/packet.json
python -m agenttimemachine examples/events.json --as-of 2025-01-07T14:00:00Z --claims examples/claims.json --out out/audit.json
python -m unittest discover -s tests
```

虚构公司的营收估计从 8000 万美元更正为 7800 万美元。相隔一秒，两份资料包分别只有 E1 和 E2。次日公布的净利润 E3 在两份资料包中均不可见。

只把 packet.json 交给模型，要求按 examples/claims.json 的数组格式返回断言与引用。用相同截止时间和完整事件文件在模型外审计。示例五条断言中，一条引用当前版本，四条需复核，分别引用未来版本、旧版本、未知编号或没有引用。

每条事件需要唯一 id、版本分组 key、带时区的公开时间 published_at、text 和 source。建议 key 包含公司、报告期及指标。每组保留截止时刻及以前最新的版本，相同最新时间有冲突会报错。旧版本仍可能有历史研究价值，superseded 仅代表它不在本次资料包内。

visible 仅检查引用是否可见，不判定内容是否支持结论。数据提供者需核对首次公开时间。初版不调用模型，无法限制模型记忆、其他检索渠道或从原始文本泄漏的信息。
