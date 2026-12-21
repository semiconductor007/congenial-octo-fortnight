# Sharpe Climb · 市场因子约束与调仓成本

[赛题](https://make.fun/bounty/desk-sharpe-climb-20261217) · [上游基线](https://github.com/makedotfun/sharpe-climb/tree/aafda5b4c6c7b2895965ceee9ff869ad481bce4e) · [提交文件](strategy/joint-book.js)

在组合优化器里加大偏离参考组合市场因子暴露的惩罚，同时让单个资产有更大的调整空间。相对权重引入与 β(β − 1) 成正比的修正，在 β 为 0 或 1 时保持为零。将基础持有期从 67 小时缩短到 30 小时，使小幅调仓更难覆盖预估成本。

## 公开回测

使用上游 32 条合成路径，每条预热 168 小时、计分 336 小时。两次运行的输出一致。

| 指标 | 上游 | 改动后 |
| --- | ---: | ---: |
| 扣费后年化夏普比率 | 6.7001 | 7.0544 |
| 平均总敞口 | 54.66% | 57.13% |
| 小时换手率 | 0.2970% | 0.2702% |
| 每条路径平均成本 | 0.6383% | 0.5740% |

双倍成本下夏普比率的增量为 0.5672。普通成本下增量为 0.3543，超过 0.3350 的最低增幅，但配对检验 t 值仅为 0.1034，未达到显著性要求。参数在这些公开样本上调过，不能据此推断隐藏评测成绩或真实市场收益。

## 复现

在本目录使用 Node.js 22 或更高版本运行以下命令。上游依赖和样本保留在临时目录中。

```sh
tmp=$(mktemp -d)
git clone https://github.com/makedotfun/sharpe-climb.git "$tmp/base"
git -C "$tmp/base" checkout --detach aafda5b4c6c7b2895965ceee9ff869ad481bce4e
cp -R "$tmp/base/strategy" "$tmp/candidate"
cp "$tmp/base/package.json" "$tmp/package.json"
cp strategy/joint-book.js "$tmp/candidate/joint-book.js"
node "$tmp/base/tools/backtest.mjs" --candidate "$tmp/candidate" --head "$tmp/base/strategy" --json
```

源文件基于 make.fun 的 MIT 许可代码修改，原版权声明见[许可证](../LICENSE)。
