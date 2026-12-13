# qa/ — 可重复执行的质检工具

```bash
python -I qa/static_audit.py     # 静态/数据核验
python -I qa/runtime_audit.py    # 本地服务 + 无头 Chrome 实测
python -I qa/studio_smoke.py     # Studio 独立临时库的闸门冒烟
python -I qa/score.py            # 评分 + 生成报告
```

产物：

- `qa/out/static.json` — 静态检查与宣称对照
- `qa/out/runtime.json` — 浏览器断言、控制台、截图路径
- `qa/out/studio_smoke.json` — 幂等 ingest / 闸门 / 预算 / done 拒绝证据
- `qa/out/screenshots/` — 本次实测截图
- `qa/scorecard.json` — 机器可读评分卡
- `qa/QA-REPORT.md` — 人读质检报告
- `qa/manual_review.json` — 人工审查结论（安全、测试覆盖、状态机）

依赖：Python 3.11+、`playwright`（使用已安装的 Chrome）、`pillow`（截图尺寸校验）。
质检脚本不修改任何被审项目的源码与数据；Studio 冒烟使用临时库并清理临时项目。
