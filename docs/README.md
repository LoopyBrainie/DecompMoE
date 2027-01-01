# docs

## Overview

DecompMoE 仓库的文档与流程模板目录，位于仓库根下、独立于 `openspec/` 真相源体系。
该目录本身不含源码，仅通过子目录承载可复用的文档模板资产。当前仅有一个子目录
`templates/`，用于存放 commit message 与流程类模板。

## Subdirectories & Boundaries

- `templates`: [./templates/README.md](./templates/README.md) - 存放仓库级文档/流程模板；当前含 `post-review-remediation.md`（多 finding review 修复的 commit message 结构模板），无代码与运行时依赖。
